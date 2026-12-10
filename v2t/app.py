"""Wires capture, engine, replacements and typing together."""

from __future__ import annotations

import queue
import threading
import time
from typing import Callable

import numpy as np

from . import paths
from .audio import Capture
from .config import Settings
from .engine import Engine
from .hotkeys import Hotkeys
from .replace import Replacer
from .typer import emit, platform_notes


class App:
    """Runs until stopped. One engine, one capture stream, one worker thread."""

    def __init__(self, settings: Settings, log: Callable[[str], None] = print) -> None:
        self.settings = settings
        self.log = log
        self.engine = Engine(settings)
        self.replacer = Replacer.from_rules(settings.rules)
        self._jobs: queue.Queue[np.ndarray | None] = queue.Queue()
        self._worker: threading.Thread | None = None
        self.capture = Capture(settings, self._on_segment)
        self.hotkeys = Hotkeys(
            settings.hotkey,
            settings.mode,
            on_start=self.start,
            on_stop=self.stop,
        )
        self._running = False
        self._stop_watcher = threading.Event()

    # ---- public -------------------------------------------------------

    def run(self) -> None:
        for note in platform_notes():
            self.log(f"note: {note}")
        self.log(f"loading {self.settings.model} (first run downloads ~1 GB)")
        self.engine.load()
        self.log(f"device: {getattr(self.engine, 'device', '?')}")
        self._worker = threading.Thread(target=self._work, daemon=True)
        self._worker.start()
        self.hotkeys.start()
        self.log(f"ready. {self.settings.mode} hotkey: {self.settings.hotkey}")
        threading.Thread(target=self._watch_settings, daemon=True).start()
        try:
            while True:
                time.sleep(0.5)
        except KeyboardInterrupt:
            self.shutdown()

    def start(self) -> None:
        if self._running:
            return
        self.capture.start()
        self._running = True
        self.log("listening")

    def stop(self) -> None:
        if not self._running:
            return
        self._running = False
        self.capture.stop()
        self.log("stopped")

    def shutdown(self) -> None:
        self.stop()
        self.hotkeys.stop()
        self._jobs.put(None)

    # ---- internals ----------------------------------------------------

    def _on_segment(self, audio: np.ndarray) -> None:
        self._jobs.put(audio)

    def _work(self) -> None:
        while True:
            audio = self._jobs.get()
            if audio is None:
                return
            try:
                raw = self.engine.transcribe(audio)
                text = self.replacer.apply(raw)
                if text:
                    emit(text + " ", self.settings)
                    self.log(f"said: {text}")
            except Exception as error:  # keep the loop alive on a bad segment
                self.log(f"error: {error}")

    def _watch_settings(self) -> None:
        """Live reload of the replacement list, so edits apply on the next phrase."""
        last = self.settings.replacements_mtime()
        while not self._stop_watcher.is_set():
            time.sleep(1.0)
            current = self.settings.replacements_mtime()
            if current != last:
                last = current
                fresh = Settings.load()
                self.settings.rules = fresh.rules
                self.replacer = Replacer.from_rules(fresh.rules)
                self.log(f"reloaded {len(fresh.rules)} replacement rules from {paths.replacements_file()}")
