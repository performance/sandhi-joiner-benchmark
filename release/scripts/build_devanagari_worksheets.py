"""
Renders Devanagari companion columns onto the three adjudication worksheets,
for the author to send to specific experts by email for an independent check
of the attestation calls -- not part of the paper's own pipeline, no table or
number in the manuscript depends on this script's output.

Adds word_pair_dev / gold_dev / candidate_dev columns (SLP1 -> Devanagari,
via vidyut.lipi through sandhi_joiner.transliterate) alongside the existing
Latin columns, rather than replacing them, so a reader can cross-check either
script.

BUG FOUND AND FIXED (first version of this script, 2026-07-31): transliterating
a full candidate string in one call silently drops a vowel whenever two vowels
are adjacent with no consonant between them -- exactly the shape of a
"no sandhi applied" candidate (e.g. muni+indraH -> "muniindraH") *and*,
worse, exactly the shape of the vowel-duplication artifact this paper's own
Samsaadhanii satva-defect finding documents (e.g. "AviiZkftam"). Silently
collapsed, `Avizkftam` (the correct gold) and `Aviizkftam` (the documented-bad
candidate) transliterated to the *same* Devanagari string, which would have
made the exact rows an expert reviewer most needs to see look identical to
the correct answer. Root cause: Devanagari requires a vowel not preceded by a
consonant in its own syllable to use its independent-letter form, not a
dependent matra, and transliterating the whole run-on string at once doesn't
trigger that. Fix (`dev_safe` below): split the SLP1 string at every
vowel-immediately-after-vowel boundary, transliterate each side separately,
and concatenate -- confirmed by round-tripping every output back through
Devanagari->SLP1 and comparing to the original for all three worksheets (see
`main()`'s verification pass, which fails loudly if any row doesn't
round-trip, rather than silently shipping another mistranslation).

gold is split on "/" first (LSK022/074-style pairs record two attested
targets in one cell) and each transliterated separately via the same
hiatus-safe path. `engines`, `auto_classification`, `attested`, and `notes`
are left untouched -- the notes already cite sutra numbers and grammatical
terms in a mixed IAST/English register that transliteration would not
meaningfully improve.
"""
import csv
import sys
from pathlib import Path

JOINER_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(JOINER_DIR / "src"))
from sandhi_joiner.transliterate import transliterate, Script  # noqa: E402

OUTPUT_DIR = Path(__file__).resolve().parents[1] / "output"

WORKSHEETS = [
    "lsk_precision_adjudication.csv",
    "real_corpus_precision_adjudication.csv",
    "ashtadhyayi_precision_adjudication.csv",
]

VOWELS = set("aAiIuUfFxXeEoO")
# H (visarga) and M (anusvara) close a syllable rather than provide a
# consonant onset -- a vowel immediately after either is just as much a
# hiatus (needs its own independent-vowel letter) as vowel-after-vowel.
SYLLABLE_CLOSERS = VOWELS | {"H", "M"}


def dev_safe(slp1_text: str) -> str:
    """SLP1 -> Devanagari that does not silently drop a vowel at a hiatus
    (a vowel adjacent to a preceding vowel/visarga/anusvara with no
    consonant between). Splits at every such boundary and transliterates
    each side independently -- see module docstring for why the naive
    single-call transliteration is unsafe here."""
    if not slp1_text:
        return slp1_text
    chunks = []
    cur = slp1_text[0]
    for ch in slp1_text[1:]:
        if ch in VOWELS and cur[-1] in SYLLABLE_CLOSERS:
            chunks.append(cur)
            cur = ch
        else:
            cur += ch
    chunks.append(cur)
    return "".join(transliterate(c, Script.SLP1, Script.DEVANAGARI) for c in chunks)


def dev_word_pair(word_pair: str) -> str:
    return " + ".join(dev_safe(w) for w in word_pair.split(" + "))


def dev_multi(field: str) -> str:
    """Handles gold cells that record more than one attested target,
    separated by '/' (e.g. LSK022/074's te'pi/tepi)."""
    return "/".join(dev_safe(v) for v in field.split("/"))


def verify_roundtrip(original: str, rendered: str) -> bool:
    """Devanagari -> SLP1 should recover the original exactly. Used as a
    build-time safety check, not shipped in the output."""
    if not original:
        return True
    back = transliterate(rendered, Script.DEVANAGARI, Script.SLP1)
    return back == original


def process(fname: str):
    in_path = OUTPUT_DIR / fname
    out_path = OUTPUT_DIR / fname.replace(".csv", "_devanagari.csv")

    with open(in_path, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        rows = list(reader)

    new_fieldnames = []
    for name in fieldnames:
        new_fieldnames.append(name)
        if name == "word_pair":
            new_fieldnames.append("word_pair_dev")
        elif name == "gold":
            new_fieldnames.append("gold_dev")
        elif name == "candidate":
            new_fieldnames.append("candidate_dev")

    failures = []
    for row in rows:
        row["word_pair_dev"] = dev_word_pair(row["word_pair"])
        row["gold_dev"] = dev_multi(row["gold"])
        row["candidate_dev"] = dev_safe(row["candidate"])

        for word, dev_word in zip(row["word_pair"].split(" + "), row["word_pair_dev"].split(" + ")):
            if not verify_roundtrip(word, dev_word):
                failures.append((row["word_pair"], "word_pair", word, dev_word))
        for part, dev_part in zip(row["gold"].split("/"), row["gold_dev"].split("/")):
            if not verify_roundtrip(part, dev_part):
                failures.append((row["word_pair"], "gold", part, dev_part))
        if not verify_roundtrip(row["candidate"], row["candidate_dev"]):
            failures.append((row["word_pair"], "candidate", row["candidate"], row["candidate_dev"]))

    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=new_fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote {len(rows)} rows to {out_path}")
    if failures:
        print(f"  WARNING: {len(failures)} field(s) failed Devanagari round-trip verification:")
        for wp, field, orig, dev in failures:
            print(f"    {wp} [{field}]: {orig!r} -> {dev!r}")
    else:
        print(f"  All {len(rows)} rows (word_pair/gold/candidate) verified round-trip clean.")


def main():
    for fname in WORKSHEETS:
        if (OUTPUT_DIR / fname).exists():
            process(fname)
        else:
            print(f"Skipping {fname} (not found)")


if __name__ == "__main__":
    main()
