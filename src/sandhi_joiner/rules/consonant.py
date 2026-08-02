"""हल् सन्धि — consonant sandhi rules.

Covers: anusvāra (8.3.23), jaśtva (8.2.39, 8.4.53), scutva / ṣṭutva
(8.4.40, 8.4.41), torli (8.4.60), jhayo ho (8.4.62), śaścho (8.4.63),
khari ca (8.4.55), coḥ kuḥ (8.2.30), ṅamuṭ-āgama (8.3.32), naś chavy
(8.3.7), nasal assimilation (8.4.45), tuk-āgama (6.1.73 / 6.1.75).
"""

from __future__ import annotations

from sandhi_joiner.rules._base import Context, SandhiRule

_VOWELS = set("aAiIuUfFxXeEoO")
_VOICED_STOPS = set("gGjJqQdDnbBmyrlvh")
_UNVOICED_STOPS = set("kKcCwWtTpP")


def _is_vowel(c: str) -> bool:
    return c in _VOWELS


def _is_voiced(c: str) -> bool:
    return c in _VOICED_STOPS or c in _VOWELS


def _end_is_consonant(ctx: Context) -> bool:
    return ctx.end and not _is_vowel(ctx.end) and ctx.end != "H"


# ─── 8.3.23  mo'nusvAraH ───────────────────────────────────────────────

def _anusvara_trigger(ctx: Context) -> bool:
    return ctx.end == "m" and ctx.start and not _is_vowel(ctx.start)


def _anusvara_apply(ctx: Context) -> str:
    return ctx.word1[:-1] + "M" + ctx.word2


ANUSVARA = SandhiRule(
    sutra="8.3.23",
    name_iast="mo'nusvAraH",
    name_devanagari="मोऽनुस्वारः",
    topic="consonant/anusvara",
    precedence=200,
    trigger=_anusvara_trigger,
    apply=_anusvara_apply,
    canonical_example=(("rAmam", "vande"), "rAmaMvande"),
    notes="pada-final m becomes anusvāra before any consonant.",
)


# ─── 6.1.73 / 6.1.75  tuk-āgama before `C` ─────────────────────────────

def _tuk_trigger(ctx: Context) -> bool:
    return _is_vowel(ctx.end) and ctx.start == "C"


def _tuk_apply(ctx: Context) -> str:
    return ctx.word1 + "c" + ctx.word2


TUK_AGAMA = SandhiRule(
    sutra="6.1.73",
    name_iast="Ce ca (+ dIrGAt padAntAd vA 6.1.75)",
    name_devanagari="छे च (+ दीर्घात्पदान्ताद्वा)",
    topic="consonant/tuk",
    precedence=200,
    trigger=_tuk_trigger,
    apply=_tuk_apply,
    canonical_example=(("Siva", "CAyA"), "SivacCAyA"),
    notes="V + ch → V c ch (tuk-āgama); long-vowel variant (6.1.75) makes it optional.",
)


# ─── Helpers for t/d rules ─────────────────────────────────────────────

def _final_td(ctx: Context) -> bool:
    return ctx.end in "td"


# 8.4.40  stoH ScunA ScuH  — t/d + c/ch → cc/cch
def _t_palatal_trigger(ctx: Context) -> bool:
    return _final_td(ctx) and ctx.start in "cC"


def _t_palatal_apply(ctx: Context) -> str:
    return ctx.word1[:-1] + "c" + ctx.word2


T_SCUTVA_PALATAL = SandhiRule(
    sutra="8.4.40",
    name_iast="stoH ScunA ScuH (t+c)",
    name_devanagari="स्तोः श्चुना श्चुः",
    topic="consonant/scutva/palatal",
    precedence=200,
    trigger=_t_palatal_trigger,
    apply=_t_palatal_apply,
    canonical_example=(("tad", "ca"), "tacca"),
    notes="t/d + c/ch → c + c/ch (ścutva).",
)


# 8.4.40  t/d + j/jh → jj
def _t_voiced_palatal_trigger(ctx: Context) -> bool:
    return _final_td(ctx) and ctx.start in "jJ"


def _t_voiced_palatal_apply(ctx: Context) -> str:
    return ctx.word1[:-1] + "j" + ctx.word2


T_SCUTVA_VOICED = SandhiRule(
    sutra="8.4.40",
    name_iast="stoH ScunA ScuH (t+j)",
    name_devanagari="स्तोः श्चुना श्चुः",
    topic="consonant/scutva/voiced",
    precedence=200,
    trigger=_t_voiced_palatal_trigger,
    apply=_t_voiced_palatal_apply,
    canonical_example=(("tat", "jalam"), "tajjalam"),
)


# 8.4.41  ṣṭunā ṣṭuḥ — t/d + ṭ/ṭh → ṭṭ/ṭṭh
def _t_retroflex_trigger(ctx: Context) -> bool:
    return _final_td(ctx) and ctx.start in "wW"


def _t_retroflex_apply(ctx: Context) -> str:
    return ctx.word1[:-1] + "w" + ctx.word2


T_STUTVA_RETROFLEX = SandhiRule(
    sutra="8.4.41",
    name_iast="zwunA zwuH (t+w)",
    name_devanagari="ष्टुना ष्टुः",
    topic="consonant/stutva/retroflex",
    precedence=200,
    trigger=_t_retroflex_trigger,
    apply=_t_retroflex_apply,
    canonical_example=(("tad", "wIkA"), "tawwIkA"),
)


# 8.4.41  t/d + ḍ/ḍh → ḍḍ
def _t_voiced_retroflex_trigger(ctx: Context) -> bool:
    return _final_td(ctx) and ctx.start in "qQ"


def _t_voiced_retroflex_apply(ctx: Context) -> str:
    return ctx.word1[:-1] + "q" + ctx.word2


T_STUTVA_VOICED_RETROFLEX = SandhiRule(
    sutra="8.4.41",
    name_iast="zwunA zwuH (t+q)",
    name_devanagari="ष्टुना ष्टुः",
    topic="consonant/stutva/voiced_retroflex",
    precedence=200,
    trigger=_t_voiced_retroflex_trigger,
    apply=_t_voiced_retroflex_apply,
    canonical_example=(("tat", "qayate"), "taqqayate"),
)


# 8.4.63  śaś cho'ṭi — t/d + ś → c + ch
def _t_sh_trigger(ctx: Context) -> bool:
    return _final_td(ctx) and ctx.start == "S"


def _t_sh_apply(ctx: Context) -> str:
    return ctx.word1[:-1] + "c" + "C" + ctx.word2[1:]


T_SH = SandhiRule(
    sutra="8.4.63 + 8.4.40",
    name_iast="SaS Cho'wi",
    name_devanagari="शश्छोऽटि",
    topic="consonant/scutva/sh_ch",
    precedence=200,
    trigger=_t_sh_trigger,
    apply=_t_sh_apply,
    canonical_example=(("tat", "SrutvA"), "tacCrutvA"),
    notes="t/d + ś → c + ch (chained through ścutva).",
)


# 8.4.60  tor li — t/d + l → ll
def _t_l_trigger(ctx: Context) -> bool:
    return _final_td(ctx) and ctx.start == "l"


def _t_l_apply(ctx: Context) -> str:
    return ctx.word1[:-1] + "l" + ctx.word2


T_L = SandhiRule(
    sutra="8.4.60",
    name_iast="torli",
    name_devanagari="तोर्लि",
    topic="consonant/torli",
    precedence=200,
    trigger=_t_l_trigger,
    apply=_t_l_apply,
    canonical_example=(("tat", "lakzaRam"), "tallakzaRam"),
)


# 8.4.62  jhayo ho — t/d + h → d + Dh
def _t_h_trigger(ctx: Context) -> bool:
    return _final_td(ctx) and ctx.start == "h"


def _t_h_apply(ctx: Context) -> str:
    return ctx.word1[:-1] + "d" + "D" + ctx.word2[1:]


T_H = SandhiRule(
    sutra="8.4.62",
    name_iast="Jayo ho'nyatarasyAm",
    name_devanagari="झयो होऽन्यतरस्याम्",
    topic="consonant/jhayo_ho",
    precedence=200,
    trigger=_t_h_trigger,
    apply=_t_h_apply,
    canonical_example=(("tat", "hitam"), "tadDitam"),
)


# ─── n-rule family (8.3.7, 8.4.40, 8.4.41 applied to n) ────────────────

# 8.4.40  n + j/jh → ñj/ñjh  (scutva for n)
def _n_voiced_palatal_trigger(ctx: Context) -> bool:
    return ctx.end == "n" and ctx.start in "jJ"


def _n_voiced_palatal_apply(ctx: Context) -> str:
    return ctx.word1[:-1] + "Y" + ctx.word2


N_SCUTVA_VOICED = SandhiRule(
    sutra="8.4.40",
    name_iast="stoH ScunA ScuH (n+j)",
    name_devanagari="स्तोः श्चुना श्चुः",
    topic="consonant/scutva/n_j",
    precedence=200,
    trigger=_n_voiced_palatal_trigger,
    apply=_n_voiced_palatal_apply,
    canonical_example=(("SArNgin", "jaya"), "SArNgiYjaya"),
)


# 8.4.41  n + ḍ/ḍh → ṇḍ/ṇḍh
def _n_voiced_retroflex_trigger(ctx: Context) -> bool:
    return ctx.end == "n" and ctx.start in "qQ"


def _n_voiced_retroflex_apply(ctx: Context) -> str:
    return ctx.word1[:-1] + "R" + ctx.word2


N_STUTVA_VOICED = SandhiRule(
    sutra="8.4.41",
    name_iast="zwunA zwuH (n+q)",
    name_devanagari="ष्टुना ष्टुः",
    topic="consonant/stutva/n_q",
    precedence=200,
    trigger=_n_voiced_retroflex_trigger,
    apply=_n_voiced_retroflex_apply,
    canonical_example=(("SArNgin", "QOkase"), "SArNgiRQOkase"),
)


# 8.4.40 variant  n + ś → ñ + ś
def _n_sh_trigger(ctx: Context) -> bool:
    return ctx.end == "n" and ctx.start == "S"


def _n_sh_apply(ctx: Context) -> str:
    return ctx.word1[:-1] + "Y" + ctx.word2


N_SH = SandhiRule(
    sutra="8.4.40",
    name_iast="stoH ScunA ScuH (n+S)",
    name_devanagari="स्तोः श्चुना श्चुः",
    topic="consonant/scutva/n_sh",
    precedence=200,
    trigger=_n_sh_trigger,
    apply=_n_sh_apply,
    canonical_example=(("SArNgin", "SArNgI"), "SArNgiYSArNgI"),
)


# 8.4.41  n + ṣ → ṇ + ṣ
def _n_retroflex_sibilant_trigger(ctx: Context) -> bool:
    return ctx.end == "n" and ctx.start == "z"


def _n_retroflex_sibilant_apply(ctx: Context) -> str:
    return ctx.word1[:-1] + "R" + ctx.word2


N_RETROFLEX_SIBILANT = SandhiRule(
    sutra="8.4.41",
    name_iast="zwunA zwuH (n+z)",
    name_devanagari="ष्टुना ष्टुः",
    topic="consonant/stutva/n_z",
    precedence=200,
    trigger=_n_retroflex_sibilant_trigger,
    apply=_n_retroflex_sibilant_apply,
    canonical_example=(("bAlAn", "zaRqa"), "bAlARzaRqa"),
)


# torli for n
def _n_l_trigger(ctx: Context) -> bool:
    return ctx.end == "n" and ctx.start == "l"


def _n_l_apply(ctx: Context) -> str:
    return ctx.word1[:-1] + "M" + "l" + ctx.word2[1:]


N_L = SandhiRule(
    sutra="8.4.60",
    name_iast="torli (n+l)",
    name_devanagari="तोर्लि",
    topic="consonant/torli/n_l",
    precedence=200,
    trigger=_n_l_trigger,
    apply=_n_l_apply,
    canonical_example=(("mahAn", "lABaH"), "mahAMlABaH"),
    notes="n + l → anusvāra + l. Strict Pāṇinian form has a nasalized l "
          "(often doubled in transcription); our SLP1 pipeline emits the "
          "anusvāra + plain l form matched by DCS surface conventions.",
)


# 8.3.7  naś chavy apraśān — n + c/ṭ/t unvoiced → M + sibilant + stop
def _naschavy_c_trigger(ctx: Context) -> bool:
    return ctx.end == "n" and ctx.start in "cC"


def _naschavy_c_apply(ctx: Context) -> str:
    return ctx.word1[:-1] + "M" + "S" + ctx.word2


NASCHAVY_C = SandhiRule(
    sutra="8.3.7",
    name_iast="naS Cavy aprSAn (n+c)",
    name_devanagari="नश्छव्यप्रशान्",
    topic="consonant/naschavy/c",
    precedence=250,   # more specific than generic scutva for n
    trigger=_naschavy_c_trigger,
    apply=_naschavy_c_apply,
    canonical_example=(("bAlAn", "ca"), "bAlAMSca"),
)


def _naschavy_t_trigger(ctx: Context) -> bool:
    return ctx.end == "n" and ctx.start in "tT"


def _naschavy_t_apply(ctx: Context) -> str:
    return ctx.word1[:-1] + "M" + "s" + ctx.word2


NASCHAVY_T = SandhiRule(
    sutra="8.3.7",
    name_iast="naS Cavy aprSAn (n+t)",
    name_devanagari="नश्छव्यप्रशान्",
    topic="consonant/naschavy/t",
    precedence=250,
    trigger=_naschavy_t_trigger,
    apply=_naschavy_t_apply,
    canonical_example=(("tAn", "tatra"), "tAMstatra"),
)


def _naschavy_w_trigger(ctx: Context) -> bool:
    return ctx.end == "n" and ctx.start in "wW"


def _naschavy_w_apply(ctx: Context) -> str:
    return ctx.word1[:-1] + "M" + "z" + ctx.word2


NASCHAVY_W = SandhiRule(
    sutra="8.3.7",
    name_iast="naS Cavy aprSAn (n+w)",
    name_devanagari="नश्छव्यप्रशान्",
    topic="consonant/naschavy/w",
    precedence=250,
    trigger=_naschavy_w_trigger,
    apply=_naschavy_w_apply,
    canonical_example=(("bAlAn", "wIkA"), "bAlAMzwIkA"),
)


# ─── 8.3.32  ṅamo hrasvād aci ṅamuṭ nityam  (namut-āgama) ───────────────

def _namut_trigger(ctx: Context) -> bool:
    if ctx.end not in "nNR" or not _is_vowel(ctx.start):
        return False
    if ctx.penult not in ("a", "i", "u", "f"):
        return False
    return True


def _namut_apply(ctx: Context) -> str:
    doubled = ctx.end + ctx.end
    return ctx.word1[:-1] + doubled + ctx.word2


NAMUT_AGAMA = SandhiRule(
    sutra="8.3.32",
    name_iast="NamohrasvAdaci NamuRnityam",
    name_devanagari="ङमो ह्रस्वादचि ङमुण्नित्यम्",
    topic="consonant/namut",
    precedence=200,
    trigger=_namut_trigger,
    apply=_namut_apply,
    canonical_example=(("hasan", "AyAti"), "hasannAyAti"),
    notes="n/ṅ/ṇ preceded by short vowel and followed by vowel → doubled.",
)


# ─── 8.4.45  yaro 'nunāsike 'nunāsiko vā  (nasal assimilation) ─────────

_NASAL_MAP = {"k": "N", "c": "N", "w": "R", "q": "R", "t": "n", "d": "n", "p": "m"}


def _nasal_assim_trigger(ctx: Context) -> bool:
    return ctx.end in "kcwptqd" and ctx.start in "nm"


def _nasal_assim_apply(ctx: Context) -> str:
    return ctx.word1[:-1] + _NASAL_MAP[ctx.end] + ctx.word2


NASAL_ASSIM = SandhiRule(
    sutra="8.4.45",
    name_iast="yaro'nunAsike'nunAsiko vA",
    name_devanagari="यरोऽनुनासिकेऽनुनासिको वा",
    topic="consonant/nasal_assim",
    precedence=200,
    trigger=_nasal_assim_trigger,
    apply=_nasal_assim_apply,
    canonical_example=(("jagat", "nATaH"), "jagannATaH"),
    notes="unvoiced stop + nasal → homorganic nasal + nasal.",
)


# ─── 8.4.53  jhalāṃ jaś jhaśi  (voicing before voiced stop) ────────────

_VOICING_MAP = {"k": "g", "c": "g", "w": "q", "t": "d", "p": "b"}


def _voicing_trigger(ctx: Context) -> bool:
    return ctx.end in _VOICING_MAP and _is_voiced(ctx.start)


def _voicing_apply(ctx: Context) -> str:
    return ctx.word1[:-1] + _VOICING_MAP[ctx.end] + ctx.word2


JASHTVA = SandhiRule(
    sutra="8.4.53",
    name_iast="JalAM jaS JaSi",
    name_devanagari="झलां जश् झशि",
    topic="consonant/jashtva",
    precedence=100,
    trigger=_voicing_trigger,
    apply=_voicing_apply,
    canonical_example=(("vAc", "vidAm"), "vAgvidAm"),
    notes="final unvoiced stop → voiced counterpart before voiced phoneme.",
)


# ─── 8.4.55  khari ca  (devoicing before unvoiced) ─────────────────────

_UNVOICING_MAP = {"g": "k", "j": "k", "q": "w", "d": "t", "b": "p"}


def _khari_ca_trigger(ctx: Context) -> bool:
    return ctx.end in _UNVOICING_MAP and ctx.start and not _is_voiced(ctx.start)


def _khari_ca_apply(ctx: Context) -> str:
    return ctx.word1[:-1] + _UNVOICING_MAP[ctx.end] + ctx.word2


KHARI_CA = SandhiRule(
    sutra="8.4.55",
    name_iast="Kari ca",
    name_devanagari="खरि च",
    topic="consonant/khari_ca",
    precedence=200,
    trigger=_khari_ca_trigger,
    apply=_khari_ca_apply,
    canonical_example=(("tad", "puruzaH"), "tatpuruzaH"),
    notes="voiced stop → unvoiced counterpart before unvoiced phoneme.",
)


# ─── 8.2.30  coḥ kuḥ  (c at pada-final → k before unvoiced) ────────────

def _coh_kuh_trigger(ctx: Context) -> bool:
    return ctx.end == "c" and ctx.start and not _is_voiced(ctx.start)


def _coh_kuh_apply(ctx: Context) -> str:
    return ctx.word1[:-1] + "k" + ctx.word2


COH_KUH = SandhiRule(
    sutra="8.2.30",
    name_iast="coH kuH",
    name_devanagari="चोः कुः",
    topic="consonant/coh_kuh",
    precedence=250,   # more specific than jashtva for final c
    trigger=_coh_kuh_trigger,
    apply=_coh_kuh_apply,
    canonical_example=(("vAc", "patiH"), "vAkpatiH"),
    notes="pada-final c → k before unvoiced (chained with khari ca).",
)


ALL_RULES: list[SandhiRule] = [
    ANUSVARA,
    TUK_AGAMA,
    T_SCUTVA_PALATAL,
    T_SCUTVA_VOICED,
    T_STUTVA_RETROFLEX,
    T_STUTVA_VOICED_RETROFLEX,
    T_SH,
    T_L,
    T_H,
    N_SCUTVA_VOICED,
    N_STUTVA_VOICED,
    N_SH,
    N_RETROFLEX_SIBILANT,
    N_L,
    NASCHAVY_C,
    NASCHAVY_T,
    NASCHAVY_W,
    NAMUT_AGAMA,
    NASAL_ASSIM,
    JASHTVA,
    KHARI_CA,
    COH_KUH,
]
