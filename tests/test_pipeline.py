"""End-to-end wiring with a fake engine: no microphone, no model, no display."""

import numpy as np

from v2t.app import App
from v2t.config import Rule, Settings


class FakeEngine:
    def __init__(self, text):
        self.text = text
        self.calls = 0
        self.device = "fake"

    def load(self):
        return None

    def transcribe(self, audio):
        self.calls += 1
        return self.text


class FakeUI:
    def __init__(self):
        self.shown = []
        self.updates = []
        self.hidden = 0

    def show(self, text=""):
        self.shown.append(text)

    def update(self, text):
        self.updates.append(text)

    def hide(self):
        self.hidden += 1

    def stop(self):
        pass


def make_app(text="see eye ay is here", rules=None):
    settings = Settings(preview=True, preview_interval_ms=10, preview_window_s=2.5, hotkey="<f9>")
    settings.rules = rules or []
    emitted = []
    ui = FakeUI()
    app = App(settings, log=lambda _msg: None, emit=lambda t, s: emitted.append(t), ui=ui)
    app.engine = FakeEngine(text)
    return app, emitted, ui


def test_final_text_is_replaced_and_emitted():
    app, emitted, ui = make_app(rules=[Rule(source="see eye ay", target="CIA")])
    app._start_worker()
    app._on_segment(np.zeros(16000, dtype=np.float32))
    app._jobs.put(None)
    app._worker.join(timeout=5)
    assert emitted == ["CIA is here "]
    assert ui.hidden == 1


def test_preview_paints_and_stops_on_segment():
    app, emitted, ui = make_app()
    app.engine.text = "the see eye ay"
    app._start_worker()
    app._running = True
    app._on_block(np.zeros(64000, dtype=np.float32))  # 4 s, above the preview floor
    import threading, time

    thread = threading.Thread(target=app._preview_loop, daemon=True)
    thread.start()
    time.sleep(0.05)
    assert ui.updates, "preview should paint text while recording"
    app._running = False
    app._on_segment(np.zeros(16000, dtype=np.float32))
    app._jobs.put(None)
    app._worker.join(timeout=5)
    assert emitted


def test_stray_language_phrase_is_dropped():
    app, emitted, _ui = make_app()
    app._start_worker()
    app._script_history = [1.0, 1.0, 1.0]
    app.engine.text = "\u3059\u3002"  # a short CJK fragment on English audio
    app._on_segment(np.zeros(16000, dtype=np.float32))
    app._jobs.put(None)
    app._worker.join(timeout=5)
    assert emitted == []


def test_stdout_output_prints_instead_of_typing(capsys):
    from v2t.typer import emit

    settings = Settings(output="stdout")
    emit("plain text ", settings)
    assert capsys.readouterr().out == "plain text \n"


def test_buffer_is_trimmed_to_the_window():
    app, _emitted, _ui = make_app()
    for _ in range(200):
        app._on_block(np.zeros(1600, dtype=np.float32))  # 100 ms blocks
    limit = int(app.settings.sample_rate * (app.settings.preview_window_s + 2.0))
    with app._buffer_lock:
        total = sum(len(piece) for piece in app._buffer)
    assert total <= limit
