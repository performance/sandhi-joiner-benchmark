import os
import re
import sys
import json
from pathlib import Path
import itertools
from sandhi_joiner.joiner import join_sentence
from sandhi_joiner.transliterate import transliterate, Script

_TEXT_RE = re.compile(r"^# text\s*=\s*(.+)$")
_MISC_KV = re.compile(r"([A-Za-z][A-Za-z0-9_]*)=([^|]+)")

def _parse_misc(misc: str) -> dict[str, str]:
    if not misc or misc == "_":
        return {}
    return {m.group(1): m.group(2) for m in _MISC_KV.finditer(misc)}

def parse_conllu_file(path: Path):
    surface = None
    tokens = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line:
                if surface is not None and tokens:
                    yield surface, tokens
                surface, tokens = None, []
                continue
            if line.startswith("#"):
                m = _TEXT_RE.match(line)
                if m:
                    surface = m.group(1).strip()
                    tokens = []
                continue
            cols = line.split("\t")
            if len(cols) < 10:
                continue
            if "-" in cols[0]:
                continue
            misc = _parse_misc(cols[9])
            tokens.append({
                "form": cols[1],
                "lemma": cols[2],
                "unsandhied": misc.get("Unsandhied", ""),
                "annotator": misc.get("Annotator", ""),
                "unsandhied_reconstructed": misc.get("UnsandhiedReconstructed", ""),
            })
    if surface is not None and tokens:
        yield surface, tokens

def cycle_match(words: list[str], surface_no_ws: str):
    for wa, pv, yv, pg in itertools.product([True, False], repeat=4):
        j = join_sentence(
            words,
            preserve_visarga_before_sibilant=pv,
            write_avagraha=wa,
            apply_yv_lopa=yv,
            apply_pragrhya=pg,
        ).replace(" ", "")
        if j == surface_no_ws:
            return j, (wa, pv, yv, pg)
    return None, None

def main():
    base_dir = Path(os.environ.get(
        "DCS_CONLLU_DIR",
        "/Users/awesome/projects/sanskrit/vidyut/data/raw/dcs/conllu/files",
    ))
    corpora = [
        "Aitareyabrāhmaṇa",
        "Hitopadeśa",
        "Carakasaṃhitā",
        "Bhāgavatapurāṇa"
    ]

    out_file = Path(__file__).parent / "raw_cycle_mismatches.json"
    mismatches = []

    print("Stage 1: Bulk Mismatch Collection started...", file=sys.stderr)

    for corpus in corpora:
        corpus_dir = base_dir / corpus
        if not corpus_dir.exists():
            print(f"Warning: Corpus directory not found: {corpus_dir}", file=sys.stderr)
            continue

        print(f"Scanning {corpus}...", file=sys.stderr)
        files = sorted(corpus_dir.glob("*.conllu"))
        
        corpus_mismatches = 0
        corpus_total = 0

        for f in files:
            for surface_iast, tokens in parse_conllu_file(f):
                is_reconstructed = any(t["unsandhied_reconstructed"] == "True" for t in tokens)

                unsandhied_iast = [t["unsandhied"] for t in tokens if t["unsandhied"]]
                if len(unsandhied_iast) != len(tokens):
                    continue

                try:
                    gold_words = [transliterate(w, Script.IAST, Script.SLP1) for w in unsandhied_iast]
                    surface_slp1 = transliterate(surface_iast, Script.IAST, Script.SLP1)
                except Exception:
                    continue

                corpus_total += 1
                surface_no_ws = surface_slp1.replace(" ", "")
                
                joined, variant = cycle_match(gold_words, surface_no_ws)
                if joined is None:
                    corpus_mismatches += 1
                    default_join = join_sentence(gold_words).replace(" ", "")
                    mismatches.append({
                        "corpus": corpus,
                        "file": f.name,
                        "is_reconstructed": is_reconstructed,
                        "surface_iast": surface_iast,
                        "surface_slp1": surface_slp1,
                        "surface_dev": transliterate(surface_slp1, Script.SLP1, Script.DEVANAGARI),
                        "gold_words_slp1": gold_words,
                        "gold_words_dev": [transliterate(w, Script.SLP1, Script.DEVANAGARI) for w in gold_words],
                        "default_join_slp1": default_join,
                        "default_join_dev": transliterate(default_join, Script.SLP1, Script.DEVANAGARI),
                    })

        print(f"  {corpus}: total human sentences checked = {corpus_total}, failed cycle = {corpus_mismatches}", file=sys.stderr)

    print(f"Writing {len(mismatches)} mismatches to {out_file.name}...", file=sys.stderr)
    with open(out_file, "w", encoding="utf-8") as out_f:
        json.dump(mismatches, out_f, ensure_ascii=False, indent=2)
    print("Stage 1 complete.", file=sys.stderr)

if __name__ == "__main__":
    main()
