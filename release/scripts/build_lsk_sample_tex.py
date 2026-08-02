"""
Selects a small, illustrative subset of the 80-row LSK gold battery and
renders it as LaTeX into paper/submission/lsk_sample.tex (the
compiled PDF's Table 3), \\input by main.tex. The full 80-row table is too long for
the paper body (see the conversation this was written for) and stays
available in full via release/output/lsk_full_results.md and the release/
datasets.

Selection is a mechanical rule over the same per-engine caches
build_lsk_full_results.py already loads, not a hand-picked list of row IDs -- this
project has repeatedly found hand-enumerated lists silently drift from the
live data (see build_sutra_distribution.py's self-test, which caught a
manual rule-count undercount), so row selection here works the same way:
recomputed from source every run, with one narrow, documented exception
(LSK022/LSK074, the deliberately-duplicated avagraha pair -- see manuscript
Section 5.1, not a cherry-pick but the battery's own designed structure).

Categories selected, in this order, skipping any row already claimed by an
earlier category:
  1. Baseline: first single-rule boundary where all five engines agree.
  2. LSK022 + LSK074: the designed avagraha-convention duplicate pair.
  3. Cascade-divergence: first cascading boundary where a single-output
     engine (Heritage/LUT-based/Panini Engine) fails but a multi-candidate
     engine (Samsaadhanii/sanskrit_parser) succeeds.
  4. No-sandhi: first no-sandhi boundary with at least one engine failure,
     falling back to the first no-sandhi boundary at all if every one is
     unanimous (the LSK battery has only one no-sandhi item total).
  5. Single-engine-success: first boundary exactly one engine gets right.

Boundary classification (single-rule / cascade / no-sandhi) uses
join_padas_traced with the same default flag set build_sutra_distribution.py
uses for its LSK/real-corpus classification (write_avagraha=True,
preserve_visarga_before_sibilant=False, apply_yv_lopa=False,
apply_pragrhya=True), for consistency with how the rest of this paper
categorizes boundaries.
"""
import json
import sys
from pathlib import Path

RELEASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(RELEASE_DIR))
import build_lsk_full_results as t1  # noqa: E402

JOINER_ROOT = RELEASE_DIR.parents[1]
sys.path.insert(0, str(JOINER_ROOT / "src"))
from sandhi_joiner.joiner import join_padas_traced  # noqa: E402

OUT_PATH = RELEASE_DIR.parents[1] / "paper" / "submission" / "lsk_sample.tex"

# Order matches Table 2/3's ENGINE_KEYS order (build_recall_comparisons.py) so
# both tables list engines identically, per the author's explicit request.
ENGINE_ORDER = [
    ("sam", "Samsaadhanii", "multi"),
    ("sp", "sanskrit_parser", "multi"),
    ("her", "Sanskrit Heritage", "single"),
    ("vid", "LUT-based", "single"),
    ("pan", "Panini Engine", "single"),
]

FIXED_FLAGS = {
    "write_avagraha": True,
    "preserve_visarga_before_sibilant": False,
    "apply_yv_lopa": False,
    "apply_pragrhya": True,
}

ENGINE_FILES = {
    "sp": "sanskrit_parser_lsk_results.json",
    "sam": "samsaadhanii_lsk_results.json",
    "her": "heritage_lsk_results.json",
    "vid": "vidyut_lsk_results.json",
    "pan": "panini_engine_lsk_results.json",
}


def classify_boundary(words: list[str]) -> str:
    if len(words) != 2:
        return "no_boundary"
    _joined, sutra = join_padas_traced(words[0], words[1], **FIXED_FLAGS)
    if sutra is None:
        return "no_sandhi"
    if "+" in sutra or "chain" in sutra:
        return "cascade"
    return "single_rule"


def load_matches():
    """Returns {engine_key: {id: bool}} for all five engines."""
    out = {}
    for key, fname in ENGINE_FILES.items():
        path = t1.BENCHMARK_DIR / fname
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        out[key] = {r["id"]: bool(r["match"]) for r in data}
    return out


def all_match(rid, matches):
    return all(matches[k][rid] for k, _, _ in ENGINE_ORDER)


def count_match(rid, matches):
    return sum(1 for k, _, _ in ENGINE_ORDER if matches[k][rid])


def pick_first(entries, classified, used, category, predicate):
    for e in entries:
        rid = e["id"]
        if rid in used or classified[rid] != category:
            continue
        if predicate(rid):
            return rid
    return None


def select_baseline(entries, classified, used, matches):
    return pick_first(entries, classified, used, "single_rule", lambda rid: all_match(rid, matches))


def select_avagraha_pair(by_id, used):
    return [rid for rid in ("LSK022", "LSK074") if rid in by_id and rid not in used]


def select_cascade_divergence(entries, classified, used, matches):
    def predicate(rid):
        single_fails = any(not matches[k][rid] for k, _, kind in ENGINE_ORDER if kind == "single")
        multi_succeeds = any(matches[k][rid] for k, _, kind in ENGINE_ORDER if kind == "multi")
        return single_fails and multi_succeeds

    return pick_first(entries, classified, used, "cascade", predicate)


def select_no_sandhi(entries, classified, used, matches):
    """Prefers a no-sandhi boundary with at least one engine failure; falls
    back to the first no-sandhi boundary at all if every one is unanimous
    (the LSK battery has only one no-sandhi item total, per Section 5.2.3,
    so this fallback is expected to fire in practice -- itself a finding
    worth the table showing, not a bug to work around)."""
    with_failure = pick_first(entries, classified, used, "no_sandhi", lambda rid: not all_match(rid, matches))
    if with_failure is not None:
        return with_failure
    return pick_first(entries, classified, used, "no_sandhi", lambda rid: True)


def select_single_engine_success(entries, used, matches):
    for e in entries:
        rid = e["id"]
        if rid not in used and count_match(rid, matches) == 1:
            return rid
    return None


def select_rows(entries, matches):
    by_id = {e["id"]: e for e in entries}
    classified = {e["id"]: classify_boundary(e["pre_sandhi"]) for e in entries}
    used: set[str] = set()
    selected: list[tuple[str, str]] = []

    def take(rid, label):
        if rid is None:
            return
        selected.append((rid, label))
        used.add(rid)

    take(select_baseline(entries, classified, used, matches), "All five agree (single-rule boundary)")
    for rid in select_avagraha_pair(by_id, used):
        take(rid, "Designed avagraha-convention duplicate")
    take(select_cascade_divergence(entries, classified, used, matches), "Cascade: single-output engine fails")
    take(select_no_sandhi(entries, classified, used, matches), "No-sandhi boundary")
    take(select_single_engine_success(entries, used, matches), "Only one engine succeeds")

    return [(by_id[rid], label) for rid, label in selected]


def tex_escape_underscore(s: str) -> str:
    return s.replace("_", r"\_")


def skt(devanagari: str) -> str:
    """Wraps Devanagari text in the template's \\skt{} font-switching macro
    (see main.tex's preamble) so xelatex renders it in Sanskrit 2003
    instead of the Latin body font."""
    return f"\\skt{{{devanagari}}}"


def render_row(entry, label, matches):
    rid = entry["id"]
    words = entry["pre_sandhi"]
    gold = entry["post_sandhi"]
    pre_tex = " + ".join(f"\\texttt{{{w}}} {skt(t1.to_dev(w))}" for w in words)
    gold_tex = f"\\texttt{{{gold}}} {skt(t1.to_dev(gold))}"
    marks = [r"\checkmark" if matches[key][rid] else r"$\times$" for key, _name, _kind in ENGINE_ORDER]
    return (
        f"{rid} & {pre_tex} & {gold_tex} & " + " & ".join(marks) + r" \\"
        f"\n\\multicolumn{{8}}{{|l|}}{{\\footnotesize\\textit{{{label}}}}} \\\\"
    )


def main():
    entries = t1.load_lsk_battery()
    matches = load_matches()
    selected = select_rows(entries, matches)

    header_engines = " & ".join(
        f"\\bf {tex_escape_underscore(name)}" for _k, name, _kind in ENGINE_ORDER
    )
    rows_tex = "\n\\hline\n".join(render_row(e, label, matches) for e, label in selected)

    content = (
        "% Generated by release/scripts/build_lsk_sample_tex.py -- do "
        "not hand-edit.\n% Row selection is mechanical (see that script's "
        "module docstring); do not add/remove rows here directly.\n\n"
        "\\begin{table}[h]\n"
        "\\centering\n"
        "\\footnotesize\n"
        "\\resizebox{\\linewidth}{!}{%\n"
        "\\begin{tabular}{|l|l|l|c|c|c|c|c|}\n"
        "\\hline\n"
        f"\\bf ID & \\bf Pre-Sandhi & \\bf Gold & {header_engines} \\\\\n"
        "\\hline\n"
        + rows_tex + "\n"
        "\\hline\n"
        "\\end{tabular}%\n"
        "}\n"
        "\\caption{Representative outcomes from the 80-item LSK gold battery "
        "(full table: \\texttt{release/output/lsk\\_full\\_results.md} in the "
        "released reproduction package).}\n"
        "\\label{tab:lsk-sample}\n"
        "\\end{table}\n"
    )
    OUT_PATH.write_text(content, encoding="utf-8")
    print(f"Selected {len(selected)} rows: {[e['id'] for e, _ in selected]}")
    print(f"Wrote {OUT_PATH}")


if __name__ == "__main__":
    main()
