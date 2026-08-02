"""
Computes per-engine Precision on the LSK battery: of every candidate an engine
returned across all 80 items, what fraction are grammatically attested forms
(manuscript Section 2.2's definition -- not the same question as Recall, which
asks whether gold appears somewhere in the set).

A candidate counts as attested if it matches its item's gold (or the paired
alternate gold for LSK022/074 and LSK048/049), OR if it's marked Y / Y -
orthographic in release/output/lsk_precision_adjudication.csv, the manually
adjudicated worksheet (see build_precision_worksheet.py for how that file's
candidate list was generated; every non-gold candidate any engine returned is
covered by exactly one row there, keyed on (word_pair, candidate) -- the
judgment is per candidate string, not per engine, since the same wrong/right
output can come from more than one engine).

"Y - orthographic" (spacing/segmentation variants of an otherwise correct
output, e.g. "BorAjan" vs "Bo rAjan") counts as attested for the headline
number, since the grammar is correct and only rendering differs -- but is
tracked separately so the paper can disclose how much of each engine's
precision rests on orthographic leniency rather than substantive correctness.
"""
import csv
import json
from pathlib import Path

BENCHMARK_DIR = Path(__file__).resolve().parents[2] / "benchmark"
WORKSHEET_PATH = Path(__file__).resolve().parents[1] / "output" / "lsk_precision_adjudication.csv"
OUT_PATH = Path(__file__).resolve().parents[1] / "output" / "lsk_precision_summary.md"

ENGINES = {
    "Samsaadhanii": ("samsaadhanii_lsk_results.json", "samsaadhanii_result", True),
    "sanskrit_parser": ("sanskrit_parser_lsk_results.json", "sanskrit_parser_result", True),
    "Sanskrit Heritage": ("heritage_lsk_results.json", "heritage_result", False),
    "LUT-based": ("vidyut_lsk_results.json", "vidyut_result", False),
    "Panini Engine": ("panini_engine_lsk_results.json", "panini_engine_result", False),
}

ATTESTED_VALUES = {"Y", "Y - orthographic"}
ORTHOGRAPHIC_VALUES = {"Y - orthographic"}


def load_gold_by_pair():
    gold_by_pair = {}
    with open(BENCHMARK_DIR / "lsk_gold_battery.jsonl", encoding="utf-8") as f:
        for line in f:
            item = json.loads(line)
            pair = tuple(item["pre_sandhi"])
            gold_by_pair.setdefault(pair, set()).add(item["post_sandhi"])
    return gold_by_pair


def load_worksheet():
    """Returns {(pair, candidate): attested_value}."""
    out = {}
    with open(WORKSHEET_PATH, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            pair = tuple(row["word_pair"].split(" + "))
            out[(pair, row["candidate"])] = row["attested"]
    return out


def collect():
    """Returns {engine_name: {"precision", "attested", "total",
    "orthographic_only"}} -- shared by this script's markdown renderer and
    build_lsk_precision_summary_tex.py's LaTeX renderer."""
    gold_by_pair = load_gold_by_pair()
    worksheet = load_worksheet()

    results = {}
    for engine_name, (fname, key, is_multi) in ENGINES.items():
        path = BENCHMARK_DIR / fname
        with open(path, encoding="utf-8") as f:
            data = json.load(f)

        total = 0
        attested = 0
        orthographic_only = 0
        for row in data:
            pair = tuple(row["pre_sandhi"])
            allowed = gold_by_pair.get(pair, {row["gold"]})
            result = row[key]
            cands = result if is_multi else ([result] if result else [])
            for cand in [c for c in cands if c]:
                total += 1
                if cand in allowed:
                    attested += 1
                    continue
                verdict = worksheet.get((pair, cand))
                if verdict is None:
                    raise KeyError(
                        f"{engine_name}: ({pair}, {cand!r}) not found in "
                        f"{WORKSHEET_PATH.name} -- worksheet is stale, "
                        f"re-run build_precision_worksheet.py"
                    )
                if verdict in ATTESTED_VALUES:
                    attested += 1
                    if verdict in ORTHOGRAPHIC_VALUES:
                        orthographic_only += 1

        precision = attested / total * 100 if total else 0.0
        results[engine_name] = {
            "precision": precision, "attested": attested,
            "total": total, "orthographic_only": orthographic_only,
        }
    return results


def main():
    results = collect()

    lines = [
        "| Engine | Precision | Attested | Total candidates | Of which orthographic-only |",
        "| :--- | :---: | :---: | :---: | :---: |",
    ]
    for engine_name, r in results.items():
        lines.append(
            f"| {engine_name} | {r['precision']:.1f}% | {r['attested']}/{r['total']} | "
            f"{r['total']} | {r['orthographic_only']} |"
        )

    report = "\n".join(lines)
    print(report)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(report + "\n", encoding="utf-8")
    print(f"\nSaved to {OUT_PATH}")

    return results


if __name__ == "__main__":
    main()
