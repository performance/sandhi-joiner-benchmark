"""
Generates release/output/ashtadhyayi_precision_worksheet.csv: every candidate
any of the four tested engines returned on the 282-entry Aṣṭādhyāyī Sandhi
Corpus that does not match the entry's gold -- the Aṣṭādhyāyī counterpart to
build_precision_worksheet.py's LSK worksheet, same methodology (manuscript
§2.2's attestation standard). Panini Engine is excluded (not evaluated on
this corpus at all, same "n/a" gap as Table 2).

Reads benchmark/ashtadhyayi_precision_raw.json (produced by
benchmark/dump_ashtadhyayi_candidates.py, which must be re-run first if the
underlying engines/corpus change -- this script does not call any engine
itself).

`auto_classification` flags literal, untransformed concatenations of the two
input words ("no_sandhi_applied") as a hint, but does NOT pre-fill
`attested` -- on the LSK worksheet, roughly 1-in-7 of these auto-flagged
rows turned out to be attested on manual review (e.g. "no visible change"
being itself the correct optional-rule output), so every row here is left
blank for full manual adjudication rather than trusting the heuristic.
"""
import csv
import json
from pathlib import Path

BENCHMARK_DIR = Path(__file__).resolve().parents[2] / "benchmark"
RAW_PATH = BENCHMARK_DIR / "ashtadhyayi_precision_raw.json"
OUT_PATH = Path(__file__).resolve().parents[1] / "output" / "ashtadhyayi_precision_worksheet.csv"


def norm(s: str) -> str:
    return s.replace(" ", "").replace("'", "").strip()


def is_literal_no_sandhi(pair, candidate):
    return norm(candidate) == "".join(pair)


def main():
    data = json.loads(RAW_PATH.read_text(encoding="utf-8"))

    gold_by_pair: dict[tuple, str] = {}
    category_by_pair: dict[tuple, str] = {}
    recs: dict[tuple[tuple, str], set[str]] = {}
    for item in data:
        pair = tuple(item["pair"])
        gold_by_pair[pair] = item["gold"]
        category_by_pair[pair] = item["category"]
        allowed = norm(item["gold"])
        for engine, cands in item["candidates"].items():
            for cand in cands:
                if not cand or norm(cand) == allowed:
                    continue
                recs.setdefault((pair, cand), set()).add(engine)

    rows = []
    for (pair, candidate), engines in sorted(recs.items()):
        mechanical = is_literal_no_sandhi(pair, candidate)
        rows.append({
            "word_pair": " + ".join(pair),
            "category": category_by_pair[pair],
            "gold": gold_by_pair[pair],
            "candidate": candidate,
            "engines": ", ".join(sorted(engines)),
            "auto_classification": "no_sandhi_applied" if mechanical else "needs_review",
            "attested": "",
            "notes": "",
        })

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "word_pair", "category", "gold", "candidate", "engines",
            "auto_classification", "attested", "notes",
        ])
        writer.writeheader()
        writer.writerows(rows)

    n_flagged = sum(1 for r in rows if r["auto_classification"] == "no_sandhi_applied")
    print(f"Wrote {len(rows)} rows to {OUT_PATH}")
    print(f"  {n_flagged} flagged no_sandhi_applied (hint only, not pre-filled)")
    print(f"  {len(rows) - n_flagged} flagged needs_review")
    print("  All rows require manual 'attested' adjudication -- none pre-filled.")


if __name__ == "__main__":
    main()
