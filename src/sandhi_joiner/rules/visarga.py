"""विसर्ग सन्धि — visarga sandhi rules.

All rules here are gated on `word1.endswith('H')`. Each rule emits the
full joined surface, including the right-side remainder, so they can
handle avagraha insertion and stem-lengthening uniformly.

Rules (in approximate sūtra order):
  8.2.66  sasajuSo ruH        (underlying ru mechanism; no direct rule)
  6.1.113 ato roraplutAdaplute + 6.1.114 haSi ca   (aḥ + voiced → o)
  6.1.132 etattadoH sulopo…   (sa / eṣa drop before consonant)
  8.3.15  kharavasAnayoH…     (visarga preserved before khar)
  8.3.17  BoBagoaGoapUrvasya… (A-stem + voiced; AḥH → A + voiced)
  8.3.34  visarjanIyasya saH  (H → s before dental)
  8.3.36  vA Sari              (H before sibilant — optional)
  6.3.111 QralopepUrvasya…    (iḥ/uḥ + r — drop r, lengthen)
"""

from __future__ import annotations

from sandhi_joiner.rules._base import Context, SandhiRule

_A_CLASS = set("aA")
_VOWELS = set("aAiIuUfFxXeEoO")
_VOICED_STOPS = set("gGjJqQdDnbBmyrlvh")
_SIBILANTS = set("Szs")
_UNVOICED_STOPS = set("kKcCwWtTpP")

# Helpers --------------------------------------------------------------------

def _is_voiced(c: str) -> bool:
    return c in _VOICED_STOPS or c in _VOWELS


def _visarga_end(ctx: Context) -> bool:
    return ctx.end == "H"


# ─── 6.1.132  saH / ezaH exception  — drop visarga before consonant ─────

def _sah_exception_trigger(ctx: Context) -> bool:
    return ctx.word1 in ("saH", "ezaH") and ctx.start and ctx.start != "a"


def _sah_exception_apply(ctx: Context) -> str:
    # visarga drops entirely; we retain the space implicitly via concat
    return ctx.stem + ctx.word2


SA_ESHA = SandhiRule(
    sutra="6.1.132",
    name_iast="etattadoH sulopo'kor ananYsamAse hali",
    name_devanagari="एतत्तदोः सुलोपोऽकोरनञ्समासे हलि",
    topic="visarga/sah_esha",
    precedence=1000,  # lexical apavāda, wins over all general visarga rules
    trigger=_sah_exception_trigger,
    apply=_sah_exception_apply,
    canonical_example=(("saH", "gacCati"), "sagacCati"),
    notes="saḥ / eṣaḥ drop visarga before anything except initial-a "
          "(before initial-a the normal aḥ+a rule applies).",
)


# ─── punaH / antaH / prAtaH exception ───────────────────────────────────

def _punar_trigger(ctx: Context) -> bool:
    return ctx.word1 in ("punaH", "antaH", "prAtaH") and _is_voiced(ctx.start)


def _punar_apply(ctx: Context) -> str:
    s = ctx.start
    if s != "r":
        return ctx.stem + "r" + ctx.word2
    # before r: r drops and preceding vowel lengthens
    lengthen = {"a": "A", "i": "I", "u": "U", "f": "F"}
    p = ctx.penult
    if p in lengthen:
        return ctx.word1[:-2] + lengthen[p] + ctx.word2
    return ctx.stem + ctx.word2


PUNAR_EXCEPTION = SandhiRule(
    sutra="8.2.66 + 8.3.15",  # composite
    name_iast="sasajuzo ruH (punaH-class exception)",
    name_devanagari="ससजुषो रुः (punaH)",
    topic="visarga/punar",
    precedence=1000,  # lexical
    trigger=_punar_trigger,
    apply=_punar_apply,
    canonical_example=(("punaH", "atra"), "punaratra"),
    notes="punaḥ / antaḥ / prātaḥ keep visarga as r before voiced; "
          "before r the r drops and preceding vowel lengthens (6.3.111).",
)


# ─── 6.1.113 + 6.1.114  aH + voiced consonant → o ───────────────────────

def _aH_voiced_trigger(ctx: Context) -> bool:
    if not _visarga_end(ctx):
        return False
    if ctx.penult not in _A_CLASS:
        return False
    # Only for short a (penult == 'a'); long A handled by 8.3.17 branch.
    if ctx.penult != "a":
        return False
    s = ctx.start
    if not s:
        return False
    # aḥ + a → o + avagraha is handled by a separate trigger below.
    if s == "a":
        return False
    # Only fires before voiced consonant (not vowels, not unvoiced).
    return _is_voiced(s) and s not in _VOWELS


def _aH_voiced_apply(ctx: Context) -> str:
    return ctx.word1[:-2] + "o" + ctx.word2


AH_VOICED = SandhiRule(
    sutra="6.1.113+114",
    name_iast="ato roraplutAdaplute + haSi ca",
    name_devanagari="अतो रोरप्लुतादप्लुते + हशि च",
    topic="visarga/aH_voiced",
    precedence=150,
    trigger=_aH_voiced_trigger,
    apply=_aH_voiced_apply,
    canonical_example=(("rAmaH", "gacCati"), "rAmogacCati"),
    notes="short aḥ + voiced consonant (hash) → o.",
)


# ─── aḥ + a → o + avagraha  (6.1.113/114 + 6.1.109) ─────────────────────

def _aH_a_trigger(ctx: Context) -> bool:
    return (
        _visarga_end(ctx)
        and ctx.penult == "a"
        and ctx.start == "a"
    )


def _aH_a_apply(ctx: Context) -> str:
    # aḥ + a → o + avagraha; the 'a' of word2 becomes the avagraha marker
    return ctx.word1[:-2] + "o" + "'" + ctx.word2[1:]


AH_A = SandhiRule(
    sutra="6.1.113+109",
    name_iast="aH + a → o + avagraha",
    name_devanagari="अः + अ → ओ + ऽ",
    topic="visarga/aH_a",
    precedence=200,  # more specific than aH_voiced
    trigger=_aH_a_trigger,
    apply=_aH_a_apply,
    canonical_example=(("saH", "atra"), "so'tra"),
    notes="aḥ + a: visarga → o, a → avagraha (pūrvarūpa). "
          "write_avagraha=False strips the ` in join_padas post-processing.",
)


# ─── 8.3.17  ĀḥH + voiced → Ā + voiced ──────────────────────────────────

def _AH_voiced_trigger(ctx: Context) -> bool:
    return (
        _visarga_end(ctx)
        and ctx.penult == "A"
        and _is_voiced(ctx.start)
    )


def _AH_voiced_apply(ctx: Context) -> str:
    return ctx.word1[:-1] + ctx.word2


AH_LONG_VOICED = SandhiRule(
    sutra="8.3.17 + 8.3.22",
    name_iast="BoBagoaGoapUrvasya yo'Si + hali sarvezAm",
    name_devanagari="भोभगोअघोअपूर्वस्य योऽशि + हलि सर्वेषाम्",
    topic="visarga/AH_voiced",
    precedence=150,
    trigger=_AH_voiced_trigger,
    apply=_AH_voiced_apply,
    canonical_example=(("pInavakzAH", "gacCati"), "pInavakzAgacCati"),
    notes="long āḥ + voiced → ā (y inserted and dropped per Śākalya).",
)


# ─── 6.3.111  iḥ / uḥ + r  drop + lengthen ──────────────────────────────

def _rutva_r_trigger(ctx: Context) -> bool:
    return (
        _visarga_end(ctx)
        and ctx.penult not in _A_CLASS
        and ctx.start == "r"
    )


def _rutva_r_apply(ctx: Context) -> str:
    lengthen = {"a": "A", "i": "I", "u": "U", "f": "F"}
    p = ctx.penult
    if p in lengthen:
        return ctx.word1[:-2] + lengthen[p] + ctx.word2
    return ctx.stem + ctx.word2


RUTVA_R_LENGTHEN = SandhiRule(
    sutra="8.3.14 + 6.3.111",
    name_iast="ro ri + QralopepUrvasya dIrGo'RaH",
    name_devanagari="रो रि + ढ्रलोपे पूर्वस्य दीर्घोऽणः",
    topic="visarga/r_lengthen",
    precedence=200,
    trigger=_rutva_r_trigger,
    apply=_rutva_r_apply,
    canonical_example=(("HariH", "ramate"), "HarIramate"),
    notes="iḥ/uḥ before r: r drops, preceding vowel lengthens.",
)


# ─── 8.2.66  iḥ/uḥ + voiced (non-r) → r + voiced ────────────────────────

def _rutva_trigger(ctx: Context) -> bool:
    return (
        _visarga_end(ctx)
        and ctx.penult not in _A_CLASS
        and _is_voiced(ctx.start)
        and ctx.start != "r"
    )


def _rutva_apply(ctx: Context) -> str:
    return ctx.stem + "r" + ctx.word2


RUTVA = SandhiRule(
    sutra="8.2.66",
    name_iast="sasajuzo ruH",
    name_devanagari="ससजुषो रुः",
    topic="visarga/rutva",
    precedence=100,
    trigger=_rutva_trigger,
    apply=_rutva_apply,
    canonical_example=(("muniH", "ayam"), "munirayam"),
    notes="visarga after non-a vowel surfaces as r before voiced consonants.",
)


# ─── 8.3.36  vā śari  —  H before sibilant (optional) ──────────────────

def _H_sibilant_trigger(ctx: Context) -> bool:
    return _visarga_end(ctx) and ctx.start in _SIBILANTS


def _H_sibilant_apply(ctx: Context) -> str | None:
    if ctx.flags.preserve_visarga_before_sibilant:
        # visarga stays; falls through to plain concat in registry
        return None
    # assimilate: visarga → homorganic sibilant
    s = ctx.start
    sib = "S" if s == "S" else "z" if s == "z" else "s"
    return ctx.stem + sib + ctx.word2


H_BEFORE_SIBILANT = SandhiRule(
    sutra="8.3.36",
    name_iast="vA Sari",
    name_devanagari="वा शरि",
    topic="visarga/sibilant",
    precedence=200,
    trigger=_H_sibilant_trigger,
    apply=_H_sibilant_apply,
    canonical_example=(("rAmaH", "SatrUn"), "rAmaSSatrUn"),
    notes="vā makes this genuinely optional; flag "
          "preserve_visarga_before_sibilant=True yields the preserved form.",
)


# ─── 8.3.34  H + dental / palatal / retroflex → s / S / z ──────────────

def _H_stop_trigger(ctx: Context) -> bool:
    return _visarga_end(ctx) and ctx.start in "cCtTwW"


def _H_stop_apply(ctx: Context) -> str:
    s = ctx.start
    sib = "S" if s in "cC" else "z" if s in "wW" else "s"
    return ctx.stem + sib + ctx.word2


H_BEFORE_STOP = SandhiRule(
    sutra="8.3.34 (+ 8.4.40/41 chain)",
    name_iast="visarjanIyasya saH",
    name_devanagari="विसर्जनीयस्य सः",
    topic="visarga/stop",
    precedence=200,
    trigger=_H_stop_trigger,
    apply=_H_stop_apply,
    canonical_example=(("rAmaH", "ca"), "rAmaSca"),
    notes="visarga becomes the homorganic sibilant before c/ch, ṭ/ṭh, t/th.",
)


# ─── H + aH/Ah unvoiced consonant — visarga preserved (8.3.15 pāṇinian default)

def _H_preserved_trigger(ctx: Context) -> bool:
    if not _visarga_end(ctx):
        return False
    s = ctx.start
    if not s:
        return False
    # Before vowel non-a: visarga drops — handled below.
    # Before unvoiced stops: visarga stays (khar — k/K/p/P/t/T/w/W/c/C plus sibilants).
    # We've already handled c/t/w sibilant-conversion paths above, so this rule
    # kicks in for k/K/p/P specifically (true preservation).
    return s in "kKpP"


def _H_preserved_apply(ctx: Context) -> str:
    # Default (plain concat); registry would emit this anyway, but making it
    # explicit keeps the rule surface uniform and the canonical_example truthful.
    return ctx.word1 + ctx.word2


H_PRESERVED = SandhiRule(
    sutra="8.3.15",
    name_iast="kharavasAnayor visarjanIyaH",
    name_devanagari="खरवसानयोर्विसर्जनीयः",
    topic="visarga/preserved",
    precedence=120,
    trigger=_H_preserved_trigger,
    apply=_H_preserved_apply,
    canonical_example=(("rAmaH", "kaH"), "rAmaHkaH"),
    notes="visarga preserved before unvoiced velars / labials.",
)


# ─── aḥ/āḥ + vowel (non-a)  — visarga drops, hiatus remains ────────────

def _aH_vowel_trigger(ctx: Context) -> bool:
    return (
        _visarga_end(ctx)
        and ctx.penult in _A_CLASS
        and ctx.start in _VOWELS
        and ctx.start != "a"  # aH+a handled by AH_A
    )


def _aH_vowel_apply(ctx: Context) -> str:
    return ctx.stem + ctx.word2


AH_VOWEL_DROP = SandhiRule(
    sutra="8.2.66 + 8.3.19",
    name_iast="sasajuzo ruH + lopaH SAkalyasya",
    name_devanagari="ससजुषो रुः + लोपः शाकल्यस्य",
    topic="visarga/vowel_hiatus",
    precedence=100,
    trigger=_aH_vowel_trigger,
    apply=_aH_vowel_apply,
    canonical_example=(("padAtayaH", "AliKan"), "padAtayaAliKan"),
    notes="aḥ / āḥ before any vowel except a: visarga drops, hiatus.",
)


# ─── 8.3.17  bhoḥ / bhagoḥ / aghoḥ + voiced  — visarga drops ───────────

def _bho_class_trigger(ctx: Context) -> bool:
    return (
        ctx.word1 in ("BoH", "BagoH", "aGoH")
        and _is_voiced(ctx.start)
    )


def _bho_class_apply(ctx: Context) -> str:
    # Visarga drops; classical rendering keeps word boundary (space)
    return ctx.stem + " " + ctx.word2


BHO_CLASS = SandhiRule(
    sutra="8.3.17",
    name_iast="BoBagoaGoapUrvasya yo'Si",
    name_devanagari="भोभगोअघोअपूर्वस्य योऽशि",
    topic="visarga/bho",
    precedence=1000,  # lexical; wins over the general RUTVA_R_LENGTHEN fallback
    trigger=_bho_class_trigger,
    apply=_bho_class_apply,
    canonical_example=(("BoH", "rAjan"), "Bo rAjan"),
    notes="The three bho/bhago/agho vocatives drop visarga entirely "
          "before any voiced phoneme. A y is inserted per 8.3.17 proper, "
          "then drops per śākalya (8.3.22); net effect is loss + hiatus.",
)


ALL_RULES: list[SandhiRule] = [
    SA_ESHA,
    PUNAR_EXCEPTION,
    BHO_CLASS,
    AH_A,
    AH_VOICED,
    AH_LONG_VOICED,
    RUTVA_R_LENGTHEN,
    RUTVA,
    H_BEFORE_SIBILANT,
    H_BEFORE_STOP,
    H_PRESERVED,
    AH_VOWEL_DROP,
]
