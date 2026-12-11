"""Put text into the focused window."""

from __future__ import annotations

import subprocess
import sys

from .config import Settings


def type_text(text: str) -> None:
    from pynput.keyboard import Controller, Key

    keyboard = Controller()
    for index, line in enumerate(text.splitlines() or [""]):
        if index:
            keyboard.press(Key.enter)
            keyboard.release(Key.enter)
        if line:
            keyboard.type(line)


def paste_text(text: str) -> None:
    import pyperclip
    from pynput.keyboard import Controller, Key

    pyperclip.copy(text)
    keyboard = Controller()
    modifier = Key.cmd if sys.platform == "darwin" else Key.ctrl
    keyboard.press(modifier)
    keyboard.press("v")
    keyboard.release("v")
    keyboard.release(modifier)


def emit(text: str, settings: Settings) -> None:
    if not text:
        return
    if settings.output == "stdout":
        print(text, flush=True)  # pipe friendly: text only, no prefix
    elif settings.output == "clipboard":
        paste_text(text)
    else:
        type_text(text)


def wayland_warning() -> str | None:
    """pynput types through X11; on Wayland plain typing is unreliable."""
    import os

    if sys.platform.startswith("linux") and os.environ.get("WAYLAND_DISPLAY"):
        return "Wayland session: set output = \"clipboard\" in settings, typing needs XWayland"
    return None


def platform_notes() -> list[str]:
    notes = []
    if sys.platform == "darwin":
        notes.append("Grant Accessibility and Microphone permission to your terminal or the app bundle.")
    if sys.platform == "win32":
        notes.append('If typing fails, run as the same user as the target window, not elevated.')
    warning = wayland_warning()
    if warning:
        notes.append(warning)
    return notes
