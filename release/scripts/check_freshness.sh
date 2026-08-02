#!/usr/bin/env bash
# Reports whether main.pdf is stale relative to the scripts and data that
# feed it, so you know whether it's worth re-running run_pipeline.sh.
#
# This is a coarse mtime check, not a real dependency graph: it flags
# anything in the watched paths that is newer than main.pdf, whether or
# not that specific file actually changed the paper's content. That's
# deliberate -- false positives ("probably fine, but check") are cheap;
# false negatives (stale PDF, no warning) are the failure mode this exists
# to avoid.
#
# Usage:
#   release/scripts/check_freshness.sh          # human-readable report
#   release/scripts/check_freshness.sh -q        # quiet; exit code only
#
# Exit code: 0 if main.pdf is up to date, 1 if it looks stale.
set -euo pipefail

RELEASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
STACK_DIR="$(cd "$RELEASE_DIR/.." && pwd)"
JOINER_DIR="$STACK_DIR"
SUBMISSION_DIR="$JOINER_DIR/paper/submission"
PDF="$SUBMISSION_DIR/main.pdf"

QUIET=0
[[ "${1:-}" == "-q" ]] && QUIET=1

if [[ ! -f "$PDF" ]]; then
    echo "No PDF at $PDF yet -- nothing to compare against. Run run_pipeline.sh."
    exit 1
fi
PDF_MTIME=$(stat -f %m "$PDF" 2>/dev/null || stat -c %Y "$PDF")

# Paths that feed main.tex/main.pdf, grouped by pipeline stage. The two
# Vasu web-app scripts (build_vasu_sutra_glosses.py, download_vasu_sources.py)
# and their sources/ dir are deliberately excluded -- run_pipeline.sh's own
# comment notes they feed the review web app, not the paper.
WATCH_FILES=()

while IFS= read -r -d '' f; do
    WATCH_FILES+=("$f")
done < <(find "$RELEASE_DIR/scripts" -maxdepth 1 -name '*.py' \
    ! -name 'build_vasu_sutra_glosses.py' ! -name 'download_vasu_sources.py' \
    -print0)

while IFS= read -r -d '' f; do
    WATCH_FILES+=("$f")
done < <(find "$RELEASE_DIR/datasets" "$RELEASE_DIR/output" \
    -type f -print0 2>/dev/null)

while IFS= read -r -d '' f; do
    WATCH_FILES+=("$f")
done < <(find "$JOINER_DIR/benchmark" -maxdepth 1 -type f \
    \( -name '*.json' -o -name '*.txt' -o -name '*.csv' \) -print0 2>/dev/null)

WATCH_FILES+=("$SUBMISSION_DIR/main.tex")

stale=()
for f in "${WATCH_FILES[@]}"; do
    [[ -f "$f" ]] || continue
    f_mtime=$(stat -f %m "$f" 2>/dev/null || stat -c %Y "$f")
    if (( f_mtime > PDF_MTIME )); then
        stale+=("$f")
    fi
done

if [[ ${#stale[@]} -eq 0 ]]; then
    [[ $QUIET -eq 1 ]] || echo "main.pdf is up to date with all watched scripts/data (as of $(date -r "$PDF_MTIME" 2>/dev/null || date -d @"$PDF_MTIME"))."
    exit 0
else
    if [[ $QUIET -eq 0 ]]; then
        echo "main.pdf ($(date -r "$PDF_MTIME" 2>/dev/null || date -d @"$PDF_MTIME")) is STALE -- ${#stale[@]} watched file(s) changed more recently:"
        for f in "${stale[@]}"; do
            f_mtime=$(stat -f %m "$f" 2>/dev/null || stat -c %Y "$f")
            printf '  %s  (%s)\n' "$(date -r "$f_mtime" 2>/dev/null || date -d @"$f_mtime")" "${f#$STACK_DIR/}"
        done
        echo "Run release/run_pipeline.sh to refresh it."
    fi
    exit 1
fi
