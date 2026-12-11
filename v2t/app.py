"""Wires capture, rolling preview, engine, replacements and typing together.

Live feel comes from re-transcribing the last few seconds while you talk and
painting that text in an overlay. The text that reaches your application is a
separate, full-quality pass over the finished phrase.
"""

from __future__ import annotations

import queue
import threading
import time
from collections import deque
from typing import Callable

import numpy as np

from . import paths
from .audio import Capture
from .config import Settings
from .engine import Engine
from .replace import Replacer
from .typer import emit as default_emit
from .typer import platform_notes


class _NoHotkeys:
    def start(self) -> None:
        return None

    def stop(self) -> None:
        return None


class App:
    def __init__(
        self,
        settings: Settings,
        log: Callable[[str], None] = print,
        emit: Callable[[str, Settings], None] = default_emit,
        ui=None,
    ) -> None:
        self.settings = settings
        self.log = log
        self.emit = emit
        self.engine = Engine(settings)
        self.replacer = Replacer.from_rules(settings.rules)
        self.ui = ui  # object with show/update/hide, or None

        self._jobs: queue.Queue[np.ndarray | None] = queue.Queue()
        self._worker: threading.Thread | None = None
        self._buffer: deque[np.ndarray] = deque()
        self._buffer_lock = threading.Lock()
        self._last_text = ""
        self._script_history: list[float] = []
        self._preview_pause = threading.Event()
        self._shutdown = threading.Event()
        self._running = False

        self.capture = Capture(settings, self._on_segment, self._on_block)
        # pynput needs an X connection on Linux; keep the rest usable without one.
        try:
            from .hotkeys import Hotkeys

            self.hotkeys = Hotkeys(
                settings.hotkey, settings.mode, on_start=self.start, on_stop=self.stop
            )
        except Exception as error:  # noqa: BLE001
            self.log(f"hotkeys unavailable: {error}")
            self.hotkeys = _NoHotkeys()

    # ---- lifecycle ----------------------------------------------------

    def run(self) -> None:
        for note in platform_notes():
            self.log(f"note: {note}")
        self.log(f"loading {self.settings.model} (first run downloads about 1 GB)")
        self.engine.load()
        self.log(f"device: {getattr(self.engine, 'device', '?')}")
        self._start_worker()
        self.hotkeys.start()
        self.log(f"ready. {self.settings.mode} hotkey: {self.settings.hotkey}")
        threading.Thread(target=self._watch_rules, daemon=True).start()
        try:
            while True:
                time.sleep(0.5)
        except KeyboardInterrupt:
            self.shutdown()

    def _start_worker(self) -> None:
        if self._worker is None:
            self._worker = threading.Thread(target=self._work, daemon=True)
            self._worker.start()

    def start(self) -> None:
        if self._running:
            return
        self._clear_buffer()
        self._running = True
        if self.ui is not None:
            self.ui.show("listening")
        self.capture.start()
        if self.settings.preview and self.ui is not None:
            threading.Thread(target=self._preview_loop, daemon=True).start()
        self.log("listening")

    def stop(self) -> None:
        if not self._running:
            return
        self._running = False
        self._preview_pause.set()
        self.capture.stop()
        self._preview_pause.clear()
        self.log("stopped")

    def shutdown(self) -> None:
        self._shutdown.set()
        self.stop()
        self.hotkeys.stop()
        self._jobs.put(None)
        if self.ui is not None:
            self.ui.stop()

    # ---- audio callbacks ---------------------------------------------

    def _on_block(self, block: np.ndarray) -> None:
        limit = int(self.settings.sample_rate * (self.settings.preview_window_s + 2.0))
        with self._buffer_lock:
            self._buffer.append(block)
            total = sum(len(piece) for piece in self._buffer)
            while total > limit and self._buffer:
                total -= len(self._buffer.popleft())

    def _clear_buffer(self) -> None:
        with self._buffer_lock:
            self._buffer.clear()

    def _snapshot(self, seconds: float) -> np.ndarray:
        want = int(self.settings.sample_rate * seconds)
        with self._buffer_lock:
            pieces = list(self._buffer)
        if not pieces:
            return np.zeros(0, dtype=np.float32)
        audio = np.concatenate(pieces)
        return audio[-want:] if len(audio) > want else audio

    def _on_segment(self, audio: np.ndarray) -> None:
        self._preview_pause.set()
        self._clear_buffer()
        self._jobs.put(audio)

    # ---- worker threads ----------------------------------------------

    def _work(self) -> None:
        while True:
            audio = self._jobs.get()
            if audio is None:
                return
            try:
                started = time.perf_counter()
                raw = self.engine.transcribe(audio)
                decode_s = time.perf_counter() - started
                self.log(f"[{len(audio) / self.settings.sample_rate:.1f}s audio, {decode_s:.2f}s decode]")
                if not self._plausible(raw):
                    self.log(f"dropped a stray-language phrase: {raw[:60]}")
                    self._preview_pause.clear()
                    continue
                self._last_text = raw
                text = self.replacer.apply(raw)
                if text:
                    self.emit(text + " ", self.settings)
                    self.log(f"said: {text}")
            except Exception as error:
                self.log(f"error: {error}")
            finally:
                if self.ui is not None:
                    self.ui.hide()
                self._preview_pause.clear()

    def _preview_loop(self) -> None:
        assert self.ui is not None
        interval = self.settings.preview_interval_ms / 1000.0
        while self._running:
            time.sleep(interval)
            if self._preview_pause.is_set() or not self._jobs.empty():
                continue  # a finished phrase is waiting; let the final pass go first
            window = self._snapshot(self.settings.preview_window_s)  # tail of the speech
            # Under two seconds the language detector guesses, and guesses wrong.
            if len(window) < int(self.settings.sample_rate * 2.0):
                continue
            try:
                text = self.engine.transcribe(window)
            except Exception as error:
                self.log(f"preview error: {error}")
                continue
            if text and self._same_script(text, self._last_text) and not self._preview_pause.is_set():
                tail = text[-220:]
                self.ui.update(("\u2026 " if len(text) > len(tail) else "") + tail)

    def _plausible(self, text: str) -> bool:
        """Reject a phrase in a different writing system than the session so far.

        Ceiling: an ASCII ratio, not language identification. A user who switches
        language mid-session needs the guard off; that is why the history is short.
        """
        ratio = self._ascii_ratio(text)
        if len(self._script_history) < 2:
            self._script_history.append(ratio)
            return True
        recent = sorted(self._script_history[-5:])
        if abs(ratio - recent[len(recent) // 2]) > 0.5:
            return False
        self._script_history.append(ratio)
        return True

    @staticmethod
    def _ascii_ratio(text: str) -> float:
        letters = [c for c in text if c.isalpha()]
        if not letters:
            return 1.0
        return sum(1 for c in letters if c.isascii()) / len(letters)

    def _same_script(self, text: str, reference: str) -> bool:
        """Drop previews whose writing system disagrees with the last good phrase.

        Ceiling: a rough ASCII test, not a real language id. Upgrade path: read the
        language token the decoder picked and cache it per session.
        """

        def ascii_ratio(value: str) -> float:
            letters = [c for c in value if c.isalpha()]
            if not letters:
                return 1.0
            return sum(1 for c in letters if c.isascii()) / len(letters)

        if not reference:
            return True
        return abs(ascii_ratio(text) - ascii_ratio(reference)) < 0.5

    def _watch_rules(self) -> None:
        last = self.settings.replacements_mtime()
        while not self._shutdown.is_set():
            time.sleep(1.0)
            current = self.settings.replacements_mtime()
            if current != last:
                last = current
                fresh = Settings.load()
                self.settings.rules = fresh.rules
                self.replacer = Replacer.from_rules(fresh.rules)
                self.log(f"reloaded {len(fresh.rules)} rules from {paths.replacements_file()}")
