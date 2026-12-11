"""Microphone capture and endpointing.

The segmenter is plain arithmetic over audio blocks, so it is tested without a
device. The capture class only moves blocks from sounddevice into it.
"""

from __future__ import annotations

import queue
import threading
from collections import deque
from typing import Callable

import numpy as np

from .config import Settings


def to_db(block: np.ndarray) -> float:
    rms = float(np.sqrt(np.mean(np.square(block, dtype=np.float64))))
    return 20.0 * np.log10(max(rms, 1e-9))


class Segmenter:
    """Cuts speech into utterances: start on sound, stop after enough silence."""

    def __init__(self, settings: Settings) -> None:
        self.rate = settings.sample_rate
        self.silence_db = settings.silence_db
        self.silence_blocks = max(1, int(settings.silence_ms / settings.block_ms))
        self.min_blocks = max(1, int(settings.min_speech_ms / settings.block_ms))
        self.max_blocks = max(1, int(settings.max_segment_s * 1000 / settings.block_ms))
        self.preroll = 7  # about 200 ms at 30 ms blocks

        self._pre: deque[np.ndarray] = deque(maxlen=self.preroll)
        self._speech: list[np.ndarray] = []
        self._quiet_run = 0
        self._active = False

    def push(self, block: np.ndarray) -> list[np.ndarray]:
        loud = to_db(block) > self.silence_db
        done: list[np.ndarray] = []

        if not self._active and not loud:
            self._pre.append(block)
            return done

        if not self._active:
            self._active = True
            self._speech = list(self._pre) + [block]
            self._pre.clear()
            self._quiet_run = 0
            return done

        self._speech.append(block)
        self._quiet_run = 0 if loud else self._quiet_run + 1

        ended = self._quiet_run >= self.silence_blocks
        too_long = len(self._speech) >= self.max_blocks
        long_enough = len(self._speech) - self._quiet_run >= self.min_blocks

        if ended and long_enough:
            done.append(self._finish())
        elif too_long:
            # Cutting mid-word invents words, so cut at the quietest block near the end
            # of the window and keep the remainder for the next phrase.
            done.append(self._finish_at_quietest())
        elif ended:
            self._reset()
        return done

    def flush(self) -> np.ndarray | None:
        if not self._active or not self._speech:
            return None
        return self._finish()

    def _finish_at_quietest(self, lookback: int = 15) -> np.ndarray:
        window = self._speech[-lookback:] if len(self._speech) > lookback else self._speech
        levels = [to_db(block) for block in window]
        cut = len(self._speech) - len(window) + min(range(len(levels)), key=levels.__getitem__) + 1
        audio = np.concatenate(self._speech[:cut])
        remainder = self._speech[cut:]
        self._speech = remainder
        self._quiet_run = 0
        self._active = bool(remainder)
        return audio

    def _finish(self) -> np.ndarray:
        audio = np.concatenate(self._speech)
        self._reset()
        return audio

    def _reset(self) -> None:
        self._speech = []
        self._quiet_run = 0
        self._active = False


class Capture:
    """Owns the input stream and hands finished utterances to a callback."""

    def __init__(
        self,
        settings: Settings,
        on_segment: Callable[[np.ndarray], None],
        on_block: Callable[[np.ndarray], None] | None = None,
    ) -> None:
        self.settings = settings
        self.on_segment = on_segment
        self.on_block = on_block
        self.segmenter = Segmenter(settings)
        self._stream = None
        self._thread: threading.Thread | None = None
        self._queue: queue.Queue[np.ndarray | None] = queue.Queue()

    def start(self) -> None:
        import sounddevice as sd

        def callback(indata, frames, time_info, status) -> None:  # noqa: ANN001
            self._queue.put(indata[:, 0].copy())

        block = int(self.settings.sample_rate * self.settings.block_ms / 1000)
        self._stream = sd.InputStream(
            samplerate=self.settings.sample_rate,
            blocksize=block,
            channels=1,
            dtype="float32",
            callback=callback,
        )
        self._stream.start()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self) -> None:
        while True:
            block = self._queue.get()
            if block is None:
                tail = self.segmenter.flush()
                if tail is not None and len(tail):
                    self.on_segment(tail)
                return
            if self.on_block is not None:
                self.on_block(block)
            for segment in self.segmenter.push(block):
                self.on_segment(segment)

    def stop(self) -> None:
        self._queue.put(None)
        if self._stream is not None:
            self._stream.stop()
            self._stream.close()
            self._stream = None


def list_devices() -> str:
    import sounddevice as sd

    return str(sd.query_devices())
