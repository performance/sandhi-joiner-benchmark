# Curated datasets

Copies of exactly the data files this paper cites and releases (§5.8), pulled
out of `01-joiner/benchmark/{,datasets/}`, which also contains a lot of
exploratory/dead files that are *not* part of the paper. `benchmark/` remains
the source of truth (these are copies, not symlinks, so this bundle is
portable) — see `../REPRODUCE.md` for how each file is produced and used.

| File | Role |
| --- | --- |
| `lsk_gold_battery.jsonl` | The 80-item LSK gold battery (§3.2, §5.1). Hand-curated. |
| `real_corpus_{aitareya,hitopadesha,caraka,bhagavata}.jsonl` | The four corrected real-corpus datasets (§5.2–§5.5). Still contain the duplicate-row defect described in §5.6.3 (not yet fixed upstream — see REPRODUCE.md). |
| `real_corpus_*_n2_dedup.jsonl` | Deduplicated length-2 subsets of the above (§5.5, Table 3's n=239). |
| `ashtadhyayi_sandhi_corpus.jsonl` | The 282-entry Aṣṭādhyāyī Sandhi Corpus (§5.3, §5.4). |
| `dcs_catch_all_triage_full.csv` | The full 8,812-row DCS mismatch triage, 11-category taxonomy (§5.2.2). |
| `raw_cycle_mismatches.json` | Intermediate artifact, not a final release file on its own — the pre-triage cycle-consistency mismatch list that `dcs_catch_all_triage_full.csv` is derived from. Included because it's the direct source of the "8,812 mismatches" figure cited in §5.2.1/§5.2.2 and lets the triage step be regenerated without needing DCS corpus access again. |

## Deliberately excluded

Everything else in `benchmark/datasets/` is exploratory or dead, not part of
the paper's results:

- `test.jsonl` — exploratory dataset, never mentioned in the manuscript (see `PIPELINE.md`'s audit).
- `synthetic_targeted.jsonl` — one canonical example per rule in this codebase's own registry (`build_targeted_synthetic.py`), a development self-test fixture, not a paper artifact.
- `sandhikosh/*.xls` — the raw upstream spreadsheet `ashtadhyayi_sandhi_corpus.jsonl` is compiled from. Left in `benchmark/datasets/sandhikosh/` rather than duplicated here since it's a build input, not a final released file.
- Everything flagged "dead"/"orphaned" in `REPRODUCE.md`'s manifest and `PIPELINE.md`'s audit: `dcs_mismatches_clean_full.csv`, `dcs_catch_all_triage.csv` (no `_full` suffix), `dcs_mismatches_report.json`, `dcs_cycle_failures.json`, the four stale `*table*.md` snapshots.

Per-engine evaluation *result* caches (`*_lsk_results.json`,
`panini_real_corpus_*.json`, `single_vs_cascade_results.txt`,
`ashtadhyayi_corpus_results.txt`, etc.) are intentionally **not** copied here
— this folder is the input/gold data, not evaluation output. Those are
covered by `release/scripts/` and `release/output/`, and read directly from
`benchmark/` where they already live.
