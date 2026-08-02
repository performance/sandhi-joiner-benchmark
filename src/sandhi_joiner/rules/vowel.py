"""अच् सन्धि — vowel sandhi rules (6.1.77, 6.1.78, 6.1.87, 6.1.88, 6.1.101, 6.1.109).

Each rule is a module-level SandhiRule object. All are collected by
`_build.py` into the default registry.
"""

from __future__ import annotations

from sandhi_joiner.rules._base import Context, SandhiRule

_A_CLASS = set("aA")
_I_CLASS = set("iI")
_U_CLASS = set("uU")
_R_CLASS = set("fF")
_L_CLASS = set("xX")
_VOWELS = set("aAiIuUfFxXeEoO")


def _is_vowel(c: str) -> bool:
    return c in _VOWELS


# ─── 6.1.101  akaH savarRe dIrGaH  (savarṇa dīrgha) ────────────────────

def _savarna_trigger(ctx: Context) -> bool:
    e, s = ctx.end, ctx.start
    return (
        (e in _A_CLASS and s in _A_CLASS)
        or (e in _I_CLASS and s in _I_CLASS)
        or (e in _U_CLASS and s in _U_CLASS)
        or (e in _R_CLASS and s in _R_CLASS)
    )


def _savarna_apply(ctx: Context) -> str:
    e = ctx.end
    out = "A" if e in _A_CLASS else "I" if e in _I_CLASS else "U" if e in _U_CLASS else "F"
    return ctx.word1[:-1] + out + ctx.word2[1:]


SAVARNA_DIRGHA = SandhiRule(
    sutra="6.1.101",
    name_iast="akaH savarRe dIrGaH",
    name_devanagari="अकः सवर्णे दीर्घः",
    topic="vowel/savarna_dirgha",
    precedence=100,
    trigger=_savarna_trigger,
    apply=_savarna_apply,
    canonical_example=(("rAma", "atra"), "rAmAtra"),
    notes="Homorganic vowels merge into their long counterpart.",
)


# ─── 6.1.88  vRddhir eci  (vṛddhi is apavāda of guṇa for a + e/o/ai/au) ─

def _vrddhi_trigger(ctx: Context) -> bool:
    return ctx.end in _A_CLASS and ctx.start in {"e", "E", "o", "O"}


def _vrddhi_apply(ctx: Context) -> str:
    out = "E" if ctx.start in {"e", "E"} else "O"
    return ctx.word1[:-1] + out + ctx.word2[1:]


VRDDHI = SandhiRule(
    sutra="6.1.88",
    name_iast="vfddhireci",
    name_devanagari="वृद्धिरेचि",
    topic="vowel/vrddhi",
    precedence=200,   # apavāda over 6.1.87 guṇa
    trigger=_vrddhi_trigger,
    apply=_vrddhi_apply,
    canonical_example=(("tasya", "Eva"), "tasyEva"),
    notes="a/ā + e/o/ai/au → ai/au (vṛddhi); overrides guṇa.",
)


# ─── 6.1.87  Ad guRaH  (guṇa) ───────────────────────────────────────────

def _guna_trigger(ctx: Context) -> bool:
    return ctx.end in _A_CLASS and ctx.start in (_I_CLASS | _U_CLASS | _R_CLASS | _L_CLASS)


def _guna_apply(ctx: Context) -> str:
    s = ctx.start
    if s in _I_CLASS:
        out = "e"
    elif s in _U_CLASS:
        out = "o"
    elif s in _R_CLASS:
        out = "ar"
    else:
        out = "al"
    return ctx.word1[:-1] + out + ctx.word2[1:]


GUNA = SandhiRule(
    sutra="6.1.87",
    name_iast="Ad guRaH",
    name_devanagari="आद्गुणः",
    topic="vowel/guna",
    precedence=100,
    trigger=_guna_trigger,
    apply=_guna_apply,
    canonical_example=(("rAma", "iti"), "rAmeti"),
    notes="a/ā + i/u/ṛ/ḷ → e/o/ar/al (guṇa).",
)


# ─── 6.1.109  eNaH padAntAd ati  (pūrvarūpa at padānta) ────────────────

def _purvarupa_trigger(ctx: Context) -> bool:
    return ctx.end in {"e", "o"} and ctx.start == "a"


def _purvarupa_apply(ctx: Context) -> str:
    # Emit avagraha unconditionally; write_avagraha flag strip handled by
    # join_padas post-processing.
    return ctx.word1 + "'" + ctx.word2[1:]


PURVARUPA = SandhiRule(
    sutra="6.1.109",
    name_iast="eNaH padAntAd ati",
    name_devanagari="एङः पदान्तादति",
    topic="vowel/purvarupa",
    precedence=150,   # narrower than ayādi (which fires on e/o + any vowel ≠ a)
    trigger=_purvarupa_trigger,
    apply=_purvarupa_apply,
    canonical_example=(("te", "api"), "te'pi"),
    notes="padānta e/o + a → e'/o' (avagraha).",
)


# ─── 6.1.78  eco'yavAyAvaH  (ayādi) ─────────────────────────────────────

def _ayadi_trigger(ctx: Context) -> bool:
    e, s = ctx.end, ctx.start
    if not _is_vowel(s):
        return False
    if e == "e" and s != "a":
        return True
    if e == "E":
        return True
    if e == "o" and s != "a":
        return True
    if e == "O":
        return True
    return False


def _ayadi_apply(ctx: Context) -> str:
    e = ctx.end
    yv = ctx.flags.apply_yv_lopa
    if e == "e":
        replacement = ("a" if yv else "ay")
    elif e == "E":
        replacement = ("A" if yv else "Ay")
    elif e == "o":
        replacement = ("a" if yv else "av")
    else:  # "O"
        replacement = ("A" if yv else "Av")
    return ctx.word1[:-1] + replacement + ctx.word2


AYADI = SandhiRule(
    sutra="6.1.78",
    name_iast="eco 'yavAyAvaH",
    name_devanagari="एचोऽयवायावः",
    topic="vowel/ayadi",
    precedence=100,
    trigger=_ayadi_trigger,
    apply=_ayadi_apply,
    canonical_example=(("hare", "e"), "haraye"),
    notes="e/o/ai/au + V (non-a) → ay/av/āy/āv + V. Optional lopa via "
          "8.3.19 controlled by apply_yv_lopa flag.",
)


# ─── 6.1.77  iko yaR aci  (yaṇ) ─────────────────────────────────────────

def _yan_trigger(ctx: Context) -> bool:
    e, s = ctx.end, ctx.start
    if not _is_vowel(s):
        return False
    if e in _I_CLASS and s not in _I_CLASS:
        return True
    if e in _U_CLASS and s not in _U_CLASS:
        return True
    if e in _R_CLASS and s not in _R_CLASS:
        return True
    return False


def _yan_apply(ctx: Context) -> str:
    e = ctx.end
    y = "y" if e in _I_CLASS else "v" if e in _U_CLASS else "r"
    return ctx.word1[:-1] + y + ctx.word2


YAN = SandhiRule(
    sutra="6.1.77",
    name_iast="iko yaR aci",
    name_devanagari="इको यणचि",
    topic="vowel/yan",
    precedence=100,
    trigger=_yan_trigger,
    apply=_yan_apply,
    canonical_example=(("prati", "aham"), "pratyaham"),
    notes="i/u/ṛ (ik) + V → y/v/r (yaṇ) + V.",
)


ALL_RULES: list[SandhiRule] = [
    SAVARNA_DIRGHA,
    VRDDHI,
    GUNA,
    PURVARUPA,
    AYADI,
    YAN,
]
