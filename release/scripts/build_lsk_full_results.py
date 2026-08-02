"""
Renders manuscript_v15.md's Table 1 (full 80-row LSK battery, all five engines,
SLP1 + Devanagari, ✅/🔹/❌ markers) mechanically from:

  - benchmark/lsk_gold_battery.jsonl        (row order, gold)
  - benchmark/{heritage,samsaadhanii,sanskrit_parser,vidyut,panini_engine}_lsk_results.json

Why this exists: prior to this script, Table 1 was hand-assembled (see
REPRODUCE.md) -- `generate_lsk_table.py` recomputes live instead of reading
these caches, and has its own uncorrected Heritage web-fallback bug, and no
`*table*.md` snapshot on disk matches any current output shape. Hand assembly
is exactly the failure mode this script is meant to remove.

Matching rule (Section 5.1): whitespace-normalized comparison, avagraha (')
treated as meaningful -- i.e. normalize by stripping spaces only, never
strip "'". This matches the `_normalize()` already used to compute the
`match` field in the five JSON caches, so those fields are trusted directly.

Devanagari rendering rule: if a candidate is the *exact* literal
concatenation of the input words (no phonetic change, no space --
e.g. "rAma"+"aBAti" -> "rAmaaBAti"), render its Devanagari with a hyphen
between the words ("राम-अभाति") so it doesn't read as one fused, misleading
word. Every other candidate (including ones with an internal space, which
transliterate() passes through unchanged) is transliterated directly.

Known limitation -- read before trusting this as a byte-identical
replacement: spot-checking against the current manuscript table surfaced
that at least one row (LSK018, sanskrit_parser) shows candidate strings in
the manuscript that do not match sanskrit_parser_lsk_results.json's current
content at all (different letters, not just different formatting) -- meaning
the manuscript table predates the current cache for at least that cell. Run
`verify_lsk_full_results_against_manuscript.py` after regenerating and read
its report before replacing the manuscript's Table 1 with this script's
output.

Panini Engine's cache (benchmark/panini_engine_lsk_results.json) was
regenerated 2026-07-11 with a live, verified run after fixing a real bug in
panini_engine_join.py (it round-tripped through IAST before querying the API,
and the API's IAST parser corrupts aspirate consonants; sending SLP1 directly
avoids it). Re-verified: 66/80 (82.5%), an exact match to the previously
published figure. See release/REPRODUCE.md's changelog for detail.
"""
import json
import sys
from pathlib import Path

BENCHMARK_DIR = Path(__file__).resolve().parents[2] / "benchmark"
ROOT_DIR = BENCHMARK_DIR.parent
sys.path.insert(0, str(ROOT_DIR / "src"))
from sandhi_joiner.transliterate import transliterate, Script  # noqa: E402


def _normalize(s: str) -> str:
    return s.replace(" ", "")


def to_dev(slp1: str) -> str:
    return transliterate(slp1, Script.SLP1, Script.DEVANAGARI)


def render_candidate_devanagari(candidate: str, words: list[str]) -> str:
    literal_concat = "".join(words)
    if len(words) > 1 and candidate == literal_concat:
        return "-".join(to_dev(w) for w in words)
    return to_dev(candidate)


def load_lsk_battery():
    path = BENCHMARK_DIR / "lsk_gold_battery.jsonl"
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def load_multi_candidate(filename, result_key):
    """For engines whose JSON stores a list of candidates (sanskrit_parser, Samsaadhanii)."""
    path = BENCHMARK_DIR / filename
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return {r["id"]: r[result_key] for r in data}


def load_single_candidate(filename, result_key):
    """For engines whose JSON stores one scalar result (Heritage, Vidyut)."""
    path = BENCHMARK_DIR / filename
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return {r["id"]: ([r[result_key]] if r.get(result_key) else []) for r in data}


def render_cell(candidates: list[str], gold: str, words: list[str]) -> str:
    if not candidates:
        return "❌ (no result)"
    target = _normalize(gold)
    # Preserve first-seen order; dedup on exact raw string only (not normalized) --
    # see module docstring on why normalized dedup was not attempted.
    seen = []
    for c in candidates:
        if c not in seen:
            seen.append(c)

    matches = [c for c in seen if _normalize(c) == target]
    others = [c for c in seen if _normalize(c) != target]

    parts = []
    for c in matches:
        parts.append(f"✅ `{c}`<br>{render_candidate_devanagari(c, words)}")
    if not matches and others:
        first, rest = others[0], others[1:]
        parts.append(f"❌ `{first}`<br>{render_candidate_devanagari(first, words)}")
        others = rest
    for c in others:
        parts.append(f"🔹 `{c}`<br>{render_candidate_devanagari(c, words)}")
    return "<br><br>".join(parts)


def main():
    entries = load_lsk_battery()

    sp = load_multi_candidate("sanskrit_parser_lsk_results.json", "sanskrit_parser_result")
    sam = load_multi_candidate("samsaadhanii_lsk_results.json", "samsaadhanii_result")
    her = load_single_candidate("heritage_lsk_results.json", "heritage_result")
    vid = load_single_candidate("vidyut_lsk_results.json", "vidyut_result")
    pan = load_single_candidate("panini_engine_lsk_results.json", "panini_engine_result")

    lines = []
    # Engine column order matches Table 2/3's ENGINE_KEYS order (build_recall_comparisons.py)
    # so both tables list engines identically, per the author's explicit request.
    header = (
        "| ID | Pre-Sandhi Input | Expected Gold | Samsaadhanii | `sanskrit_parser` "
        "| Sanskrit Heritage | LUT-based | Panini Engine |"
    )
    lines.append(header)
    lines.append("| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |")

    for e in entries:
        rid = e["id"]
        words = e["pre_sandhi"]
        gold = e["post_sandhi"]

        pre_sandhi_col = " + ".join(f"`{w}`<br>{to_dev(w)}" for w in words)
        gold_col = f"`{gold}`<br>{to_dev(gold)}"

        sp_cell = render_cell(sp.get(rid, []), gold, words)
        sam_cell = render_cell(sam.get(rid, []), gold, words)
        her_cell = render_cell(her.get(rid, []), gold, words)
        vid_cell = render_cell(vid.get(rid, []), gold, words)
        pan_cell = render_cell(pan.get(rid, []), gold, words)

        lines.append(
            f"| {rid} | {pre_sandhi_col} | {gold_col} | {sam_cell} | {sp_cell} "
            f"| {her_cell} | {vid_cell} | {pan_cell} |"
        )

    report = "\n".join(lines)

    out_path = Path(__file__).resolve().parents[1] / "output" / "lsk_full_results.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(report + "\n", encoding="utf-8")

    print(f"Rendered {len(entries)} rows to {out_path}")


if __name__ == "__main__":
    main()
