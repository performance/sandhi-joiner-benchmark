"""
PROPOSED, NOT YET RUN. See the plan in the conversation this was written for
before executing this.

Fixes and extends benchmark/analyze_rules_cascades.py to produce the numbers
manuscript_v8.md Section 5.2.3 currently withholds ("has not yet been rerun
and reconfirmed against the corrected data... we withhold precise
percentages here") and that Section 5.3 currently cites without any
reproducing source (162,186 boundaries; 31 rules; 50.5% no-sandhi -- none of
these three numbers currently appear in any file in this repo other than the
manuscript itself).

Three bugs in the original script this fixes:

1. It globs every `*.jsonl` in benchmark/datasets/ instead of naming the four
   real-corpus files explicitly. As of 2026-07-10 that directory also
   contains ashtadhyayi_sandhi_corpus.jsonl and synthetic_targeted.jsonl,
   both of which use a pre_sandhi/post_sandhi schema, not original_sequence.
   ashtadhyayi_sandhi_corpus.jsonl sorts first alphabetically, so the
   original script crashes with a KeyError before reaching any real-corpus
   file. This version names the four canonical files explicitly.
2. It hardcodes this machine's absolute path instead of a relative one.
3. It never tracks *which* individual sutra fired, only a coarse 6-category
   taxonomy -- so it cannot produce Section 5.3's "31 rules fire" claim.
   This version adds atomic-sutra decomposition, since some cascades in this
   codebase's registry are encoded as one Rule with a composite ID string
   (e.g. "8.3.34 (+ 8.4.40/41 chain)", "6.1.113+114" meaning 6.1.113 AND
   6.1.114) -- counting "distinct sutras" requires parsing those apart.

Expect the freshly computed numbers to differ from what's currently
published in Section 5.3 (162,186 / 31 / 50.5%): the stale log this replaces
already disagrees with those published figures (165,371 total boundaries
across the four real corpora, not 162,186), so neither number has been shown
to come from the dataset files as they currently exist on disk.

The n2_dedup.jsonl variants are deliberately excluded even though they share
the original_sequence schema and wouldn't crash -- they're a deduplicated
subset of the same underlying sentences (see build_dedup_n2_datasets.py) and
including them would double-count boundaries already covered by the
non-dedup files.

DEDUP, revised: this version pools and deduplicates the four real-corpus
files at the whole-*sentence* level via dataset_common.dedup_boundary_records
(key = (words, gold), same canonical definition Table 3 uses) before tracing
any boundary. This is deliberately NOT the same thing as
build_dedup_n2_datasets.py's length-2-only dedup -- that exists to give
Table 3 fair per-boundary-*type* scoring. Here the goal is different: Section
5.2.3/5.3 are claims about how often each sutra genuinely fires in running
text, so a common boundary recurring across many distinct, legitimately
different sentences should still count many times. Whole-sentence dedup
removes exactly the spurious signal (the same sentence extracted twice from
one source document, per Section 5.6.3) without flattening real linguistic
frequency. See dataset_common.py's docstring for the full reasoning.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

RELEASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(RELEASE_DIR))
from dataset_common import dedup_boundary_records  # noqa: E402

BENCHMARK_DIR = RELEASE_DIR.parents[1] / "benchmark"
ROOT_DIR = BENCHMARK_DIR.parent
sys.path.insert(0, str(ROOT_DIR / "src"))
from sandhi_joiner.joiner import join_padas_traced  # noqa: E402
from sandhi_joiner.rules import default_registry  # noqa: E402

# Explicit, not a glob -- see module docstring, bug #1.
REAL_CORPUS_FILES = [
    "real_corpus_aitareya.jsonl",
    "real_corpus_hitopadesha.jsonl",
    "real_corpus_caraka.jsonl",
    "real_corpus_bhagavata.jsonl",
]

TAXONOMY_TABLE = {
    "1.1.11": "pragrhya",
    **{s: "vowel" for s in ["6.1.77", "6.1.78", "6.1.87", "6.1.88", "6.1.101", "6.1.109"]},
    **{s: "visarga" for s in [
        "6.1.113", "6.1.114", "6.1.132", "8.2.66", "8.3.14", "8.3.15", "8.3.17",
        "8.3.19", "8.3.22", "8.3.34", "8.3.36", "6.3.111",
    ]},
    **{s: "consonant" for s in [
        "8.3.23", "6.1.73", "8.4.40", "8.4.41", "8.4.45", "8.4.53", "8.4.55",
        "8.4.60", "8.4.62", "8.4.63", "8.3.7", "8.3.32", "8.2.30",
    ]},
}

# Either a full "N.N.N" reference anywhere, or a bare number immediately
# after "+"/"/" that is NOT itself the start of another full reference
# (the negative lookahead keeps "+ 8.4.40" from being misread as bare "8").
_SUTRA_TOKEN_RE = re.compile(r"(\d+\.\d+\.\d+)|[+/]\s*(\d+)(?!\.\d)")


def atomic_sutras(sutra_field: str) -> set[str]:
    """Decomposes a (possibly composite) rule.sutra string into individual
    Ashtadhyayi sutra references, by extracting sutra-shaped tokens directly
    rather than tokenizing and validating every fragment -- this way,
    descriptive annotations (e.g. "(class)", "chain") are simply not matched
    and don't need to be enumerated in advance. Handles every convention
    currently in the registry:
      "8.4.63 + 8.4.40"              -> {"8.4.63", "8.4.40"}
      "6.1.113+114"                  -> {"6.1.113", "6.1.114"}  (shared prefix)
      "8.3.34 (+ 8.4.40/41 chain)"   -> {"8.3.34", "8.4.40", "8.4.41"}
      "6.1.89 (class)"               -> {"6.1.89"}

    A bare numeric fragment (e.g. "114") inherits the chapter.section prefix
    of the most recently seen full "N.N.N" fragment to its left.
    """
    atoms = set()
    last_prefix = None
    for m in _SUTRA_TOKEN_RE.finditer(sutra_field):
        full, bare = m.group(1), m.group(2)
        if full:
            atoms.add(full)
            last_prefix = ".".join(full.split(".")[:2]) + "."
        elif bare and last_prefix:
            atoms.add(last_prefix + bare)
    if not atoms:
        raise ValueError(f"No sutra references found in {sutra_field!r}")
    return atoms


def self_test_parser():
    """Asserts the parser against every sutra= string currently registered,
    so a future rule addition with a new composite format fails loudly here
    instead of silently under/over-counting distinct sutras."""
    all_registered = {rule.sutra for rule in default_registry().rules()}
    for s in all_registered:
        try:
            result = atomic_sutras(s)
        except ValueError as e:
            raise AssertionError(f"Parser cannot handle registered sutra string: {s!r}") from e
        if not result:
            raise AssertionError(f"Parser produced no atoms for: {s!r}")

    # Spot checks against the composite formats known at time of writing.
    checks = {
        "6.1.113+114": {"6.1.113", "6.1.114"},
        "8.3.34 (+ 8.4.40/41 chain)": {"8.3.34", "8.4.40", "8.4.41"},
        "8.4.63 + 8.4.40": {"8.4.63", "8.4.40"},
        "6.1.89 (class)": {"6.1.89"},
    }
    for s, expected in checks.items():
        if s in all_registered:
            got = atomic_sutras(s)
            assert got == expected, f"{s!r}: expected {expected}, got {got}"

    total_atomic = set()
    for s in all_registered:
        total_atomic |= atomic_sutras(s)
    print(f"Self-test passed. Registry: {len(all_registered)} rule entries, "
          f"{len(total_atomic)} distinct atomic sutras total.")
    return total_atomic


def classify(sutra_field: str) -> str:
    for atom in atomic_sutras(sutra_field):
        if atom in TAXONOMY_TABLE:
            return TAXONOMY_TABLE[atom]
    return "other"


def analyze_groups(groups: list) -> dict:
    """groups: list[dataset_common.BoundaryGroup] -- already deduplicated."""
    total = 0
    single = 0
    cascade = 0
    no_sandhi = 0
    taxonomy = Counter()
    sutra_freq = Counter()

    for group in groups:
        words = group.words
        flags = group.flags
        result = words[0]
        for i in range(1, len(words)):
            total += 1
            joined, sutra = join_padas_traced(
                result, words[i],
                write_avagraha=flags.get("write_avagraha", True),
                preserve_visarga_before_sibilant=flags.get("preserve_visarga_before_sibilant", False),
                apply_yv_lopa=flags.get("apply_yv_lopa", False),
                apply_pragrhya=flags.get("apply_pragrhya", True),
            )
            if sutra is None:
                no_sandhi += 1
                taxonomy["no_sandhi"] += 1
            else:
                atoms = atomic_sutras(sutra)
                for atom in atoms:
                    sutra_freq[atom] += 1
                taxonomy[classify(sutra)] += 1
                if "+" in sutra or "chain" in sutra:
                    cascade += 1
                else:
                    single += 1
            result = joined

    return {
        "total_boundaries": total,
        "single_rule": single,
        "cascade": cascade,
        "no_sandhi": no_sandhi,
        "taxonomy": dict(taxonomy),
        "distinct_sutras_fired": len(sutra_freq),
        "sutra_frequency": sutra_freq.most_common(),
    }


def load_jsonl(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def main():
    total_atomic_in_registry = self_test_parser()

    lsk_entries = load_jsonl(BENCHMARK_DIR / "lsk_gold_battery.jsonl")
    lsk_groups = dedup_boundary_records(lsk_entries)  # no-op for LSK (80 curated, distinct items)
    lsk_result = analyze_groups(lsk_groups)

    # Needed alongside real_corpus_pooled for the real-vs-Ashtadhyayi sutra-
    # coverage comparison figure -- dedup is a no-op here too (282 curated,
    # distinct entries by construction) but goes through the same pipeline
    # for uniformity.
    #
    # IMPORTANT: `ashtadhyayi_result` (below) traces the corpus's word pairs
    # through OUR OWN 36-rule registry, same as the real-corpus analysis --
    # that measures how well *our joiner* aligns with the corpus, not the
    # corpus's actual designed coverage (it was built from SandhiKosh
    # targeting 203 distinct sutras/sub-rules, most of which our own
    # registry doesn't implement at all, so this trace will always
    # undercount it). For the coverage-comparison figure and any "X of 203"
    # claim, use `ashtadhyayi_own_annotation_sutra_count` instead, which
    # reads the corpus's own `sutra`/`sub_rule` field directly.
    ashtadhyayi_entries = load_jsonl(BENCHMARK_DIR / "datasets" / "ashtadhyayi_sandhi_corpus.jsonl")
    ashtadhyayi_result = analyze_groups(dedup_boundary_records(ashtadhyayi_entries))
    ashtadhyayi_own_sutra_freq = Counter(
        e.get("sutra") or e.get("sub_rule") for e in ashtadhyayi_entries
    )

    per_corpus = {}
    raw_row_count = 0
    pooled_entries = []
    for fname in REAL_CORPUS_FILES:
        path = BENCHMARK_DIR / "datasets" / fname
        entries = load_jsonl(path)
        raw_row_count += len(entries)
        per_corpus[fname] = analyze_groups(dedup_boundary_records(entries))
        pooled_entries.extend(entries)

    pooled_groups = dedup_boundary_records(pooled_entries)
    exact_duplicates_collapsed = sum(g.exact_duplicates_collapsed for g in pooled_groups)
    pooled_result = analyze_groups(pooled_groups)

    output = {
        "registry_total_distinct_sutras": len(total_atomic_in_registry),
        "lsk_battery": lsk_result,
        "real_corpus_dedup_diagnostic": {
            "raw_rows_across_4_files": raw_row_count,
            "distinct_sentence_groups": len(pooled_groups),
            "exact_duplicate_rows_collapsed": exact_duplicates_collapsed,
            "note": "Whole-sentence dedup (all lengths), not the same scope as "
                    "the 816-row/577-duplicate figure in Section 5.6.3, which is "
                    "restricted to length-2 sentences only -- not directly "
                    "comparable, but the same defect class.",
        },
        "real_corpus_pooled": pooled_result,
        "real_corpus_per_file": per_corpus,
        "ashtadhyayi_corpus_harness_trace": ashtadhyayi_result,
        "ashtadhyayi_corpus_own_annotation": {
            "distinct_sutras": len(ashtadhyayi_own_sutra_freq),
            "total_entries": sum(ashtadhyayi_own_sutra_freq.values()),
            "sutra_frequency": ashtadhyayi_own_sutra_freq.most_common(),
        },
    }

    out_path = Path(__file__).resolve().parents[1] / "output" / "sutra_distribution.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    print(f"\nLSK: {lsk_result['total_boundaries']} boundaries, "
          f"{lsk_result['distinct_sutras_fired']} distinct sutras fired")
    print(f"Real-corpus dedup: {raw_row_count} raw rows -> {len(pooled_groups)} distinct sentences "
          f"({exact_duplicates_collapsed} exact-duplicate rows collapsed)")
    print(f"Real-corpus (pooled, 4 canonical files): {pooled_result['total_boundaries']} boundaries, "
          f"{pooled_result['distinct_sutras_fired']}/{len(total_atomic_in_registry)} "
          f"registry sutras fired, "
          f"{pooled_result['no_sandhi']/pooled_result['total_boundaries']*100:.1f}% no-sandhi")
    print(f"Ashtadhyayi corpus (own annotation): {len(ashtadhyayi_own_sutra_freq)} distinct sutras "
          f"across {sum(ashtadhyayi_own_sutra_freq.values())} entries")
    print(f"\nSaved full breakdown to {out_path}")


if __name__ == "__main__":
    main()
