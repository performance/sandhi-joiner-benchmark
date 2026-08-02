"""Deterministic Pāṇinian sandhi joiner — dispatches to the rule registry.

This module used to host all sandhi logic as a set of monolithic
`_vowel_sandhi` / `_visarga_sandhi` / `_consonant_sandhi` functions plus
an `_APAVADA` dict of lexical exceptions. As of Phase B (2026-04-21),
the logic has been migrated to a per-sūtra `SandhiRule` registry under
`sandhi_joiner.rules`. Each rule carries its Aṣṭādhyāyī reference,
precedence (apavāda > utsarga), a trigger predicate, and an apply
function. The registry applies the first matching rule by precedence.

This file now only contains:
  - the public API (`join_padas`, `join_sentence`, `join_padas_traced`),
  - a thin backward-compat `_APAVADA` view derived from the registry for
    `lattice_splitter.py`'s reverse-apavāda LUT.

SLP1 cheat-sheet:
  Vowels: a A i I u U f F x X e E o O
  Stops:  k K g G N  c C j J Y  w W q Q R  t T d D n  p P b B m
  Others: y r l v S z s h H(visarga) M(anusvara)

Usage:
    from sandhi_joiner.joiner import join_padas, join_sentence

    join_padas("rAmaH", "gacCati")  # → "rAmogacCati"
    join_sentence(["rAmaH", "sItAm", "paSyati"])
"""

from __future__ import annotations


def _build_apavada_shim() -> dict[tuple[str, str], str]:
    """Derive the legacy `_APAVADA` dict from the rule registry.

    Kept as a backward-compat surface for `lattice_splitter.py`'s
    REVERSE_APAVADA lookup (and anyone else who imported it). Truth now
    lives in `sandhi_joiner.rules.apavada`.
    """
    from sandhi_joiner.rules import default_registry

    out: dict[tuple[str, str], str] = {}
    for rule in default_registry().rules():
        # Lexical apavāda rules have precedence 1000 and canonical_example
        # serves as the (word1, word2) → joined mapping.
        if rule.precedence >= 1000:
            (w1, w2), joined = rule.canonical_example
            out[(w1, w2)] = joined
    return out


# Lazily populated at first access — imports `rules` only when needed.
class _ApavadaView:
    def __init__(self) -> None:
        self._cache: dict[tuple[str, str], str] | None = None

    def _get(self) -> dict[tuple[str, str], str]:
        if self._cache is None:
            self._cache = _build_apavada_shim()
        return self._cache

    def items(self):
        return self._get().items()

    def __contains__(self, key: object) -> bool:
        return key in self._get()

    def __getitem__(self, key: tuple[str, str]) -> str:
        return self._get()[key]

    def __iter__(self):
        return iter(self._get())

    def __len__(self) -> int:
        return len(self._get())


_APAVADA = _ApavadaView()


# ----- Public API -----------------------------------------------------------


def join_padas(
    word1: str,
    word2: str,
    preserve_visarga_before_sibilant: bool = False,
    write_avagraha: bool = True,
    apply_yv_lopa: bool = False,
    apply_pragrhya: bool = True,
) -> str:
    """Join two consecutive padas with sandhi rules applied.

    Both inputs and output are in SLP1. Dispatches to the Pāṇinian rule
    registry (`sandhi_joiner.rules.default_registry`), which returns
    the first matching rule ordered by precedence (apavāda > utsarga).

    Flags:
      preserve_visarga_before_sibilant — tapaH + svADyAya = tapaHsvADyAya
        (default False, assimilates per 8.3.34 chain; True = preserve per
        the वा of वा शरि 8.3.36).
      write_avagraha — default True (Pāṇinian). When False, strips the `
        emitted by पूर्वरूप 6.1.109 (`te + api -> tepi` instead of `te'pi`).
      apply_yv_lopa — default False (LSK/Pāṇini canonical). When True,
        drops the y/v produced by अयादि 6.1.78 per लोपः शाकल्यस्य 8.3.19
        (so `hare + e -> harae` instead of the canonical `haraye`).
      apply_pragrhya — default True (Pāṇinian for true duals). When False,
        the pragṛhya block (1.1.11) is bypassed so words on the curated
        dual list undergo regular sandhi instead. Intended for cases
        where the corpus surface shows fusion of an ambiguous form
        (e.g., `kavI + aDanyaH -> kavyaDanyaH` via 6.1.77 yaṇ).
    """
    # Local import to avoid circularity at module-load time.
    from sandhi_joiner.rules import SandhiFlags, default_registry

    if word1.endswith("s") or word1.endswith("r"):
        word1 = word1[:-1] + "H"

    if not word1 or not word2:
        result = word1 + word2
    else:
        flags = SandhiFlags(
            write_avagraha=write_avagraha,
            preserve_visarga_before_sibilant=preserve_visarga_before_sibilant,
            apply_yv_lopa=apply_yv_lopa,
            apply_pragrhya=apply_pragrhya,
        )
        registry_result, _rule = default_registry().apply(word1, word2, flags)
        result = registry_result if registry_result is not None else word1 + word2

    if not write_avagraha:
        result = result.replace("'", "")
    return result


def join_padas_traced(
    word1: str,
    word2: str,
    preserve_visarga_before_sibilant: bool = False,
    write_avagraha: bool = True,
    apply_yv_lopa: bool = False,
    apply_pragrhya: bool = True,
) -> tuple[str, str | None]:
    """Same as `join_padas` but also returns the sūtra that fired (or None).

    Used by the bakeoff for per-sūtra error attribution and by tests
    that want to assert which rule was applied.
    """
    from sandhi_joiner.rules import SandhiFlags, default_registry

    if word1.endswith("s") or word1.endswith("r"):
        word1 = word1[:-1] + "H"

    if not word1 or not word2:
        return word1 + word2, None
    flags = SandhiFlags(
        write_avagraha=write_avagraha,
        preserve_visarga_before_sibilant=preserve_visarga_before_sibilant,
        apply_yv_lopa=apply_yv_lopa,
        apply_pragrhya=apply_pragrhya,
    )
    result, rule = default_registry().apply(word1, word2, flags)
    surface = result if result is not None else word1 + word2
    if not write_avagraha:
        surface = surface.replace("'", "")
    return surface, rule.sutra if rule is not None else None


def join_sentence(
    padas: list[str],
    *,
    use_spaces: bool = False,
    preserve_visarga_before_sibilant: bool = False,
    write_avagraha: bool = True,
    apply_yv_lopa: bool = False,
    apply_pragrhya: bool = True,
) -> str:
    """Join a list of padas into a sandhi'd sentence."""
    if not padas:
        return ""
    if len(padas) == 1:
        return padas[0]

    result = padas[0]
    for i in range(1, len(padas)):
        joined = join_padas(
            result,
            padas[i],
            preserve_visarga_before_sibilant=preserve_visarga_before_sibilant,
            write_avagraha=write_avagraha,
            apply_yv_lopa=apply_yv_lopa,
            apply_pragrhya=apply_pragrhya,
        )
        if use_spaces and joined == result + padas[i]:
            result = result + " " + padas[i]
        else:
            result = joined

    return result
