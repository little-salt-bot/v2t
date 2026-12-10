"""Per-OS config and data locations. No third-party dependency."""

from __future__ import annotations

import os
import sys
from pathlib import Path


def _root(kind: str) -> Path:
    if sys.platform == "win32":
        var = "APPDATA" if kind == "config" else "LOCALAPPDATA"
        return Path(os.environ.get(var, Path.home())) / "v2t"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "v2t"
    var = "XDG_CONFIG_HOME" if kind == "config" else "XDG_DATA_HOME"
    default = ".config" if kind == "config" else ".local/share"
    return Path(os.environ.get(var, str(Path.home() / default))) / "v2t"


def config_dir() -> Path:
    path = _root("config")
    path.mkdir(parents=True, exist_ok=True)
    return path


def data_dir() -> Path:
    path = _root("data")
    path.mkdir(parents=True, exist_ok=True)
    return path


def config_file() -> Path:
    return config_dir() / "config.toml"


def replacements_file() -> Path:
    return config_dir() / "replacements.toml"
