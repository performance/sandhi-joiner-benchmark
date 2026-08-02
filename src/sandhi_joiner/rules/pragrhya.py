"""प्रकृतिभाव — pragṛhya rules (1.1.11, 6.1.125).

Pragṛhya *blocks* sandhi entirely. A word tagged as pragṛhya retains
its form when followed by a vowel — no savarṇa, yaṇ, guṇa, vṛddhi,
pūrvarūpa, or ayādi applies. The classic case is dual-ending ī/ū/e
in nominals (1.1.11 īdūded dvivacanaṃ pragṛhyam).

Proper handling requires morphological context (is word1 a dual?).
As a short-term workaround we maintain a small hand-curated set of
common dual pragṛhyas from the classical texts; longer-term this
moves to Stage 3 (morphological analyzer) and flows through as a
`Context.tags` entry.

The rule has precedence 2000 — higher than any apavāda so it can
veto sandhi outright.
"""

from __future__ import annotations

from sandhi_joiner.rules._base import Context, SandhiRule

_VOWELS = set("aAiIuUfFxXeEoO")

# Hand-curated dual pragṛhya forms (dvivacana ending in ī/ū/e).
# This set exists as a stop-gap until the morphological analyzer in
# Stage 3 can tag arbitrary forms as dual. Each entry's ī/ū/e ending
# SHOULD be a true dual suffix in classical Sanskrit; any of the
# common-declension dual pairs can be added here as we need them.
_PRAGRHYA_DUAL_WORDS: set[str] = {
    # masculine a-stem dual: -au
    # (-au ending already blocks most sandhi via ayādi-O anyway)
    # masculine i-stem dual: -ī
    "kavI", "agnI", "hariH",  # well-known examples
    # neuter dual in -ī:
    "vArI",
    # feminine ī-stem dual in -ī:
    "nadyO", "devyO",  # -yau form
    # u-stem dual: -ū
    "sADU", "paSU", "viSvasAdU",
    # feminine ū-stem dual: -ū
    "vaDU", "camU",
    # pronouns that are pragṛhya in dual
    "amI", "imO",
}


def _pragrhya_trigger(ctx: Context) -> bool:
    # Word1 must be in our dual pragṛhya set; word2 must start with a vowel
    # (pragṛhya blocks vowel sandhi specifically). The `apply_pragrhya`
    # flag lets callers disable this veto when the surface evidence shows
    # fusion — the curated set has lexically ambiguous entries (e.g.,
    # `kavI` is dual-pragṛhya AS WELL AS several other inflections that
    # do undergo yaṇ); without morphological context we can't tell which
    # interpretation the corpus intended.
    if not ctx.flags.apply_pragrhya:
        return False
    if not ctx.word1 or not ctx.start:
        return False
    if ctx.start not in _VOWELS:
        return False
    return ctx.word1 in _PRAGRHYA_DUAL_WORDS


def _pragrhya_apply(ctx: Context) -> str:
    # Pragṛhya preserves the hiatus. Classical printing retains a visible
    # space between the two padas. We preserve word1 + word2 verbatim
    # (caller can collapse spaces downstream if needed for surface match).
    return ctx.word1 + " " + ctx.word2


PRAGRHYA_DUAL = SandhiRule(
    sutra="1.1.11",
    name_iast="IdUded dvivacanaM pragfhyam",
    name_devanagari="ईदूदेद्द्विवचनं प्रगृह्यम्",
    topic="prakrtibhava/pragrhya/dual",
    precedence=2000,  # higher than any apavāda — vetoes sandhi
    trigger=_pragrhya_trigger,
    apply=_pragrhya_apply,
    canonical_example=(("kavI", "etO"), "kavI etO"),
    notes="Dual-ending ī/ū/e blocks sandhi entirely. Currently limited "
          "to a hand-curated set; extends automatically when Stage 3 "
          "morphological analyzer provides Context tags.",
)


ALL_RULES: list[SandhiRule] = [
    PRAGRHYA_DUAL,
]
