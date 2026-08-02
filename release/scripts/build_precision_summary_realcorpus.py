"""
Computes per-engine Precision on the 239-pair deduplicated Real-Corpus
battery, the Real-Corpus counterpart to build_precision_summary.py's LSK
computation -- same attestation standard (manuscript Section 2.2), same
mechanics: a candidate counts as attested if it matches one of its pair's
attested gold targets, or is marked Y / Y - orthographic in
release/output/real_corpus_precision_adjudication.csv (the manually
adjudicated worksheet; see build_precision_worksheet_realcorpus.py for how
its candidate list was generated).

Reads benchmark/real_corpus_precision_raw.json (produced by
benchmark/dump_real_corpus_candidates.py) rather than re-querying any
engine.
"""
import csv
import json
from pathlib import Path

BENCHMARK_DIR = Path(__file__).resolve().parents[2] / "benchmark"
RAW_PATH = BENCHMARK_DIR / "real_corpus_precision_raw.json"
WORKSHEET_PATH = Path(__file__).resolve().parents[1] / "output" / "real_corpus_precision_adjudication.csv"
OUT_PATH = Path(__file__).resolve().parents[1] / "output" / "real_corpus_precision_summary.md"

ENGINES = ["Samsaadhanii", "sanskrit_parser", "Sanskrit Heritage", "LUT-based", "Panini Engine"]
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


def collect():
    data = json.loads(RAW_PATH.read_text(encoding="utf-8"))
    worksheet = load_worksheet()

    results = {}
    for engine in ENGINES:
        total = attested = orthographic_only = 0
        for item in data:
            pair = tuple(item["pair"])
            allowed = {norm(g) for g in item["golds"]}
            for cand in item["candidates"][engine]:
                if not cand:
                    continue
                total += 1
                if norm(cand) in allowed:
                    attested += 1
                    continue
                verdict = worksheet.get((pair, cand))
                if verdict is None:
                    raise KeyError(
                        f"{engine}: ({pair}, {cand!r}) not found in "
                        f"{WORKSHEET_PATH.name} -- worksheet is stale, "
                        f"re-run build_precision_worksheet_realcorpus.py"
                    )
                if verdict in ATTESTED_VALUES:
                    attested += 1
                    if verdict in ORTHOGRAPHIC_VALUES:
                        orthographic_only += 1
        precision = attested / total * 100 if total else 0.0
        results[engine] = {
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
    for engine, r in results.items():
        lines.append(
            f"| {engine} | {r['precision']:.1f}% | {r['attested']}/{r['total']} | "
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
