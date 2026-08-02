"""Core dataclasses for the Pāṇinian sandhi rule registry.

Each rule is a `SandhiRule` with an explicit sūtra reference, a
precedence (higher = more specific / apavāda), a trigger predicate,
and an apply function. Rules operate on a `Context` that carries the
two padas + sandhi flags.

Three flag variants control optional-rule behavior:
  write_avagraha                    — emit `'` in pūrvarūpa (6.1.109);
                                      default True (Pāṇinian)
  preserve_visarga_before_sibilant  — keep `H` before `S/z/s` per the
                                      `vA` of 8.3.36; default False
                                      (assimilated form is more common
                                      in corpora)
  apply_yv_lopa                     — drop y/v in ayādi per 8.3.19;
                                      default False (LSK-canonical
                                      `hare + e → haraye`, not `harae`)
  apply_pragrhya                    — honor the pragṛhya block (1.1.11
                                      and friends) on dual-ending ī/ū/e
                                      forms; default True (correct for
                                      duals). Set False when the surface
                                      shows fusion (`kavyadhanyaḥ` from
                                      `kavī aDanyaḥ`), which means the
                                      ambiguous `kavī` is not in fact a
                                      pragṛhya dual in this context.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class SandhiFlags:
    """Flag variants controlling optional sandhi rules."""
    write_avagraha: bool = True
    preserve_visarga_before_sibilant: bool = False
    apply_yv_lopa: bool = False
    apply_pragrhya: bool = True


@dataclass(frozen=True)
class Context:
    """Context presented to a sandhi rule at a single word boundary."""
    word1: str
    word2: str
    flags: SandhiFlags

    @property
    def end(self) -> str:
        return self.word1[-1] if self.word1 else ""

    @property
    def start(self) -> str:
        return self.word2[0] if self.word2 else ""

    @property
    def penult(self) -> str:
        return self.word1[-2] if len(self.word1) >= 2 else ""

    @property
    def stem(self) -> str:
        """word1 minus its last char — convenience for visarga / ayādi rules."""
        return self.word1[:-1] if self.word1 else ""


@dataclass(frozen=True)
class SandhiRule:
    """One Pāṇinian sandhi rule, self-contained.

    Fields:
      sutra            Aṣṭādhyāyī reference, e.g. "6.1.87".
      name_iast        IAST transliteration of the sūtra name.
      name_devanagari  Devanāgarī form.
      topic            Classification tag (e.g. "vowel/guna").
      precedence       Higher wins. Lexical apavāda = 1000; narrower
                       phonetic apavāda = 200; generic utsarga = 100.
      trigger          Predicate on Context.
      apply            Context → joined surface string (None = inapplicable).
      canonical_example  ((word1, word2), expected_surface) — used by
                       the registry test harness.
      notes            Optional free-text.
    """
    sutra: str
    name_iast: str
    name_devanagari: str
    topic: str
    precedence: int
    trigger: Callable[[Context], bool]
    apply: Callable[[Context], str | None]
    canonical_example: tuple[tuple[str, str], str]
    notes: str = ""
