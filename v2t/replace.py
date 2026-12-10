"""One-pass word replacement.

Every rule joins one alternation, sorted longest first, so a phrase beats its own
substring and no rule can rewrite another rule's output. The replacement is a
function, so "$1" in a rule stays literal.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .config import Rule


@dataclass
class Replacer:
    rules: tuple[Rule, ...] = ()
    _pattern: re.Pattern[str] | None = None
    _map: dict[str, str] | None = None

    def __post_init__(self) -> None:
        live = [r for r in self.rules if r.source]
        if not live:
            return
        live.sort(key=lambda r: len(r.source), reverse=True)
        branches: list[str] = []
        mapping: dict[str, str] = {}
        for rule in live:
            escaped = re.escape(rule.source)
            body = rf"\b(?:{escaped})\b" if rule.whole_words else rf"(?:{escaped})"
            branches.append(body if rule.case_sensitive else f"(?i:{body})")
            key = rule.source if rule.case_sensitive else rule.source.lower()
            mapping[key] = rule.target
        self._pattern = re.compile("|".join(branches))
        self._map = mapping

    def apply(self, text: str) -> str:
        if self._pattern is None:
            return text

        def substitute(match: re.Match[str]) -> str:
            hit = match.group(0)
            value = self._map.get(hit) if self._map else None
            if value is None and self._map:
                value = self._map.get(hit.lower())
            return value if value is not None else hit

        return self._pattern.sub(substitute, text)

    @classmethod
    def from_rules(cls, rules: list[Rule]) -> "Replacer":
        return cls(tuple(rules))
