"""
Computes per-engine Precision on the 282-entry Aṣṭādhyāyī Sandhi Corpus
(External/Internal/Overall, matching Table 2's row breakdown), the
Aṣṭādhyāyī counterpart to build_precision_summary.py's LSK computation --
same attestation standard (manuscript Section 2.2), same mechanics: a
candidate counts as attested if it matches the entry's gold, or is marked
Y / Y - orthographic in
release/output/ashtadhyayi_precision_adjudication.csv (the manually
adjudicated worksheet; see build_precision_worksheet_ashtadhyayi.py for how
its candidate list was generated). Panini Engine is excluded -- not
evaluated on this corpus at all, same "n/a" gap as Table 2.

Reads benchmark/ashtadhyayi_precision_raw.json (produced by
benchmark/dump_ashtadhyayi_candidates.py) rather than re-querying any
engine.
"""
import csv
import json
from pathlib import Path

BENCHMARK_DIR = Path(__file__).resolve().parents[2] / "benchmark"
RAW_PATH = BENCHMARK_DIR / "ashtadhyayi_precision_raw.json"
WORKSHEET_PATH = Path(__file__).resolve().parents[1] / "output" / "ashtadhyayi_precision_adjudication.csv"
OUT_PATH = Path(__file__).resolve().parents[1] / "output" / "ashtadhyayi_precision_summary.md"

ENGINES = ["Samsaadhanii", "sanskrit_parser", "Sanskrit Heritage", "LUT-based"]
CATEGORIES = ["rule_based_external", "rule_based_internal"]
ATTESTED_VALUES = {"Y", "Y - orthographic"}
ORTHOGRAPHIC_VALUES = {"Y - orthographic"}


def norm(s: str) -> str:
    return s.replace(" ", "").replace("'", "").strip()


def load_worksheet():
    out = {}
    with open(WORKSHEET_PATH, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            pair = tuple(row["word_pair"].split(" + "))
            out[(pair, row["candidate"])] = row["attested"]
    return out


def _tally(items, engine, worksheet):
    total = attested = orthographic_only = 0
    for item in items:
        pair = tuple(item["pair"])
        gold = norm(item["gold"])
        for cand in item["candidates"][engine]:
            if not cand:
                continue
            total += 1
            if norm(cand) == gold:
                attested += 1
                continue
            verdict = worksheet.get((pair, cand))
            if verdict is None:
                raise KeyError(
                    f"{engine}: ({pair}, {cand!r}) not found in "
                    f"{WORKSHEET_PATH.name} -- worksheet is stale, "
                    f"re-run build_precision_worksheet_ashtadhyayi.py"
                )
            if verdict in ATTESTED_VALUES:
                attested += 1
                if verdict in ORTHOGRAPHIC_VALUES:
                    orthographic_only += 1
    return total, attested, orthographic_only


def collect():
    data = json.loads(RAW_PATH.read_text(encoding="utf-8"))
    worksheet = load_worksheet()

    by_cat = {cat: [i for i in data if i["category"] == cat] for cat in CATEGORIES}

    results = {}
    for engine in ENGINES:
        ext_t, ext_a, ext_o = _tally(by_cat["rule_based_external"], engine, worksheet)
        int_t, int_a, int_o = _tally(by_cat["rule_based_internal"], engine, worksheet)
        total, attested, orthographic_only = ext_t + int_t, ext_a + int_a, ext_o + int_o
        precision = attested / total * 100 if total else 0.0
        results[engine] = {
            "precision": precision, "attested": attested,
            "total": total, "orthographic_only": orthographic_only,
            "external": (ext_a, ext_t), "internal": (int_a, int_t),
        }
    return results


def main():
    results = collect()
    lines = [
        "| Engine | Precision (Overall) | Attested | Total candidates | Of which orthographic-only | External | Internal |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for engine, r in results.items():
        ea, et = r["external"]
        ia, it = r["internal"]
        lines.append(
            f"| {engine} | {r['precision']:.1f}% | {r['attested']}/{r['total']} | "
            f"{r['total']} | {r['orthographic_only']} | {ea}/{et} | {ia}/{it} |"
        )
    report = "\n".join(lines)
    print(report)
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(report + "\n", encoding="utf-8")
    print(f"\nSaved to {OUT_PATH}")
    return results


if __name__ == "__main__":
    main()
