"""Assembles the default sandhi rule registry.

Import and combine every per-topic module's ALL_RULES. The registry
keeps its own sort order (by descending precedence), so import order
of the modules here is cosmetic.
"""

from __future__ import annotations

from functools import lru_cache

from sandhi_joiner.rules import (
    apavada,
    consonant,
    pragrhya,
    visarga,
    vowel,
)
from sandhi_joiner.rules.registry import RuleRegistry


def _build() -> RuleRegistry:
    reg = RuleRegistry()
    # apavāda first (they register at highest precedence; order within
    # same precedence is insertion order so apavāda stays stable at top).
    reg.register_many(apavada.ALL_RULES)
    # pragṛhya (veto; higher precedence than apavāda)
    reg.register_many(pragrhya.ALL_RULES)
    # General phonetic rules
    reg.register_many(visarga.ALL_RULES)
    reg.register_many(vowel.ALL_RULES)
    reg.register_many(consonant.ALL_RULES)
    return reg


@lru_cache(maxsize=1)
def default_registry() -> RuleRegistry:
    """Return the process-wide default registry. Lazily built once."""
    return _build()
