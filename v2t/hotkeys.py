"""Global hotkeys through pynput. The OS owns the key, this only listens."""

from __future__ import annotations

import threading
from typing import Callable

from pynput import keyboard


class Hotkeys:
    """toggle mode: press once to start, again to stop. push_to_talk: hold."""

    def __init__(
        self,
        combo: str,
        mode: str,
        on_start: Callable[[], None],
        on_stop: Callable[[], None],
    ) -> None:
        self.combo = combo.lower()
        self.mode = mode
        self.on_start = on_start
        self.on_stop = on_stop
        self._active = False
        self._lock = threading.Lock()
        self._listener: keyboard.Listener | None = None

    def _matches(self, pressed: set[str]) -> bool:
        wanted = [part for part in self.combo.split("+") if part]
        return all(part in pressed for part in wanted)

    def _key_name(self, key: keyboard.Key | keyboard.KeyCode) -> str | None:
        if isinstance(key, keyboard.Key):
            return f"<{key.name}>"
        if key.char:
            return key.char.lower()
        return None

    def _press(self, key) -> None:  # noqa: ANN001
        name = self._key_name(key)
        if name is None:
            return
        self._pressed.add(name)
        if self.mode == "push_to_talk":
            if self._matches(self._pressed) and not self._active:
                self._start()
        else:
            if name == self._last_name(self.combo) and self._matches(self._pressed):
                self._toggle()

    def _release(self, key) -> None:  # noqa: ANN001
        name = self._key_name(key)
        if name is None:
            return
        self._pressed.discard(name)
        if self.mode == "push_to_talk" and self._active and name in self.combo.split("+"):
            self._stop()

    def _toggle(self) -> None:
        with self._lock:
            if self._active:
                self._stop()
            else:
                self._start()

    def _start(self) -> None:
        with self._lock:
            if self._active:
                return
            self._active = True
        self.on_start()

    def _stop(self) -> None:
        with self._lock:
            if not self._active:
                return
            self._active = False
        self.on_stop()

    def start(self) -> None:
        self._pressed: set[str] = set()
        self._listener = keyboard.Listener(on_press=self._press, on_release=self._release)
        self._listener.start()

    def stop(self) -> None:
        if self._listener is not None:
            self._listener.stop()
            self._listener = None
