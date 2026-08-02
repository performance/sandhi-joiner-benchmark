"""
Assembles Table 2 ("Cross-Benchmark Recall Comparison") and Table 3
("Comparative recall by boundary type") from manuscript_v15.md Sections 5.4/5.5,
by combining:

  - benchmark/single_vs_cascade_results.txt         (Samsaadhanii, sanskrit_parser,
                                                       Heritage, Vidyut -- all three
                                                       boundary types + real-corpus sum)
  - benchmark/ashtadhyayi_corpus_results.txt         (same four engines, External/
                                                       Internal/Overall Ashtadhyayi)
  - release/output/panini_realcorpus_boundary.txt    (Panini -- real-corpus, via the
                                                       reconstruction script)
  - release/output/lsk_recall_summary.md             (LSK Battery column -- see caveat
                                                       below)

Caveat carried over from build_lsk_recall_summary.py: the manuscript's Table 2 LSK
column does not always equal Table 1's recall summary for the same engine (e.g.
Samsaadhanii 90.0%/72 in Table 2 vs 92.5%/74 in Table 1). This script reports the
Table 1 cache numbers with that discrepancy flagged; it does not silently paper over
it. See REPRODUCE.md, "Known gaps and discrepancies".

Panini Engine has no LSK cache reproducing the paper's 82.5% (see
build_lsk_recall_summary.py) and is not evaluated on the Ashtadhyayi corpus at all
(the paper reports "--" for both Ashtadhyayi columns) -- this script reproduces that
"--" faithfully rather than inventing a number.
"""
import re
from pathlib import Path

RELEASE_DIR = Path(__file__).resolve().parents[1]
BENCHMARK_DIR = RELEASE_DIR.parent / "benchmark"

SINGLE_VS_CASCADE = BENCHMARK_DIR / "single_vs_cascade_results.txt"
ASHTADHYAYI = BENCHMARK_DIR / "ashtadhyayi_corpus_results.txt"
PANINI_BOUNDARY = RELEASE_DIR / "output" / "panini_realcorpus_boundary.txt"
LSK_SUMMARY = RELEASE_DIR / "output" / "lsk_recall_summary.md"

# engine key -> lookup name (matches lsk_recall_summary.md / LSK cache keys)
ENGINE_KEYS = {
    "samsaadhanii": "Samsaadhanii",
    "sp": "sanskrit_parser",
    "heritage": "Sanskrit Heritage",
    "vidyut": "LUT-based",
}
# lookup name -> markdown display form (manuscript backtick-quotes `sanskrit_parser`
# as a library name everywhere it appears, but not the other engine names)
DISPLAY_NAME = {
    "sanskrit_parser": "`sanskrit_parser`",
}
PANINI_ENGINE = "Panini Engine"

# Column labels for Table 2 (order matters: this is the row order once
# transposed to engines-as-columns).
COL_LSK = "LSK Battery (n=80)"
COL_REAL_CORPUS = "Real-Corpus (n=239)"
COL_ASHT_EXT = "Aṣṭādhyāyī External (n=132)"
COL_ASHT_INT = "Aṣṭādhyāyī Internal (n=150)"
COL_ASHT_OVERALL = "Aṣṭādhyāyī Overall (n=282)"
TABLE2_ROW_LABELS = [COL_LSK, COL_REAL_CORPUS, COL_ASHT_EXT, COL_ASHT_INT, COL_ASHT_OVERALL]

# Column labels for Table 3 (same role, for boundary type).
COL_SINGLE_RULE = "Single-Rule (n=110)"
COL_CASCADING = "Cascading (n=61)"
COL_NO_SANDHI = "No-Sandhi (n=68)"
TABLE3_ROW_LABELS = [COL_SINGLE_RULE, COL_CASCADING, COL_NO_SANDHI]


def display(name: str) -> str:
    return DISPLAY_NAME.get(name, name)


def parse_single_vs_cascade():
    """Returns {engine_key: (single_ok, single_n, cascade_ok, cascade_n, nosandhi_ok, nosandhi_n)}"""
    text = SINGLE_VS_CASCADE.read_text(encoding="utf-8")
    out = {}
    pat = re.compile(
        r"\|\s*(\w+)\s*\|\s*[\d.]+%\s*\((\d+)/(\d+)\)\s*\|\s*[\d.]+%\s*\((\d+)/(\d+)\)\s*\|\s*[\d.]+%\s*\((\d+)/(\d+)\)\s*\|"
    )
    for line in text.splitlines():
        m = pat.match(line.strip())
        if not m:
            continue
        key = m.group(1)
        if key not in ENGINE_KEYS:
            continue
        out[key] = tuple(int(g) for g in m.groups()[1:])
    return out


def parse_ashtadhyayi():
    """Returns {engine_key: (ext_ok, ext_n, int_ok, int_n, overall_ok, overall_n)}"""
    text = ASHTADHYAYI.read_text(encoding="utf-8")
    ext, intl = {}, {}
    for line in text.splitlines():
        m = re.match(r"\|\s*rule_based_external\s*\|\s*(\w+)\s*\|\s*(\d+)/(\d+)\s*\|", line.strip())
        if m:
            ext[m.group(1)] = (int(m.group(2)), int(m.group(3)))
        m = re.match(r"\|\s*rule_based_internal\s*\|\s*(\w+)\s*\|\s*(\d+)/(\d+)\s*\|", line.strip())
        if m:
            intl[m.group(1)] = (int(m.group(2)), int(m.group(3)))
    out = {}
    for key in ("samsaadhanii", "sp", "heritage", "vidyut"):
        eo, en = ext.get(key, (0, 0))
        io, i_n = intl.get(key, (0, 0))
        out[key] = (eo, en, io, i_n, eo + io, en + i_n)
    return out


def parse_panini_boundary():
    if not PANINI_BOUNDARY.exists():
        return None
    text = PANINI_BOUNDARY.read_text(encoding="utf-8")
    result = {}
    for line in text.splitlines():
        m = re.match(r"(Single-Rule|Cascading|No-Sandhi|Overall)\s*\(n=(\d+)\):\s*(\d+)/(\d+)", line.strip())
        if m:
            result[m.group(1)] = (int(m.group(3)), int(m.group(4)))
    return result


def parse_lsk_summary():
    if not LSK_SUMMARY.exists():
        return {}
    text = LSK_SUMMARY.read_text(encoding="utf-8")
    out = {}
    for line in text.splitlines():
        m = re.match(r"\|\s*([\w /'`-]+?)\s*\|\s*([\d.]+%\s*\(\d+/\d+\)|STALE.*)\s*\|", line.strip())
        if m:
            out[m.group(1).strip()] = m.group(2).strip()
    return out


def pct(ok, n):
    return f"{ok/n*100:.1f}% ({ok}/{n})" if n else "—"


def collect():
    """Gathers all four parsed sources -- shared by this script's markdown
    renderer and build_recall_comparisons_tex.py's LaTeX renderer, so both
    read the same numbers through the same parsing code."""
    return {
        "svc": parse_single_vs_cascade(),
        "asht": parse_ashtadhyayi(),
        "panini": parse_panini_boundary(),
        "lsk": parse_lsk_summary(),
    }


def table2_rows(data):
    """Returns [(benchmark_label, {engine_display_name: value_str})], one row
    per benchmark, one column per engine -- engines as columns, matching
    Table 1's orientation, per the author's explicit request that both
    tables list engines the same way."""
    svc, asht, panini, lsk = data["svc"], data["asht"], data["panini"], data["lsk"]
    per_engine = {}
    for key, name in ENGINE_KEYS.items():
        s_ok, s_n, c_ok, c_n, ns_ok, ns_n = svc[key]
        rc_ok, rc_n = s_ok + c_ok + ns_ok, s_n + c_n + ns_n
        eo, en, io, i_n, oo, o_n = asht[key]
        per_engine[name] = {
            COL_LSK: lsk.get(name, "n/a"),
            COL_REAL_CORPUS: pct(rc_ok, rc_n),
            COL_ASHT_EXT: pct(eo, en),
            COL_ASHT_INT: pct(io, i_n),
            COL_ASHT_OVERALL: pct(oo, o_n),
        }
    if panini:
        p_lsk = lsk.get(PANINI_ENGINE, "n/a")
        p_ok, p_n = panini["Overall"]
        per_engine[PANINI_ENGINE] = {
            COL_LSK: p_lsk,
            COL_REAL_CORPUS: pct(p_ok, p_n),
            COL_ASHT_EXT: "n/a",
            COL_ASHT_INT: "n/a",
            COL_ASHT_OVERALL: "n/a",
        }
    return [(b, {engine: per_engine[engine][b] for engine in per_engine}) for b in TABLE2_ROW_LABELS]


def table3_rows(data):
    """Same engines-as-columns orientation as table2_rows(), for boundary type."""
    svc, panini = data["svc"], data["panini"]
    per_engine = {}
    for key, name in ENGINE_KEYS.items():
        s_ok, s_n, c_ok, c_n, ns_ok, ns_n = svc[key]
        per_engine[name] = {
            COL_SINGLE_RULE: pct(s_ok, s_n),
            COL_CASCADING: pct(c_ok, c_n),
            COL_NO_SANDHI: pct(ns_ok, ns_n),
        }
    if panini:
        s_ok, s_n = panini["Single-Rule"]
        c_ok, c_n = panini["Cascading"]
        ns_ok, ns_n = panini["No-Sandhi"]
        per_engine[PANINI_ENGINE] = {
            COL_SINGLE_RULE: pct(s_ok, s_n),
            COL_CASCADING: pct(c_ok, c_n),
            COL_NO_SANDHI: pct(ns_ok, ns_n),
        }
    return [(c, {engine: per_engine[engine][c] for engine in per_engine}) for c in TABLE3_ROW_LABELS]


def engine_header_names(data):
    """Ordered list of engine display names for column headers -- ENGINE_KEYS
    order plus Panini Engine appended, matching Table 1's column order."""
    names = [name for _key, name in ENGINE_KEYS.items()]
    if data["panini"]:
        names.append(PANINI_ENGINE)
    return names


def main():
    data = collect()
    engines = engine_header_names(data)

    lines = []
    lines.append("## Table 2: Cross-Benchmark Recall Comparison (reconstructed)\n")
    lines.append("| Benchmark | " + " | ".join(f"{display(e)}" for e in engines) + " |")
    lines.append("| :--- | " + " | ".join(":---:" for _ in engines) + " |")
    for label, row in table2_rows(data):
        lines.append(f"| {label} | " + " | ".join(row[e] for e in engines) + " |")
    lines.append("")

    lines.append("## Table 3: Comparative recall by boundary type (reconstructed)\n")
    lines.append("| Boundary Type | " + " | ".join(f"{display(e)}" for e in engines) + " |")
    lines.append("| :--- | " + " | ".join(":---:" for _ in engines) + " |")
    for label, row in table3_rows(data):
        lines.append(f"| {label} | " + " | ".join(row[e] for e in engines) + " |")

    report = "\n".join(lines)
    print(report)

    out_path = RELEASE_DIR / "output" / "recall_comparisons.md"
    out_path.write_text(report + "\n", encoding="utf-8")
    print(f"\nSaved to {out_path}")


if __name__ == "__main__":
    main()
