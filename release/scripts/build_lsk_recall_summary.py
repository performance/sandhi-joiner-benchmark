"""
Renders the Table 1 "Recall summary" mini-table in manuscript_v15.md Section 5.1
from the per-engine cached results in benchmark/*_lsk_results.json (produced by
benchmark/run_and_save_lsk_json.py for four engines, benchmark/panini_engine_join.py
for Panini Engine).

The metric here is Recall per manuscript Section 2.2 (does gold appear anywhere in
the candidate set); the manuscript called this "Coverage" through v12 and was
renamed to "Recall" in v13 for consistency with its own definition. This
script and its output were renamed from build_lsk_coverage_summary.py /
table1_coverage_summary.md to match -- see build_lsk_precision_summary.py for
the companion Precision metric, which is a genuinely different quantity, not
a renaming of this one.

Panini Engine's cache was regenerated 2026-07-11 with a live, verified run after
finding and fixing a real bug in panini_engine_join.py: it round-tripped every word
through IAST before querying the API, and the API's IAST parser mis-splits aspirate
digraphs ("dh"/"ch"/"bh"/etc.) into two separate consonants, corrupting any result
containing one. Sending SLP1 directly (confirmed accepted natively, and this
project's own canonical encoding anyway) avoids the round-trip and the corruption
entirely. Re-verified: 66/80 (82.5%), an exact match to the previously-published
figure -- so that number was correct all along, just previously unverifiable from
any cache in this repo. See release/REPRODUCE.md's changelog for detail.

Also note: Table 1's "coverage summary" numbers do not necessarily equal the
equivalent LSK column in Table 2 for every engine (e.g. Samsaadhanii: 92.5%/74 in
Table 1 vs 90.0%/72 in Table 2) -- this is a pre-existing discrepancy in the
manuscript, not a bug in this script; see REPRODUCE.md.
"""
import json
from pathlib import Path

BENCHMARK_DIR = Path(__file__).resolve().parents[2] / "benchmark"

FILES = {
    "Samsaadhanii": (BENCHMARK_DIR / "samsaadhanii_lsk_results.json", "match"),
    "sanskrit_parser": (BENCHMARK_DIR / "sanskrit_parser_lsk_results.json", "match"),
    "Sanskrit Heritage": (BENCHMARK_DIR / "heritage_lsk_results.json", "match"),
    "LUT-based": (BENCHMARK_DIR / "vidyut_lsk_results.json", "match"),
    "Panini Engine": (BENCHMARK_DIR / "panini_engine_lsk_results.json", "match"),
}


def collect():
    """Returns {engine_name: (ok, total) or None if the cache is missing} --
    shared by this script's markdown renderer and
    build_lsk_recall_summary_tex.py's LaTeX renderer."""
    out = {}
    for name, (path, key) in FILES.items():
        if not path.exists():
            out[name] = None
            continue
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        ok = sum(1 for r in data if r[key])
        out[name] = (ok, len(data))
    return out


def main():
    coverage = collect()
    lines = ["| Engine | Recall |", "| :--- | :---: |"]
    for name, (path, key) in FILES.items():
        result = coverage[name]
        if result is None:
            lines.append(f"| {name} | MISSING ({path.name} not found) |")
            continue
        ok, total = result
        lines.append(f"| {name} | {ok/total*100:.1f}% ({ok}/{total}) |")

    report = "\n".join(lines)
    print(report)

    out_path = Path(__file__).resolve().parents[1] / "output" / "lsk_recall_summary.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(report + "\n", encoding="utf-8")
    print(f"\nSaved to {out_path}")


if __name__ == "__main__":
    main()
