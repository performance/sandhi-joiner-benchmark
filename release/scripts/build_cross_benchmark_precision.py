"""
Assembles the "Cross-Benchmark Precision Comparison" table -- the Precision
counterpart to Table 2 ("Cross-Benchmark Recall Comparison"), same benchmark
rows (LSK Battery, Real-Corpus, Aṣṭādhyāyī External/Internal/Overall), same
engine columns and order.

Combines three independently-computed, independently-adjudicated Precision
sources:
  - build_lsk_precision_summary.py        (LSK Battery, n=80)
  - build_precision_summary_realcorpus.py (Real-Corpus, n=239)
  - build_precision_summary_ashtadhyayi.py (Aṣṭādhyāyī External/Internal/Overall, n=282)

Each of those reads its own manually-adjudicated worksheet
(release/output/{lsk,real_corpus,ashtadhyayi}_precision_adjudication.csv) --
see those scripts' docstrings for the attestation methodology (manuscript
Section 2.2). Panini Engine has no Aṣṭādhyāyī cell, same "n/a" gap as
Table 2 (not evaluated on that corpus at all).
"""
from pathlib import Path

import build_lsk_precision_summary as lsk_prec
import build_precision_summary_realcorpus as rc_prec
import build_precision_summary_ashtadhyayi as asht_prec

RELEASE_DIR = Path(__file__).resolve().parents[1]

ENGINE_ORDER = ["Samsaadhanii", "sanskrit_parser", "Sanskrit Heritage", "LUT-based", "Panini Engine"]
DISPLAY_NAME = {"sanskrit_parser": "`sanskrit_parser`"}

COL_LSK = "LSK Battery (n=80)"
COL_REAL_CORPUS = "Real-Corpus (n=239)"
COL_ASHT_EXT = "Aṣṭādhyāyī External (n=132)"
COL_ASHT_INT = "Aṣṭādhyāyī Internal (n=150)"
COL_ASHT_OVERALL = "Aṣṭādhyāyī Overall (n=282)"
ROW_LABELS = [COL_LSK, COL_REAL_CORPUS, COL_ASHT_EXT, COL_ASHT_INT, COL_ASHT_OVERALL]


def display(name: str) -> str:
    return DISPLAY_NAME.get(name, name)


def pct(attested, total):
    return f"{attested / total * 100:.1f}% ({attested}/{total})" if total else "n/a"


def collect():
    lsk = lsk_prec.collect()
    rc = rc_prec.collect()
    asht = asht_prec.collect()

    per_engine = {}
    for engine in ENGINE_ORDER:
        row = {COL_LSK: pct(lsk[engine]["attested"], lsk[engine]["total"])}
        row[COL_REAL_CORPUS] = pct(rc[engine]["attested"], rc[engine]["total"])
        if engine in asht:
            a = asht[engine]
            ea, et = a["external"]
            ia, it = a["internal"]
            row[COL_ASHT_EXT] = pct(ea, et)
            row[COL_ASHT_INT] = pct(ia, it)
            row[COL_ASHT_OVERALL] = pct(a["attested"], a["total"])
        else:
            row[COL_ASHT_EXT] = row[COL_ASHT_INT] = row[COL_ASHT_OVERALL] = "n/a"
        per_engine[engine] = row
    return per_engine


def table_rows(per_engine):
    return [(label, {e: per_engine[e][label] for e in ENGINE_ORDER}) for label in ROW_LABELS]


def main():
    per_engine = collect()

    lines = ["## Cross-Benchmark Precision Comparison\n"]
    lines.append("| Benchmark | " + " | ".join(display(e) for e in ENGINE_ORDER) + " |")
    lines.append("| :--- | " + " | ".join(":---:" for _ in ENGINE_ORDER) + " |")
    for label, row in table_rows(per_engine):
        lines.append(f"| {label} | " + " | ".join(row[e] for e in ENGINE_ORDER) + " |")

    report = "\n".join(lines)
    print(report)

    out_path = RELEASE_DIR / "output" / "cross_benchmark_precision.md"
    out_path.write_text(report + "\n", encoding="utf-8")
    print(f"\nSaved to {out_path}")


if __name__ == "__main__":
    main()
