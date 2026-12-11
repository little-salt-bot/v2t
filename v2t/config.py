"""Settings and replacement rules.

config.toml holds engine settings. replacements.toml holds the word list, so the
running app can watch one file and reload it live.
"""

from __future__ import annotations

import tomllib
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import tomli_w

from . import MODEL_ID
from . import paths


@dataclass
class Rule:
    source: str
    target: str
    case_sensitive: bool = False
    whole_words: bool = True

    def as_toml(self) -> dict[str, Any]:
        return {
            "from": self.source,
            "to": self.target,
            "case_sensitive": self.case_sensitive,
            "whole_words": self.whole_words,
        }


def load_rules(path: Path | None = None) -> list[Rule]:
    path = Path(path) if path else paths.replacements_file()
    if not path.exists():
        return []
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    rules: list[Rule] = []
    for entry in raw.get("rule", []):
        source = str(entry.get("from", "")).strip()
        if not source:
            continue
        rules.append(
            Rule(
                source=source,
                target=str(entry.get("to", "")),
                case_sensitive=bool(entry.get("case_sensitive", False)),
                whole_words=bool(entry.get("whole_words", True)),
            )
        )
    return rules


def save_rules(rules: list[Rule], path: Path | None = None) -> Path:
    path = Path(path) if path else paths.replacements_file()
    path.write_bytes(tomli_w.dumps({"rule": [r.as_toml() for r in rules]}).encode("utf-8"))
    return path


@dataclass
class Settings:
    model: str = MODEL_ID
    device: str = "auto"
    language: str | None = None          # None lets the model detect the language
    transcript_mode: str = "clean"       # clean | verbatim
    hotkey: str = "<ctrl>+<alt>+space"
    mode: str = "toggle"                 # toggle | push_to_talk
    output: str = "type"                 # type | clipboard
    type_delay: float = 0.0
    sample_rate: int = 16000
    block_ms: int = 30
    silence_db: float = -45.0
    silence_ms: int = 250
    min_speech_ms: int = 200
    max_segment_s: float = 5.0
    quantize: str = "auto"   # auto: int8 on CPU, off elsewhere
    preview: bool = True
    preview_window_s: float = 3.0
    preview_interval_ms: int = 900
    rules: list[Rule] = field(default_factory=list, metadata={"skip_save": True})

    @classmethod
    def load(cls, path: Path | None = None, rules_path: Path | None = None) -> "Settings":
        path = Path(path) if path else paths.config_file()
        raw = tomllib.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        known = {
            key: value
            for key, value in raw.items()
            if key in cls.__dataclass_fields__ and key != "rules"
        }
        settings = cls(**known)
        # A config written by another tool may hold a bare model name or API keys.
        # A Hugging Face id always contains a slash; anything else is not usable here.
        if "/" not in settings.model:
            settings.model = MODEL_ID
        settings.rules = load_rules(rules_path)
        return settings

    def save(self, path: Path | None = None) -> Path:
        path = path or paths.config_file()
        data = {k: v for k, v in asdict(self).items() if k != "rules" and v is not None}
        path.write_bytes(tomli_w.dumps(data).encode("utf-8"))
        return path

    def replacements_mtime(self) -> float:
        path = paths.replacements_file()
        return path.stat().st_mtime if path.exists() else 0.0


def default_config_toml() -> str:
    return tomli_w.dumps(
        {
            "model": MODEL_ID,
            "device": "auto",
            "transcript_mode": "clean",
            "hotkey": "<ctrl>+<alt>+space",
            "mode": "toggle",
            "output": "type",
            "silence_db": -45.0,
            "silence_ms": 550,
            "max_segment_s": 30.0,
            "preview": True,
            "preview_window_s": 3.0,
            "preview_interval_ms": 900,
        }
    )
