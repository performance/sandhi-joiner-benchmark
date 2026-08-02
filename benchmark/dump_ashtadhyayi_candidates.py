"""
Dumps full per-item candidates (not just match booleans) for the 282-entry
Aṣṭādhyāyī Sandhi Corpus, for the four engines evaluate_ashtadhyayi_corpus.py
tests (Panini Engine is not evaluated on this corpus at all, same "n/a" gap
as Table 2) -- that script computes this live every run but never persists
anything beyond an aggregate ok/total count.

Reuses evaluate_ashtadhyayi_corpus.py's join functions and engine
initialization directly (imported as a module), so this produces exactly
the same candidates that script's aggregate numbers are already built from
-- a read-only extension, not a reimplementation, and does not change that
script's own output.

Output: benchmark/ashtadhyayi_precision_raw.json, a list of
{pair, category, gold, candidates: {engine_name: [...]}}, one entry per
of the 282 corpus entries. Feeds
release/scripts/build_precision_worksheet_ashtadhyayi.py.
"""
import json
from pathlib import Path

import evaluate_ashtadhyayi_corpus as eac

BENCHMARK_DIR = Path(__file__).resolve().parent
OUT_PATH = BENCHMARK_DIR / "ashtadhyayi_precision_raw.json"


def main():
    corpus_path = BENCHMARK_DIR / "datasets" / "ashtadhyayi_sandhi_corpus.jsonl"

    out = []
    with open(corpus_path, encoding="utf-8") as f:
        entries = [json.loads(line) for line in f if line.strip()]

    for i, entry in enumerate(entries):
        words = entry["pre_sandhi"]
        gold = entry["post_sandhi"]
        category = entry["type"]

        sam_vars = eac.samsaadhanii_join(words)
        sp_vars = eac.sp_join(words)
        her_res = eac.heritage_join(words)
        vid_res = eac.vidyut_join(words)

        out.append({
            "pair": words,
            "category": category,
            "gold": gold,
            "candidates": {
                "Samsaadhanii": sorted(sam_vars),
                "sanskrit_parser": sorted(sp_vars),
                "Sanskrit Heritage": [her_res],
                "LUT-based": [vid_res],
            },
        })
        if (i + 1) % 40 == 0:
            print(f"  {i + 1}/{len(entries)} entries processed...")

    OUT_PATH.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Wrote {len(out)} entries to {OUT_PATH}")


if __name__ == "__main__":
    main()
