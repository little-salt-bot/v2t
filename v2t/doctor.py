"""Preflight check: answers the questions people hit on the first run."""

from __future__ import annotations

import importlib
import platform
import sys

from . import paths
from .config import Settings

OK, WARN, BAD = "ok  ", "warn", "fail"


def _line(status: str, name: str, detail: str = "") -> None:
    print(f"[{status}] {name}{(': ' + detail) if detail else ''}")


def _check_import(module: str, label: str | None = None) -> bool:
    try:
        mod = importlib.import_module(module)
        version = getattr(mod, "__version__", "")
        _line(OK, label or module, version)
        return True
    except Exception as error:  # noqa: BLE001
        _line(BAD, label or module, str(error))
        return False


def main() -> int:
    print(f"v2t doctor\npython {sys.version.split()[0]} on {platform.platform()}\n")
    failures = 0

    for module in ("torch", "transformers", "numpy", "sounddevice", "pynput", "pyperclip"):
        if not _check_import(module):
            failures += 1

    # audio device
    try:
        import sounddevice as sd

        device = sd.query_devices(kind="input")
        _line(OK if device else WARN, "input device", device["name"])
    except Exception as error:  # noqa: BLE001
        _line(BAD, "input device", str(error))
        failures += 1

    # hotkey backend needs a desktop session
    try:
        import pynput.keyboard  # noqa: F401

        _line(OK, "keyboard backend")
    except Exception as error:  # noqa: BLE001
        _line(BAD, "keyboard backend", f"{error} (needs a desktop session, not ssh)")
        failures += 1

    # model cache
    settings = Settings.load()
    import os
    from pathlib import Path

    roots = [
        Path(os.environ.get("HF_HOME", Path.home() / ".cache" / "huggingface")) / "hub",
    ]
    slug = "models--" + settings.model.replace("/", "--")
    found = any((root / slug).exists() for root in roots)
    _line(OK if found else WARN, "model cache", settings.model if found else "not downloaded yet, first run fetches about 1 GB")

    # config and rules
    print()
    _line(OK, "config", str(paths.config_file()))
    rules = settings.rules
    _line(OK, "rules", f"{len(rules)} in {paths.replacements_file()}")
    _line(OK, "hotkey", f"{settings.hotkey} ({settings.mode})")
    _line(OK, "phrases", f"cut after {settings.silence_ms} ms silence, max {settings.max_segment_s} s")
    _line(OK, "preview", "on" if settings.preview else "off")

    print()
    if failures:
        print(f"{failures} problem(s) above. Fix those before running `v2t run`.")
        return 1
    print("Ready. Start with `v2t run`, then press the hotkey and speak.")
    return 0
