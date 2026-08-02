"""
Computes per-engine sutra coverage on the Aṣṭādhyāyī Sandhi Corpus: for each of
the 203 distinct sutras the corpus draws from SandhiKosh, does each engine
correctly join at least one of that sutra's canonical example(s)? This is the
"engine X correctly handles N of 203 sutras" result Section 5.3 argues for but
never previously delivered -- see release/REPRODUCE.md's changelog for why.

Uses the recall definition (does gold appear anywhere in the candidate set,
manuscript Section 2.2), not the precision-adjudicated worksheets -- this is a
different question (breadth across the ruleset, not correctness of every
candidate) and is fully mechanical, no manual adjudication needed.

Reads benchmark/datasets/ashtadhyayi_sandhi_corpus.jsonl (for the sutra field
per entry) and benchmark/ashtadhyayi_precision_raw.json (for per-pair
candidates per engine, produced by benchmark/dump_ashtadhyayi_candidates.py).
Multiple entries can share the same pre_sandhi pair with different gold (8 such
pairs in the current corpus, each testing two attested resolutions under
different sutras) -- matching is done per-entry against its own gold, not
per-pair, so this is handled correctly.

Panini Engine is excluded -- not evaluated on this corpus at all (see Table 2).
"""
import json
from pathlib import Path

BENCHMARK_DIR = Path(__file__).resolve().parents[2] / "benchmark"
CORPUS_PATH = BENCHMARK_DIR / "datasets" / "ashtadhyayi_sandhi_corpus.jsonl"
RAW_PATH = BENCHMARK_DIR / "ashtadhyayi_precision_raw.json"
OUT_PATH = Path(__file__).resolve().parents[1] / "output" / "sutra_coverage_by_engine.md"

ENGINES = ["Samsaadhanii", "sanskrit_parser", "Sanskrit Heritage", "LUT-based"]


def norm(s: str) -> str:
    return s.replace(" ", "").replace("'", "").strip()


def collect():
    """Returns ({engine: (handled, total_sutras)}, total_sutras) -- shared by
    this script's markdown renderer and
    build_sutra_coverage_by_engine_tex.py's LaTeX renderer."""
    entries = [json.loads(line) for line in open(CORPUS_PATH, encoding="utf-8") if line.strip()]
    raw = json.loads(RAW_PATH.read_text(encoding="utf-8"))
    candidates_by_pair = {tuple(r["pair"]): r["candidates"] for r in raw}

    total_sutras = len(set(e["sutra"] for e in entries))

    results = {}
    for engine in ENGINES:
        handled_sutras = set()
        for e in entries:
            pair = tuple(e["pre_sandhi"])
            gold = norm(e["post_sandhi"])
            cands = {norm(c) for c in candidates_by_pair.get(pair, {}).get(engine, [])}
            if gold in cands:
                handled_sutras.add(e["sutra"])
        results[engine] = (len(handled_sutras), total_sutras)
    return results, total_sutras


def main():
    results, total_sutras = collect()

    lines = [
        f"Per-engine sutra coverage on the Aṣṭādhyāyī Sandhi Corpus "
        f"({total_sutras} distinct sutras, 282 entries):",
        "",
        "| Engine | Sutras handled | Coverage |",
        "| :--- | :---: | :---: |",
    ]
    for engine, (handled, total) in results.items():
        lines.append(f"| {engine} | {handled}/{total} | {handled/total*100:.1f}% |")

    report = "\n".join(lines)
    print(report)
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(report + "\n", encoding="utf-8")
    print(f"\nSaved to {OUT_PATH}")
    return results


if __name__ == "__main__":
    main()
