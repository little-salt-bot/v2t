import numpy as np

from v2t.audio import Segmenter
from v2t.config import Settings


def settings(**overrides) -> Settings:
    base = Settings(sample_rate=16000, block_ms=30, silence_db=-40.0, silence_ms=150,
                    min_speech_ms=90, max_segment_s=5.0)
    for key, value in overrides.items():
        setattr(base, key, value)
    return base


BLOCK = 480  # 30 ms at 16 kHz


def tone(amplitude: float = 0.3) -> np.ndarray:
    return np.full(BLOCK, amplitude, dtype=np.float32)


def silence() -> np.ndarray:
    return np.zeros(BLOCK, dtype=np.float32)


def test_silence_never_segments():
    segmenter = Segmenter(settings())
    for _ in range(50):
        assert segmenter.push(silence()) == []


def test_speech_then_pause_emits_one_segment():
    segmenter = Segmenter(settings())
    out = []
    for _ in range(10):
        out += segmenter.push(tone())
    for _ in range(20):
        out += segmenter.push(silence())
    assert len(out) == 1
    assert out[0].shape[0] > BLOCK * 10


def test_short_blip_is_dropped():
    segmenter = Segmenter(settings())
    out = segmenter.push(tone())
    for _ in range(20):
        out += segmenter.push(silence())
    assert out == []


def test_max_length_forces_a_cut():
    segmenter = Segmenter(settings(max_segment_s=1.0))
    out = []
    for _ in range(80):
        out += segmenter.push(tone())
    assert len(out) >= 2


def test_long_phrase_is_cut_at_the_quietest_block():
    segmenter = Segmenter(settings(max_segment_s=1.0))
    out = []
    quiet_index = 0
    for index in range(34):
        block = tone()
        if index == 28:
            block = np.full(BLOCK, 0.02, dtype=np.float32)  # the quietest block
            quiet_index = index
        out += segmenter.push(block)
    assert len(out) == 1
    # the cut lands right after the quiet block, and the rest stays queued
    assert len(out[0]) == BLOCK * (quiet_index + 1)
    assert segmenter._speech, "the remainder must be kept for the next phrase"


def test_flush_returns_tail():
    segmenter = Segmenter(settings())
    for _ in range(10):
        segmenter.push(tone())
    tail = segmenter.flush()
    assert tail is not None and len(tail) >= BLOCK * 10
    assert segmenter.flush() is None
