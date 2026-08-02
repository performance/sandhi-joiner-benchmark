"""
Renders the Section 5.2.2 "Full Mismatch Triage" category/count/% table in
manuscript_v7.md from benchmark/dcs_catch_all_triage_full.csv (produced by
benchmark/triage_all_mismatches_v2.py).

This is a pure aggregation step (csv column -> value_counts) -- it does not
require DCS access itself, only the already-materialized CSV. Regenerating that
CSV from scratch requires the raw DCS CoNLL-U corpus (see REPRODUCE.md).
"""
import csv
from collections import Counter
from pathlib import Path

BENCHMARK_DIR = Path(__file__).resolve().parents[2] / "benchmark"
CSV_PATH = BENCHMARK_DIR / "dcs_catch_all_triage_full.csv"


def collect():
    """Returns (Counter of category->count, total) or (None, None) if the
    source CSV is missing -- shared by this script's markdown renderer and
    build_dcs_triage_table_tex.py's LaTeX renderer."""
    if not CSV_PATH.exists():
        return None, None
    counts = Counter()
    with open(CSV_PATH, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            counts[row["category"]] += 1
    return counts, sum(counts.values())


def main():
    counts, total = collect()
    if counts is None:
        print(f"Missing {CSV_PATH} -- run triage_all_mismatches_v2.py first (needs DCS corpus access).")
        return

    lines = ["| Category | Count | % |", "| :--- | ---: | ---: |"]
    for cat, n in counts.most_common():
        lines.append(f"| `{cat}` | {n} | {n/total*100:.2f}% |")
    lines.append(f"| **Total** | **{total}** | **100.00%** |")

    report = "\n".join(lines)
    print(report)

    out_path = Path(__file__).resolve().parents[1] / "output" / "dcs_triage_table.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(report + "\n", encoding="utf-8")
    print(f"\nSaved to {out_path}")


if __name__ == "__main__":
    main()
