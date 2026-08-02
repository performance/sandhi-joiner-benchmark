"""
Rewrites the `notes` column of all three adjudication worksheets in place,
converting embedded IAST (the scholarly-diacritic transliteration the
worksheets' free-text grammatical justifications were originally written in,
e.g. 'iko yaṇaci', 'mo'nusvāraḥ') to SLP1, so the whole file uses one
consistent Sanskrit encoding (SLP1 in the base columns, matching
word_pair/gold/candidate; Devanagari in the companion *_dev columns produced
by build_devanagari_worksheets.py) rather than mixing IAST and SLP1 within
the same note.

Approach: tokenize each note into maximal runs of Sanskrit-letter characters
(treating an apostrophe as part of a token only when it is flanked by
letters on both sides -- avagraha, e.g. "mo'nusvāraḥ" -- not when it is a
quote-delimiter, e.g. 'iko yaṇaci'). Any token containing at least one
IAST-specific diacritic is transliterated IAST->SLP1 via the same
`sandhi_joiner.transliterate` API build_devanagari_worksheets.py uses;
tokens with no diacritic are left untouched (this covers English words,
already-SLP1 codes like 'Y'/'z' quoted inline, and the many short Sanskrit
words that are spelled identically in IAST and SLP1, e.g. "iko", "ca", "by").

Two hand-verified special cases outside this general rule (both found by
scanning for leftover non-ASCII characters after the automated pass, see
`main()`'s verification step):
  - 'ō' (bhōs): not a standard IAST vowel (Sanskrit e/o are always long,
    so IAST does not distinguish short/long here) and not recognized by
    the transliteration API's IAST scheme; normalized to plain 'o' before
    conversion.
  - 'ṃ̐' (kāṃ̐skān, a rare anusvara+candrabindu notation the note's own
    text glosses as marking optional/weak nasalization, i.e. anunāsika):
    mapped directly to '~', the SLP1 convention this project's own data
    already uses for optional nasalization elsewhere (e.g. "tA~statra",
    "bAlA~Sca").

Only the `notes` column is touched. `attested` verdicts, `engines`, and
every other column -- and therefore every precision number this paper
reports -- are completely unaffected; this is a documentation-quality fix,
not a data change. Run build_devanagari_worksheets.py again afterward to
regenerate the *_devanagari.csv companion files from the now-standardized
notes.
"""
import csv
import re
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

IAST_LETTERS = "āīūṛṝḷḹṃḥṅñṭḍṇśṣĀĪŪṚṜḶḸṂḤṄÑṬḌṆŚṢ"
IAST_CHARS = set(IAST_LETTERS)
TOKEN_RE = re.compile(
    rf"[A-Za-z{IAST_LETTERS}]+(?:'[A-Za-z{IAST_LETTERS}]+)*"
)

# Hand-verified special cases not covered by the general IAST->SLP1 path --
# see module docstring. Applied as a literal pre-pass before tokenizing.
MANUAL_FIXES = {
    "kāṃ̐skān": "kA~skAn",
}


def convert_note(text: str) -> str:
    for iast, slp1 in MANUAL_FIXES.items():
        text = text.replace(iast, slp1)
    text = text.replace("ō", "o").replace("Ō", "O").replace("ē", "e").replace("Ē", "E")

    def repl(m: re.Match) -> str:
        tok = m.group(0)
        if any(c in IAST_CHARS for c in tok):
            return transliterate(tok, Script.IAST, Script.SLP1)
        return tok

    return TOKEN_RE.sub(repl, text)


def process(fname: str):
    path = OUTPUT_DIR / fname
    with open(path, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        rows = list(reader)

    changed = 0
    for row in rows:
        new_notes = convert_note(row["notes"])
        if new_notes != row["notes"]:
            changed += 1
        row["notes"] = new_notes

    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    # Verification: no IAST-only diacritics or other unexpected non-ASCII
    # characters should remain. '≍'/'⟨'/'⟩' are pre-existing decorative
    # bracket notation in some notes, unrelated to the IAST/SLP1 question,
    # and are the only accepted survivors.
    ACCEPTED_SURVIVORS = set("≍⟨⟩")
    leftover = set()
    for row in rows:
        for c in row["notes"]:
            if ord(c) > 127 and c not in ACCEPTED_SURVIVORS:
                leftover.add(c)

    print(f"{fname}: {changed}/{len(rows)} notes rewritten.")
    if leftover:
        print(f"  WARNING: unexpected non-ASCII characters remain: {sorted(leftover)!r}")
    else:
        print("  Verified: no stray IAST/non-ASCII characters remain in notes.")


def main():
    for fname in WORKSHEETS:
        if (OUTPUT_DIR / fname).exists():
            process(fname)
        else:
            print(f"Skipping {fname} (not found)")


if __name__ == "__main__":
    main()
