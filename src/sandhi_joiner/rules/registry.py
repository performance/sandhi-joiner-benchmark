"""Priority-ordered registry of SandhiRule objects.

The registry is the single dispatch point for `join_padas`: rules are
kept sorted by descending precedence, and the first rule whose trigger
matches wins (apavāda wins over utsarga by construction).

Rules are registered by the default builder in `_build.py`, which
imports the per-topic modules and collects their module-level rule
objects. Third-party additions can call `register()` at import time
to extend the default registry.
"""

from __future__ import annotations

from collections.abc import Iterable

from sandhi_joiner.rules._base import Context, SandhiFlags, SandhiRule


class RuleRegistry:
    """Priority-ordered collection of sandhi rules."""

    def __init__(self) -> None:
        self._rules: list[SandhiRule] = []

    def register(self, rule: SandhiRule) -> None:
        self._rules.append(rule)
        self._rules.sort(key=lambda r: -r.precedence)

    def register_many(self, rules: Iterable[SandhiRule]) -> None:
        for r in rules:
            self._rules.append(r)
        self._rules.sort(key=lambda r: -r.precedence)

    def rules(self) -> list[SandhiRule]:
        return list(self._rules)

    def apply(
        self,
        word1: str,
        word2: str,
        flags: SandhiFlags,
    ) -> tuple[str | None, SandhiRule | None]:
        """Apply the first matching rule. Returns (result, rule) or (None, None)
        if no rule triggers — caller falls back to plain concatenation."""
        ctx = Context(word1=word1, word2=word2, flags=flags)
        for rule in self._rules:
            try:
                if not rule.trigger(ctx):
                    continue
                result = rule.apply(ctx)
            except Exception:
                # A rule should never raise on well-formed SLP1; if it does,
                # skip it rather than crashing the whole pipeline. The test
                # harness catches this separately.
                continue
            if result is not None:
                return result, rule
        return None, None

    def by_sutra(self, sutra: str) -> list[SandhiRule]:
        return [r for r in self._rules if r.sutra == sutra]

    def by_topic(self, prefix: str) -> list[SandhiRule]:
        return [r for r in self._rules if r.topic.startswith(prefix)]

    def __len__(self) -> int:
        return len(self._rules)
