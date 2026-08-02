#!/usr/bin/env bash
# Top-level reproduction pipeline for the paper (paper/submission/main.tex).
#
# Regenerates raw joiner results where possible, falls back to the committed
# cache otherwise, then renders the paper's tables into release/output/.
#
# See release/REPRODUCE.md for the full data/script manifest, the external
# dependencies each stage needs, and known gaps/discrepancies.
#
# Usage:
#   ./run_pipeline.sh            # use caches, only regenerate what's missing
#   FORCE=1 ./run_pipeline.sh    # regenerate everything possible, ignoring caches
set -euo pipefail

RELEASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STACK_DIR="$(cd "$RELEASE_DIR/.." && pwd)"
JOINER_DIR="$STACK_DIR"
BENCH_DIR="$JOINER_DIR/benchmark"
PY="$JOINER_DIR/.venv/bin/python"
FORCE="${FORCE:-0}"

DCS_CONLLU_DIR="${DCS_CONLLU_DIR:-/Users/awesome/projects/sanskrit/vidyut/data/raw/dcs/conllu/files}"
HERITAGE_PLATFORM_DIR="${HERITAGE_PLATFORM_DIR:-/Users/awesome/projects/sanskrit/heritage-local/Heritage_Platform}"
export HERITAGE_PLATFORM_DIR

mkdir -p "$RELEASE_DIR/output"

log()  { printf '\n\033[1;34m==>\033[0m %s\n' "$1"; }
warn() { printf '\033[1;33m!!\033[0m %s\n' "$1"; }
skip() { printf '   (cached) %s\n' "$1"; }

# run_stage <description> <output-file-relative-to-benchmark> <command...>
# Skips the command if the output already exists and FORCE=0.
run_stage() {
    local desc="$1" out="$2"; shift 2
    if [[ "$FORCE" != "1" && -e "$BENCH_DIR/$out" ]]; then
        skip "$desc -> $out"
        return 0
    fi
    log "$desc"
    (cd "$BENCH_DIR" && "$@")
}

if [[ ! -x "$PY" ]]; then
    echo "No venv at $PY -- run 'uv sync' in $JOINER_DIR first (see REPRODUCE.md)." >&2
    exit 1
fi

# ---------------------------------------------------------------------------
# Stage 1: DCS dataset construction (needs the raw DCS CoNLL-U corpus).
# ---------------------------------------------------------------------------
if [[ -d "$DCS_CONLLU_DIR" ]]; then
    run_stage "Stage 1a: build corrected real-corpus datasets" \
        "datasets/real_corpus_bhagavata.jsonl" "$PY" build_corrected_datasets.py
    run_stage "Stage 1b: collect DCS cycle-consistency mismatches" \
        "raw_cycle_mismatches.json" "$PY" collect_dcs_mismatches.py
else
    warn "DCS corpus not found at $DCS_CONLLU_DIR -- skipping Stage 1, using committed datasets/real_corpus_*.jsonl and raw_cycle_mismatches.json as-is."
    warn "Set DCS_CONLLU_DIR to override, or edit the hardcoded base_dir in build_corrected_datasets.py / collect_dcs_mismatches.py."
fi

# ---------------------------------------------------------------------------
# Stage 2: DCS mismatch triage (also reads the raw DCS corpus directly).
# ---------------------------------------------------------------------------
if [[ -d "$DCS_CONLLU_DIR" ]]; then
    run_stage "Stage 2: triage all DCS mismatches (v2, canonical)" \
        "dcs_catch_all_triage_full.csv" "$PY" triage_all_mismatches_v2.py
else
    warn "DCS corpus not found -- skipping Stage 2, using committed dcs_catch_all_triage_full.csv as-is."
fi

# ---------------------------------------------------------------------------
# Stage 3: deduplicated length-2 datasets (local, needs Stage 1 output).
# ---------------------------------------------------------------------------
run_stage "Stage 3: build deduplicated n=2 real-corpus datasets" \
    "datasets/real_corpus_bhagavata_n2_dedup.jsonl" "$PY" build_dedup_n2_datasets.py

# ---------------------------------------------------------------------------
# Stage 4: LSK gold-battery evaluation (needs local Heritage install;
# Samsaadhanii/sanskrit_parser/Vidyut run locally with no network).
# ---------------------------------------------------------------------------
if [[ -d "$HERITAGE_PLATFORM_DIR" ]]; then
    run_stage "Stage 4: LSK battery, four local engines" \
        "vidyut_lsk_results.json" "$PY" run_and_save_lsk_json.py
else
    warn "Heritage local install not found at $HERITAGE_PLATFORM_DIR -- skipping Stage 4, using committed *_lsk_results.json as-is."
    warn "Set HERITAGE_PLATFORM_DIR to override."
fi
run_stage "Stage 4b: Panini Engine LSK battery (live API, no key needed)" \
    "panini_engine_lsk_results.json" "$PY" panini_engine_join.py \
    --input lsk_gold_battery.jsonl --out panini_engine_lsk_results.json --delay 1.0

# ---------------------------------------------------------------------------
# Stage 5: Ashtadhyayi Sandhi Corpus construction + evaluation (local, needs
# local Heritage install; source SandhiKosh spreadsheet already checked in).
# ---------------------------------------------------------------------------
run_stage "Stage 5a: build Ashtadhyayi Sandhi Corpus from SandhiKosh" \
    "datasets/ashtadhyayi_sandhi_corpus.jsonl" "$PY" build_comprehensive_corpus.py
if [[ -d "$HERITAGE_PLATFORM_DIR" ]]; then
    run_stage "Stage 5b: evaluate five engines on Ashtadhyayi Sandhi Corpus" \
        "ashtadhyayi_corpus_results.txt" "$PY" evaluate_ashtadhyayi_corpus.py
    run_stage "Stage 5c: dump per-item Ashtadhyayi candidates for precision adjudication" \
        "ashtadhyayi_precision_raw.json" "$PY" dump_ashtadhyayi_candidates.py
else
    warn "Heritage local install not found -- skipping Stage 5b/5c, using committed ashtadhyayi_corpus_results.txt / ashtadhyayi_precision_raw.json as-is."
fi

# ---------------------------------------------------------------------------
# Stage 6: real-corpus boundary-type evaluation, Table 3's core source
# (local, needs local Heritage install + Stage 3 output).
# ---------------------------------------------------------------------------
if [[ -d "$HERITAGE_PLATFORM_DIR" ]]; then
    run_stage "Stage 6: single-rule/cascade/no-sandhi evaluation (Table 3)" \
        "single_vs_cascade_results.txt" "$PY" evaluate_single_vs_cascade.py
    run_stage "Stage 6b: dump per-item Real-Corpus candidates for precision adjudication" \
        "real_corpus_precision_raw.json" "$PY" dump_real_corpus_candidates.py
else
    warn "Heritage local install not found -- skipping Stage 6/6b, using committed single_vs_cascade_results.txt / real_corpus_precision_raw.json as-is."
fi

# ---------------------------------------------------------------------------
# Stage 7: Panini Engine real-corpus results. No API key needed (confirmed --
# the endpoint accepts unauthenticated requests), but this pipeline does not
# auto-drive it: 816 rate-limited network calls take ~15 minutes and this
# data was already confirmed clean (Devanagari input from the start, not
# exposed to the IAST bug the LSK battery had -- see REPRODUCE.md). Cached
# benchmark/panini_real_corpus_*_results.json are used as-is; run
# panini_engine_join.py manually per REPRODUCE.md if you want to refresh it.
# ---------------------------------------------------------------------------
if [[ "$FORCE" == "1" ]]; then
    warn "FORCE=1, but this pipeline still does not auto-drive panini_engine_join.py for real-corpus data"
    warn "(816 network calls). Run it manually per REPRODUCE.md if you want to refresh the cache."
else
    skip "Stage 7: Panini Engine real-corpus results (using committed benchmark/panini_real_corpus_*_results.json)"
fi

# ---------------------------------------------------------------------------
# Stage 8: render the paper's tables from whatever is now on disk (local only).
# ---------------------------------------------------------------------------
log "Stage 8: render tables into release/output/"
"$PY" "$RELEASE_DIR/scripts/build_panini_realcorpus_boundary.py"
"$PY" "$RELEASE_DIR/scripts/build_lsk_recall_summary.py"
"$PY" "$RELEASE_DIR/scripts/build_lsk_precision_summary.py"
"$PY" "$RELEASE_DIR/scripts/build_precision_summary_realcorpus.py"
"$PY" "$RELEASE_DIR/scripts/build_precision_summary_ashtadhyayi.py"
"$PY" "$RELEASE_DIR/scripts/build_sutra_coverage_by_engine.py"
"$PY" "$RELEASE_DIR/scripts/build_dcs_triage_table.py"
"$PY" "$RELEASE_DIR/scripts/build_recall_comparisons.py"
"$PY" "$RELEASE_DIR/scripts/build_cross_benchmark_precision.py"
"$PY" "$RELEASE_DIR/scripts/build_lsk_full_results.py"

# Vasu sutra-gloss extraction for the expert-review web app (not part of the
# paper itself -- see REPRODUCE.md, "Post-v15: Vasu sutra-gloss extraction").
# Needs release/sources/vasu_ashtadhyayi/vol*.txt, which are checked in but
# can be refreshed from archive.org with download_vasu_sources.py if missing.
if [[ -f "$RELEASE_DIR/sources/vasu_ashtadhyayi/vol1.txt" ]]; then
    "$PY" "$RELEASE_DIR/scripts/build_vasu_sutra_glosses.py"
else
    warn "release/sources/vasu_ashtadhyayi/ not found -- skipping Vasu sutra-gloss extraction."
    warn "Run 'python release/scripts/download_vasu_sources.py' first (network access to archive.org)."
fi

# ---------------------------------------------------------------------------
# Stage 9: assemble and compile the LaTeX submission (local only).
# main.tex's prose is hand-written, not generated -- only the tables and
# bibliography are. Re-running these five scripts keeps those fragments in
# sync with whatever is on disk; the prose itself is not touched by this
# pipeline (see main.tex's own header comment).
# ---------------------------------------------------------------------------
SUBMISSION_DIR="$JOINER_DIR/paper/submission"
if command -v xelatex >/dev/null 2>&1 && command -v bibtex >/dev/null 2>&1; then
    log "Stage 9: render LaTeX table/bib fragments and compile main.pdf"
    "$PY" "$RELEASE_DIR/scripts/build_references_bib.py"
    "$PY" "$RELEASE_DIR/scripts/build_lsk_recall_summary_tex.py"
    "$PY" "$RELEASE_DIR/scripts/build_lsk_precision_summary_tex.py"
    "$PY" "$RELEASE_DIR/scripts/build_lsk_sample_tex.py"
    "$PY" "$RELEASE_DIR/scripts/build_dcs_triage_table_tex.py"
    "$PY" "$RELEASE_DIR/scripts/build_recall_comparisons_tex.py"
    "$PY" "$RELEASE_DIR/scripts/build_cross_benchmark_precision_tex.py"
    "$PY" "$RELEASE_DIR/scripts/build_sutra_coverage_by_engine_tex.py"
    (
        cd "$SUBMISSION_DIR"
        xelatex -interaction=nonstopmode -halt-on-error main.tex >/dev/null
        bibtex main >/dev/null
        xelatex -interaction=nonstopmode -halt-on-error main.tex >/dev/null
        xelatex -interaction=nonstopmode -halt-on-error main.tex >/dev/null
    ) || warn "LaTeX compile failed -- see $SUBMISSION_DIR/main.log for details. Table/bib fragments were still regenerated."
    if [[ -f "$SUBMISSION_DIR/main.pdf" ]]; then
        log "Wrote $SUBMISSION_DIR/main.pdf"
    fi
else
    warn "xelatex/bibtex not found on PATH -- skipping Stage 9 (LaTeX PDF)."
    warn "Table/bib .tex fragments were not regenerated either; run the five build_*_tex.py scripts and the xelatex/bibtex/xelatex/xelatex sequence manually in $SUBMISSION_DIR once TeX Live is installed."
fi

log "Done. Rendered tables are in $RELEASE_DIR/output/"
