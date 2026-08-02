"""Transliteration between Sanskrit writing schemes.

Our canonical internal encoding is SLP1 (case-sensitive ASCII, one symbol
per Sanskrit phoneme — ideal for string processing). Surface display prefers
Devanagari. API-level queries accept any of the supported schemes.

We wrap `vidyut.lipi` for the actual transliteration; this module adds
script detection, NFC normalization, and convenience helpers.
"""

from __future__ import annotations

import unicodedata
from enum import Enum

from vidyut.lipi import Scheme as VidyutScheme
from vidyut.lipi import transliterate as _vidyut_transliterate


class Script(str, Enum):
    """Sanskrit writing schemes we explicitly support at the API surface."""

    SLP1 = "slp1"
    DEVANAGARI = "devanagari"
    IAST = "iast"
    ISO15919 = "iso15919"
    HK = "hk"                 # Harvard-Kyoto
    ITRANS = "itrans"
    VELTHUIS = "velthuis"
    WX = "wx"
    KANNADA = "kannada"
    TELUGU = "telugu"
    BENGALI = "bengali"


# Map our Script enum to vidyut's internal Scheme.
_VIDYUT_MAP: dict[Script, VidyutScheme] = {
    Script.SLP1: VidyutScheme.Slp1,
    Script.DEVANAGARI: VidyutScheme.Devanagari,
    Script.IAST: VidyutScheme.Iast,
    Script.ISO15919: VidyutScheme.Iso15919,
    Script.HK: VidyutScheme.HarvardKyoto,
    Script.ITRANS: VidyutScheme.Itrans,
    Script.VELTHUIS: VidyutScheme.Velthuis,
    Script.WX: VidyutScheme.Wx,
    Script.KANNADA: VidyutScheme.Kannada,
    Script.TELUGU: VidyutScheme.Telugu,
    Script.BENGALI: VidyutScheme.Bengali,
}


def nfc(text: str) -> str:
    """Unicode NFC normalization. Idempotent and safe to call repeatedly."""
    return unicodedata.normalize("NFC", text)


def transliterate(text: str, source: Script | str, target: Script | str) -> str:
    """Convert `text` from `source` script to `target` script.

    Text is NFC-normalized on both input and output. Both source and target
    may be passed as `Script` enums or as their string values.
    """
    src = Script(source) if isinstance(source, str) else source
    dst = Script(target) if isinstance(target, str) else target
    if src == dst:
        return nfc(text)
    out = _vidyut_transliterate(nfc(text), _VIDYUT_MAP[src], _VIDYUT_MAP[dst])
    return nfc(out)


# ----- Script detection ------------------------------------------------------
# Detection operates on Unicode ranges for Brahmic scripts and on character
# frequency heuristics for Romanization schemes. Brahmic detection is exact;
# Romanization detection uses distinguishing character sets.

_DEVANAGARI_RANGE = (0x0900, 0x097F)
_BENGALI_RANGE = (0x0980, 0x09FF)
_KANNADA_RANGE = (0x0C80, 0x0CFF)
_TELUGU_RANGE = (0x0C00, 0x0C7F)

# IAST uses these diacritics exclusively (not present in SLP1/HK/ITRANS/etc.)
_IAST_DIACRITICS = set("āīūṛṝḷḹēōṃḥṅñṭḍṇśṣĀĪŪṚṜḶḸĒŌṂḤṄÑṬḌṆŚṢ")

# ITRANS-specific digraphs that are rare/absent in HK.
_ITRANS_MARKERS = ("RRi", "LLi", "~N", "~n", ".N", ".m")

# Velthuis uses dotted notation: .t .d .n .s .r .l etc. followed by letters.
_VELTHUIS_MARKERS = (".t", ".d", ".n", ".s", ".r", ".l", ".m", ".h", "~n", '"s')

# WX scheme uses capital letters for aspirated/retroflex consonants (Kh, Gh,
# etc.) plus some unusual assignments like 'M' for anusvara and 'H' for
# visarga — same as SLP1 at the surface. Distinguishing SLP1 from WX requires
# looking at specific letters. We treat WX detection as a fallback only.


def _has_brahmic(text: str, range_: tuple[int, int]) -> bool:
    lo, hi = range_
    return any(lo <= ord(ch) <= hi for ch in text)


def detect_script(text: str) -> Script:
    """Best-effort detection of the writing scheme of a Sanskrit string.

    Returns the most likely `Script`. Favors exact Brahmic block matches
    first, then disambiguates Roman schemes by distinguishing character sets.
    Defaults to SLP1 for ambiguous ASCII input (our canonical form).
    """
    if not text:
        return Script.SLP1

    text = nfc(text)

    # Exact Brahmic detection — look for code points in each block.
    if _has_brahmic(text, _DEVANAGARI_RANGE):
        return Script.DEVANAGARI
    if _has_brahmic(text, _BENGALI_RANGE):
        return Script.BENGALI
    if _has_brahmic(text, _KANNADA_RANGE):
        return Script.KANNADA
    if _has_brahmic(text, _TELUGU_RANGE):
        return Script.TELUGU

    # IAST: any of the IAST diacritics present.
    if any(ch in _IAST_DIACRITICS for ch in text):
        # Discriminate IAST vs. ISO15919: ISO uses ē and ō (long e/o) which
        # are absent in IAST for Sanskrit; IAST uses only ā ī ū ṛ ṝ ḷ ḹ ṃ ḥ
        # etc. and never ē/ō. If we see ē or ō, guess ISO15919.
        if any(ch in "ēōĒŌ" for ch in text):
            return Script.ISO15919
        return Script.IAST

    # Velthuis markers.
    if any(m in text for m in _VELTHUIS_MARKERS):
        return Script.VELTHUIS

    # ITRANS markers.
    if any(m in text for m in _ITRANS_MARKERS):
        return Script.ITRANS

    # Harvard-Kyoto vs. SLP1: HK uses digraphs (kh, gh, ch, jh, th, dh, ph, bh,
    # zh, sh) and capitalization only for retroflex (T Th D Dh N S) and long
    # vowels (A I U R lR E O). SLP1 uses single capital letters for aspirated
    # stops (K G C J T D P B), long vowels (A I U F X), palatal/guttural
    # nasals (Y N), retroflex (W w q Q R z), and anusvara/visarga (M H).
    # Distinguishing markers unique to SLP1:
    #   B (bh), C (ch), D (dh), G (gh), J (jh), K (kh), P (ph), T (th),
    #   F (ṝ), X (ḹ), f (ṛ), x (ḷ), z (ṣ), S (ś), q (ḍ), Q (ḍh), w (ṭ),
    #   W (ṭh), Y (ñ)
    slp1_unique_caps = "BCDGJKPTFXYWQ"
    if any(ch in slp1_unique_caps for ch in text):
        return Script.SLP1
    # Also check for SLP1-unique lowercase markers.
    if any(ch in "fxzq" for ch in text):
        return Script.SLP1
    # Vowel long-form capitals (A I U R E O) are ambiguous between HK and SLP1;
    # fall through.
    if any(ch in "AIUREOЗ" for ch in text):
        # Both schemes use these; default to SLP1 (our canonical).
        return Script.SLP1

    # Default: Harvard-Kyoto (all-lowercase Romanization is the most common
    # ambiguous case; HK is a very permissive superset).
    return Script.HK


def to_slp1(text: str, source: Script | str | None = None) -> str:
    """Convert `text` to SLP1. If `source` is None, auto-detect."""
    if source is None:
        source = detect_script(text)
    return transliterate(text, source, Script.SLP1)


def to_devanagari(text: str, source: Script | str | None = None) -> str:
    """Convert `text` to Devanagari. If `source` is None, auto-detect."""
    if source is None:
        source = detect_script(text)
    return transliterate(text, source, Script.DEVANAGARI)


def to_iast(text: str, source: Script | str | None = None) -> str:
    """Convert `text` to IAST. If `source` is None, auto-detect."""
    if source is None:
        source = detect_script(text)
    return transliterate(text, source, Script.IAST)
