# Benchmarking Sanskrit Sandhi Joining

Reproduction package for *Benchmarking Sanskrit Sandhi Joining: A Survey of
Available Libraries and the State of Standard Benchmarks*. The compiled paper is at [`paper/submission/main.pdf`](paper/submission/main.pdf).

This repo contains:

- `src/sandhi_joiner/` — the multi-variant Pāṇinian sandhi-joining engine used
  as evaluation infrastructure (candidate-set generation, DCS audit harness,
  and the "harness sanity check" reported in the paper's tables).
- `benchmark/` — the five-engine evaluation scripts and cached per-engine
  results (Samsaadhanii, Sanskrit Heritage, `sanskrit_parser`, a LUT-based
  vidyut-sandhi simulator, Panini Engine) plus the curated benchmark datasets
  (LSK gold battery, real-corpus sentences, Aṣṭādhyāyī Sandhi Corpus).
- `release/` — the reproduction pipeline: `run_pipeline.sh` regenerates
  everything from cached data (or from scratch, where the external
  dependencies below are available), renders the paper's tables/bibliography,
  and recompiles the PDF. See [`release/REPRODUCE.md`](release/REPRODUCE.md)
  for the full stage-by-stage manifest, known gaps, and revision history.
- `paper/submission/` — the paper itself (`main.tex`/`main.pdf`), formatted
  with an ISCLS-derived LaTeX template. See `main.tex`'s header comment.

## Quick start

```bash
uv sync                       # installs src/sandhi_joiner + pinned deps (pyproject.toml)
./release/run_pipeline.sh     # regenerates tables from cached data, recompiles the PDF
```

`run_pipeline.sh` is cache-aware: by default it uses the committed
intermediate results and only re-renders the tables and PDF (fast, no
external dependencies). Two stages can optionally regenerate from raw
sources if you have them locally:

| Env var | Needed for | Default (used if unset, and if the path doesn't exist these stages are skipped in favor of committed caches) |
| --- | --- | --- |
| `DCS_CONLLU_DIR` | Rebuilding the real-corpus datasets from the raw Digital Corpus of Sanskrit CoNLL-U export | none — set it yourself |
| `HERITAGE_PLATFORM_DIR` | Re-running the Sanskrit Heritage Platform locally | none — set it yourself |

`FORCE=1 ./release/run_pipeline.sh` regenerates everything possible instead
of using caches. `release/scripts/check_freshness.sh` reports whether
`main.pdf` is stale relative to the scripts/data that feed it.

- Gemini and Claude models were used to assist with draft editing and code generation.  If any hallucinations or bugs are found, please file an issue on this public GitGub repository.


## Data provenance and licensing

Code in this repository (`src/`, `benchmark/*.py`, `release/`) is MIT
licensed — see [`LICENSE`](LICENSE).

Bundled/derived data has its own terms:

- **Digital Corpus of Sanskrit (DCS)**-derived data (the four real-corpus
  datasets and the DCS mismatch triage) is released under DCS's own **CC BY
  4.0** license, with attribution (Hellwig, 2010–2024).
- **SandhiKosh** (Bhardwaj et al., LREC 2018) is cited for the sūtra
  extraction behind `ashtadhyayi_sandhi_corpus.jsonl`. SandhiKosh's own
  source spreadsheets are **not redistributed here** — its stated terms are
  "free of cost for research purposes only," with no explicit redistribution
  grant. Only our own derived, transformed `ashtadhyayi_sandhi_corpus.jsonl`
  is included (already checked in; nothing needs to be downloaded to
  reproduce the paper's numbers). If you want to rebuild it from scratch,
  fetch the original spreadsheets yourself from
  [github.com/sanskrit-sandhi/SandhiKosh](https://github.com/sanskrit-sandhi/SandhiKosh).
- Per-engine outputs (Samsaadhanii, Sanskrit Heritage, `sanskrit_parser`,
  LUT-based, Panini Engine) are cached results from each tool run against
  the datasets above; see §2 of the paper for access/licensing notes on each
  tool itself.

## Citation

If you use this benchmark suite, please cite the paper (see
`paper/submission/references.bib` for the full reference list this work builds on).
