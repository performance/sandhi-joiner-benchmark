"""sandhi_joiner.rules — Pāṇinian sandhi rule registry.

Public surface:
    from sandhi_joiner.rules import (
        SandhiRule, RuleRegistry, Context, SandhiFlags,
        default_registry,
    )
"""

from sandhi_joiner.rules._base import Context, SandhiFlags, SandhiRule
from sandhi_joiner.rules._build import default_registry
from sandhi_joiner.rules.registry import RuleRegistry

__all__ = [
    "Context",
    "SandhiFlags",
    "SandhiRule",
    "RuleRegistry",
    "default_registry",
]
