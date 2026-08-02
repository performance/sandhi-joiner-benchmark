"""अपवाद — lexical exceptions that bypass the general phonetic rules.

Each entry is a SandhiRule with precedence 1000 (higher than any
phonetic rule), triggered by an exact `(word1, word2)` match. Sūtra
references tie the specific exceptions to the classical tradition.
"""

from __future__ import annotations

from sandhi_joiner.rules._base import Context, SandhiRule


def _make_lexical_apavada(
    sutra: str,
    name_iast: str,
    name_devanagari: str,
    topic: str,
    word1: str,
    word2: str,
    joined: str,
    notes: str = "",
) -> SandhiRule:
    """Factory for lexical (word1, word2) → joined apavāda rules.

    Captures word1/word2/joined by value; closures below do the match.
    """
    def trigger(ctx: Context, w1=word1, w2=word2) -> bool:
        return ctx.word1 == w1 and ctx.word2 == w2

    def apply(ctx: Context, j=joined) -> str:
        return j

    return SandhiRule(
        sutra=sutra,
        name_iast=name_iast,
        name_devanagari=name_devanagari,
        topic=topic,
        precedence=1000,
        trigger=trigger,
        apply=apply,
        canonical_example=((word1, word2), joined),
        notes=notes,
    )


# 6.1.89  etyedhatyUThsu — vṛddhi in eti / edhati / ūṭh-class roots.
# The rule says "a/ā + eti-root / edhati-root / ūṭh-suffix → E/O (vṛddhi)".
# We encode individual lexical instances. Full generalization requires
# morphological context (is the second word an eti/edhati root or ūṭh affix)
# which lives with the analyzer in Stage 3.

PRAUDHA = _make_lexical_apavada(
    "6.1.89", "etyeDatyUWsu", "एत्येधत्यूठ्सु", "apavada/vrddhi/praudha",
    "pra", "UQa", "prOQa",
    "ūṭh-class past participle (ūḍha): pra + ūḍha → prauḍha (vṛddhi, not guṇa).",
)

PRAUDHI = _make_lexical_apavada(
    "6.1.89", "etyeDatyUWsu", "एत्येधत्यूठ्सु", "apavada/vrddhi/praudhi",
    "pra", "UQi", "prOQi", "feminine of prauḍha",
)

PRAUHA = _make_lexical_apavada(
    "6.1.89", "etyeDatyUWsu", "एत्येधत्यूठ्सु", "apavada/vrddhi/prauha",
    "pra", "Uha", "prOha",
    "pra + ūha (reasoning): → prauha (vṛddhi).",
)

AKSHAUHINI = _make_lexical_apavada(
    "6.1.89", "etyeDatyUWsu", "एत्येधत्यूठ्सु", "apavada/vrddhi/akshauhini",
    "akza", "UhinI", "akzOhiRI",
    "akṣa + ūhinī → akṣauhiṇī (army division); also triggers n→ṇ.",
)

PRE_ETI = _make_lexical_apavada(
    "6.1.89", "etyeDatyUWsu", "एत्येधत्यूठ्सु", "apavada/vrddhi/eti",
    "upa", "eti", "upEti",
    "upa + eti (i-root): a+e → E (vṛddhi).",
)

PRA_EDHATE = _make_lexical_apavada(
    "6.1.89", "etyeDatyUWsu", "एत्येधत्यूठ्सु", "apavada/vrddhi/edhate",
    "pra", "eDate", "prEDate",
    "pra + edhate (edh-root): a+e → E (vṛddhi).",
)

PRA_EZA = _make_lexical_apavada(
    "6.1.88", "vRddhireci", "वृद्धिरेचि", "apavada/vrddhi/general",
    "pra", "eza", "prEza",
    "pra + eṣa: reducible to plain vṛddhi 6.1.88; kept as lexical for symmetry.",
)

PRA_EZYA = _make_lexical_apavada(
    "6.1.88", "vRddhireci", "वृद्धिरेचि", "apavada/vrddhi/general",
    "pra", "ezya", "prEzya",
    "pra + eṣya: reducible to plain vṛddhi 6.1.88.",
)


# 6.1.91  upasargād ṛti dhātau — vṛddhi when upasarga meets ṛ-initial dhātu.

PRA_RCCHATI = _make_lexical_apavada(
    "6.1.91", "upasargAd fti DAtO", "उपसर्गादृति धातौ", "apavada/vrddhi/upasarga_r",
    "pra", "fcCati", "prArcCati",
    "upasarga + ṛ-initial dhātu: a+ṛ → Ar (vṛddhi, not guṇa ar).",
)

SUKHA_RTA = _make_lexical_apavada(
    "6.1.91", "upasargAd fti DAtO (lexical)", "उपसर्गादृति धातौ", "apavada/vrddhi/upasarga_r",
    "suKa", "fta", "suKArta",
    "suKa + ṛta: a+ṛ → Ar (vṛddhi).",
)


# 6.1.95  omāṅośca — Om / āṅ get pararūpa (a + Om → Om)

SIVA_OM = _make_lexical_apavada(
    "6.1.95", "omANoSca", "ओमाङोश्च", "apavada/pararupa/om",
    "Siva", "Om", "SivOm",
    "a + Om → Om; Om is one of the two exceptions where pararūpa wins.",
)


# sva + Ira → svaira family (traditional examples)

SVA_IRA = _make_lexical_apavada(
    "6.1.89 (class)", "sva-class vfddhi", "स्व class", "apavada/vrddhi/sva",
    "sva", "Ira", "svEra",
    "sva + īra → svaira (traditional lexical exception, classically attributed "
    "to the 6.1.89 tradition).",
)

SVA_IRIN = _make_lexical_apavada(
    "6.1.89 (class)", "sva-class vfddhi", "स्व class", "apavada/vrddhi/sva",
    "sva", "Irin", "svErin",
    "sva + īrin → svairin.",
)


# 6.1.94  eṅi pararūpam  — upasarga + e-initial (non-eti/edhati) → pararūpa.
# The full rule requires morph context (is word2 an eti/edhati root?). We
# encode known lexical instances here; the morph-aware version lands when
# Stage 3 analyzer provides tags.

PRA_ERAYA = _make_lexical_apavada(
    "6.1.94", "eNi pararUpam", "एङि पररूपम्", "apavada/pararupa/eni",
    "pra", "eraya", "preraya",
    "pra + eraya (non-eti/eḍati e-initial): a + e → e (pararūpa, not vṛddhi).",
)


ALL_RULES: list[SandhiRule] = [
    PRAUDHA,
    PRAUDHI,
    PRAUHA,
    AKSHAUHINI,
    PRE_ETI,
    PRA_EDHATE,
    PRA_EZA,
    PRA_EZYA,
    PRA_RCCHATI,
    SUKHA_RTA,
    SIVA_OM,
    SVA_IRA,
    SVA_IRIN,
    PRA_ERAYA,
]
