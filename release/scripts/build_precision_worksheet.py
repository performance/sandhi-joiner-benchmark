"""
Generates release/output/precision_adjudication_worksheet.csv: every candidate
any of the five LSK-battery engines produced that does not match its item's
gold form (or, for LSK022/074 and LSK048/049, either of the two designated
gold targets for that word pair).

Precision (recall's counterpart, see manuscript Section 2.2) asks whether
*every* candidate an engine returns is a grammatically attested form -- not
just whether the specific gold target was matched. A candidate that misses
gold isn't automatically wrong; it could be a genuine attested alternative
the battery didn't happen to test as a separate row. Deciding that requires
actual Paninian-grammar judgment, which this script does not attempt.

What this script DOES decide automatically: candidates that are the literal,
untransformed concatenation of the two input words (no sandhi rule applied
at all) are pre-marked non-attested ("no_sandhi_applied") -- sanskrit_parser
in particular routinely emits this as a fallback candidate. Everything else
is left blank in the `attested` column for manual adjudication (Y/N, plus
optional notes/sutra reference).

Run build_precision_summary.py after filling in the `attested` column (and
saving the completed worksheet as release/output/lsk_precision_adjudication.csv,
the canonical filename that script reads) to get final per-engine precision
numbers.
"""
import csv
import json
from pathlib import Path

BENCHMARK_DIR = Path(__file__).resolve().parents[2] / "benchmark"
OUT_PATH = Path(__file__).resolve().parents[1] / "output" / "precision_adjudication_worksheet.csv"

ENGINES = {
    "Samsaadhanii": ("samsaadhanii_lsk_results.json", "samsaadhanii_result", True),
    "sanskrit_parser": ("sanskrit_parser_lsk_results.json", "sanskrit_parser_result", True),
    "Sanskrit Heritage": ("heritage_lsk_results.json", "heritage_result", False),
    "LUT-based": ("vidyut_lsk_results.json", "vidyut_result", False),
    "Panini Engine": ("panini_engine_lsk_results.json", "panini_engine_result", False),
}


def load_gold_by_pair():
    gold_by_pair = {}
    with open(BENCHMARK_DIR / "lsk_gold_battery.jsonl", encoding="utf-8") as f:
        for line in f:
            item = json.loads(line)
            pair = tuple(item["pre_sandhi"])
            gold_by_pair.setdefault(pair, set()).add(item["post_sandhi"])
    return gold_by_pair


def collect_non_gold_candidates(gold_by_pair):
    """Returns {(pair, candidate): set(engine_names)} for every returned
    candidate that matches neither gold for its word pair."""
    recs: dict[tuple[tuple[str, ...], str], set[str]] = {}
    for engine_name, (fname, key, is_multi) in ENGINES.items():
        path = BENCHMARK_DIR / fname
        if not path.exists():
            continue
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        for row in data:
            pair = tuple(row["pre_sandhi"])
            allowed = gold_by_pair.get(pair, {row["gold"]})
            result = row[key]
            cands = result if is_multi else ([result] if result else [])
            for cand in [c for c in cands if c]:
                if cand not in allowed:
                    recs.setdefault((pair, cand), set()).add(engine_name)
    return recs


def is_literal_no_sandhi(pair, candidate):
    return candidate.replace(" ", "") == "".join(pair).replace(" ", "")


def main():
    gold_by_pair = load_gold_by_pair()
    recs = collect_non_gold_candidates(gold_by_pair)

    rows = []
    for (pair, candidate), engines in sorted(recs.items()):
        mechanical = is_literal_no_sandhi(pair, candidate)
        rows.append({
            "word_pair": " + ".join(pair),
            "gold": "/".join(sorted(gold_by_pair[pair])),
            "candidate": candidate,
            "engines": ", ".join(sorted(engines)),
            "auto_classification": "no_sandhi_applied" if mechanical else "needs_review",
            "attested": "N" if mechanical else "",
            "notes": "auto: literal concatenation, no sandhi rule applied" if mechanical else "",
        })

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "word_pair", "gold", "candidate", "engines",
            "auto_classification", "attested", "notes",
        ])
        writer.writeheader()
        writer.writerows(rows)

    n_review = sum(1 for r in rows if r["auto_classification"] == "needs_review")
    n_mechanical = len(rows) - n_review
    print(f"Wrote {len(rows)} rows to {OUT_PATH}")
    print(f"  {n_mechanical} auto-classified non_attested (no sandhi applied)")
    print(f"  {n_review} need manual review -- fill in the 'attested' column (Y/N) and 'notes'")


if __name__ == "__main__":
    main()
