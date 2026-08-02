"""
Reconstructs Panini Engine's real-corpus numbers for Table 2 ("Real-Corpus (n=239)")
and Table 3 (Single-Rule / Cascading / No-Sandhi) in manuscript_v7.md.

Why this script exists: no script in benchmark/ computes these numbers directly.
evaluate_single_vs_cascade.py (the source of Table 3 for the other four engines)
never calls Panini Engine at all. This script fills that gap by joining the
already-cached benchmark/panini_real_corpus_*_results.json (produced by
panini_engine_join.py against the live API — see benchmark/panini_engine_join.py)
against the deduplicated gold-set data in benchmark/datasets/*_n2_dedup.jsonl
(produced by build_dedup_n2_datasets.py), using the identical boundary
categorization (join_padas_traced) and gold-set scoring rule that
evaluate_single_vs_cascade.py uses for the other five engines.

Verified against the published paper numbers (2026-07-11): reproduces exactly
single-rule 45/110, cascading 53/61, no-sandhi 35/68, overall 133/239 (55.6%).

Does NOT call the Panini Engine API itself -- it only reads the cached per-sentence
results already checked into benchmark/. To regenerate those caches from scratch you
need PANINI_ENGINE_API_KEY and network access to api.paniniengine.com; see
panini_engine_join.py.
"""
import json
import sys
from pathlib import Path

BENCHMARK_DIR = Path(__file__).resolve().parents[2] / "benchmark"
sys.path.insert(0, str(BENCHMARK_DIR.parent / "src"))
from sandhi_joiner.joiner import join_padas_traced  # noqa: E402

DEDUP_FILES = [
    "real_corpus_aitareya_n2_dedup.jsonl",
    "real_corpus_hitopadesha_n2_dedup.jsonl",
    "real_corpus_caraka_n2_dedup.jsonl",
    "real_corpus_bhagavata_n2_dedup.jsonl",
]
PANINI_FILES = [
    "panini_real_corpus_aitareya_results.json",
    "panini_real_corpus_hitopadesha_results.json",
    "panini_real_corpus_caraka_results.json",
    "panini_real_corpus_bhagavata_results.json",
]


def _normalize(s: str) -> str:
    return s.replace(" ", "").replace("'", "").strip()


def main():
    datasets_dir = BENCHMARK_DIR / "datasets"

    panini_lookup = {}
    for pf in PANINI_FILES:
        path = BENCHMARK_DIR / pf
        if not path.exists():
            print(f"Missing {path} -- run panini_engine_join.py first (needs PANINI_ENGINE_API_KEY).")
            sys.exit(1)
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        for row in data:
            pair = tuple(row["pre_sandhi"])
            res = row.get("panini_engine_result")
            if res is None:
                continue
            panini_lookup.setdefault(pair, set()).add(_normalize(res))

    cats = {c: {"ok": 0, "total": 0} for c in ("single_rule", "cascade", "no_sandhi")}
    missing = 0

    for df in DEDUP_FILES:
        path = datasets_dir / df
        if not path.exists():
            print(f"Missing {path} -- run build_dedup_n2_datasets.py first.")
            sys.exit(1)
        with open(path, encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                entry = json.loads(line)
                words = entry["original_sequence"]
                pair = tuple(words)
                gold_set = {_normalize(g) for g in entry["X_string_alternatives"]}
                flags = entry.get("flag_variant", {})
                _, sutra = join_padas_traced(
                    words[0], words[1],
                    write_avagraha=flags.get("write_avagraha", True),
                    preserve_visarga_before_sibilant=flags.get("preserve_visarga_before_sibilant", False),
                    apply_yv_lopa=flags.get("apply_yv_lopa", False),
                    apply_pragrhya=flags.get("apply_pragrhya", True),
                )
                if sutra is None:
                    cat = "no_sandhi"
                else:
                    cat = "cascade" if ("+" in sutra or "chain" in sutra) else "single_rule"

                cats[cat]["total"] += 1
                pres = panini_lookup.get(pair)
                if pres is None:
                    missing += 1
                    continue
                if pres & gold_set:
                    cats[cat]["ok"] += 1

    if missing:
        print(f"Warning: {missing} dedup pairs had no cached Panini result.")

    lines = []
    lines.append("Panini Engine — real-corpus boundary-type breakdown (reconstructed)")
    lines.append("=" * 60)
    s = cats["single_rule"]; c = cats["cascade"]; n = cats["no_sandhi"]
    lines.append(f"Single-Rule (n={s['total']}): {s['ok']}/{s['total']} ({s['ok']/s['total']*100:.1f}%)")
    lines.append(f"Cascading   (n={c['total']}): {c['ok']}/{c['total']} ({c['ok']/c['total']*100:.1f}%)")
    lines.append(f"No-Sandhi   (n={n['total']}): {n['ok']}/{n['total']} ({n['ok']/n['total']*100:.1f}%)")
    tot_ok = s["ok"] + c["ok"] + n["ok"]
    tot_n = s["total"] + c["total"] + n["total"]
    lines.append(f"Overall     (n={tot_n}): {tot_ok}/{tot_n} ({tot_ok/tot_n*100:.1f}%)")
    report = "\n".join(lines)
    print(report)

    out_path = Path(__file__).resolve().parents[1] / "output" / "panini_realcorpus_boundary.txt"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(report + "\n", encoding="utf-8")
    print(f"\nSaved to {out_path}")


if __name__ == "__main__":
    main()
