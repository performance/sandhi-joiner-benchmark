"""
Dumps full per-item candidates (not just match booleans) for the 239-pair
deduplicated Real-Corpus battery, for four of the five engines -- the data
evaluate_single_vs_cascade.py computes live every run but never persists
beyond an aggregate ok/total count.

Reuses evaluate_single_vs_cascade.py's join functions and engine
initialization directly (imported as a module) so this produces exactly the
same candidates that script's aggregate Table 3 numbers are already built
from -- this is a read-only extension of that computation, not a
reimplementation, and does not change single_vs_cascade_results.txt or
any existing verified output.

Panini Engine is not recomputed here: its real-corpus results are already
cached per-pair in panini_real_corpus_*_results.json (single output, not
multi-candidate) and are folded in directly.

Output: benchmark/real_corpus_precision_raw.json, a list of
{pair, category, golds, candidates: {engine_name: [...]}}, one entry per
of the 239 deduplicated word pairs. Feeds
release/scripts/build_precision_worksheet_realcorpus.py.
"""
import json
from pathlib import Path

import evaluate_single_vs_cascade as evc

BENCHMARK_DIR = Path(__file__).resolve().parent
OUT_PATH = BENCHMARK_DIR / "real_corpus_precision_raw.json"

PANINI_FILES = [
    "panini_real_corpus_aitareya_results.json",
    "panini_real_corpus_hitopadesha_results.json",
    "panini_real_corpus_caraka_results.json",
    "panini_real_corpus_bhagavata_results.json",
]


def _normalize(s: str) -> str:
    return s.replace(" ", "").replace("'", "").strip()


def load_panini_lookup():
    lookup = {}
    for pf in PANINI_FILES:
        path = BENCHMARK_DIR / pf
        if not path.exists():
            continue
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        for row in data:
            pair = tuple(row["pre_sandhi"])
            res = row.get("panini_engine_result")
            if res is not None:
                lookup.setdefault(pair, set()).add(res)
    return lookup


def main():
    datasets_dir = BENCHMARK_DIR / "datasets"
    datasets = [
        "real_corpus_aitareya_n2_dedup.jsonl",
        "real_corpus_hitopadesha_n2_dedup.jsonl",
        "real_corpus_caraka_n2_dedup.jsonl",
        "real_corpus_bhagavata_n2_dedup.jsonl",
    ]

    sentences = []
    for name in datasets:
        path = datasets_dir / name
        if not path.exists():
            continue
        with open(path, encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                entry = json.loads(line)
                sentences.append({"entry": entry, "golds": set(entry["X_string_alternatives"])})

    panini_lookup = load_panini_lookup()

    out = []
    for i, item in enumerate(sentences):
        entry = item["entry"]
        words = entry["original_sequence"]
        flags = entry.get("flag_variant", {})
        wa = flags.get("write_avagraha", True)
        pv = flags.get("preserve_visarga_before_sibilant", False)
        yv = flags.get("apply_yv_lopa", False)
        pg = flags.get("apply_pragrhya", True)

        _, sutra = evc.join_padas_traced(
            words[0], words[1],
            write_avagraha=wa, preserve_visarga_before_sibilant=pv,
            apply_yv_lopa=yv, apply_pragrhya=pg,
        )
        if sutra is None:
            category = "no_sandhi"
        else:
            category = "cascade" if ("+" in sutra or "chain" in sutra) else "single_rule"

        sam_vars = evc.samsaadhanii_join(words)
        sp_vars = evc.sp_join(words)
        her_res = evc.heritage_join(words)
        vid_res = evc.vidyut_join_padas(words[0], words[1])
        panini_vars = panini_lookup.get(tuple(words))

        out.append({
            "pair": words,
            "category": category,
            "golds": sorted(item["golds"]),
            "candidates": {
                "Samsaadhanii": sorted(sam_vars),
                "sanskrit_parser": sorted(sp_vars),
                "Sanskrit Heritage": [her_res],
                "LUT-based": [vid_res],
                "Panini Engine": sorted(panini_vars) if panini_vars else [],
            },
        })
        if (i + 1) % 40 == 0:
            print(f"  {i + 1}/{len(sentences)} pairs processed...")

    OUT_PATH.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Wrote {len(out)} pairs to {OUT_PATH}")


if __name__ == "__main__":
    main()
