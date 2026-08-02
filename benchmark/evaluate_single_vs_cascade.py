import json
import sys
import itertools
from pathlib import Path

# Add src to python path so we can import sandhi_joiner
src_path = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(src_path))

from sandhi_joiner.joiner import join_sentence, join_padas_traced
from sandhi_joiner.transliterate import transliterate, Script
from indic_transliteration import sanscript
from sanskrit_parser.parser.sandhi_analyzer import LexicalSandhiAnalyzer
from sanskrit_parser.base.sanskrit_base import SanskritObject
import sandhi
from heritage import HeritagePlatform

# Global normalizer
def _normalize(s: str) -> str:
    return s.replace(" ", "").replace("'", "").strip()

# ----------------- Initialize Engines -----------------
try:
    _sp_analyzer = LexicalSandhiAnalyzer()
except Exception:
    _sp_analyzer = None

_samsaadhanii = sandhi.Sandhi()
import os
heritage_dir = os.environ.get(
    "HERITAGE_PLATFORM_DIR",
    str(Path(__file__).resolve().parents[3] / "heritage-local" / "Heritage_Platform")
)
_heritage = HeritagePlatform(method="shell", base_dir=heritage_dir)

# ----------------- Safe Vidyut Loader & Joiner -----------------
def safe_load_vidyut_rules(path: Path) -> list:
    if not path.exists():
        print(f"Warning: Vidyut rules not found at {path}")
        return []
    rules = []
    with open(path, "r", encoding="utf-8") as f:
        # Skips header cleanly, handles empty/corrupted segments safely
        for line in itertools.islice(f, 1, None):
            line = line.strip()
            if not line: 
                continue
            parts = line.split(',')
            if len(parts) >= 3:
                # Ensure spacing variants don't poison string indices
                first, second, result = [_normalize(p) for p in parts[:3]]
                rules.append((first, second, result))
    # Sorts descending by combined match length to optimize prefix/suffix specificity
    return sorted(rules, key=lambda r: -(len(r[0]) + len(r[1])))

vidyut_rules_path = Path(__file__).resolve().parent.parent / "scratch" / "vidyut_data" / "sandhi" / "rules.csv"
vidyut_rules = safe_load_vidyut_rules(vidyut_rules_path)

def vidyut_join_padas(word1: str, word2: str) -> str:
    for first, second, result in vidyut_rules:
        matches_first = word1.endswith(first) if first else True
        matches_second = word2.startswith(second) if second else True
        if matches_first and matches_second:
            w1_stem = word1[:-len(first)] if first else word1
            w2_stem = word2[len(second):] if second else word2
            return w1_stem + result + w2_stem
    return word1 + word2

def vidyut_join(words: list[str]) -> str:
    if not words: return ""
    res = words[0]
    for w in words[1:]:
        res = vidyut_join_padas(res, w)
    return res

# ----------------- Samsaadhanii -----------------
def clean_samsaadhanii_slp1(text: str) -> str:
    text = text.replace("><k", "Zk").replace("><K", "ZK")
    text = text.replace("><p", "Vp").replace("><P", "VP")
    return text

def get_samsaadhanii_variants_padas(w1_slp: str, w2_slp: str) -> set[str]:
    w1 = transliterate(w1_slp, Script.SLP1, Script.DEVANAGARI)
    w2 = transliterate(w2_slp, Script.SLP1, Script.DEVANAGARI)
    try:
        res = _samsaadhanii.sandhi(w1, w2)
        variants = set()
        if res:
            for opt in res:
                slp_opt = transliterate(opt[0], Script.DEVANAGARI, Script.SLP1)
                variants.add(clean_samsaadhanii_slp1(slp_opt))
        return variants if variants else {w1_slp + w2_slp}
    except Exception:
        return {w1_slp + w2_slp}

def samsaadhanii_join(words: list[str]) -> set[str]:
    if not words: return set()
    candidates = {words[0]}
    for w in words[1:]:
        next_candidates = set()
        for c in candidates:
            try:
                next_candidates.update(get_samsaadhanii_variants_padas(c, w))
            except Exception:
                next_candidates.add(c + w)
        if len(next_candidates) > 20:
            next_candidates = set(sorted(next_candidates)[:20])
        candidates = next_candidates
    return candidates

# ----------------- sanskrit_parser -----------------
def sp_join_padas(w1_slp: str, w2_slp: str) -> set[str]:
    if not _sp_analyzer:
        return {w1_slp + w2_slp}
    try:
        w1 = SanskritObject(w1_slp, encoding=sanscript.SLP1, unicode_encoding="utf-8", strict_io=False, replace_ending_visarga=None)
        w2 = SanskritObject(w2_slp, encoding=sanscript.SLP1, unicode_encoding="utf-8", strict_io=False, replace_ending_visarga=None)
        joins = _sp_analyzer.sandhi.join(w1, w2)
        return set(joins) if joins else {w1_slp + w2_slp}
    except Exception:
        return {w1_slp + w2_slp}

def sp_join(words: list[str]) -> set[str]:
    if not words: return set()
    candidates = {words[0]}
    for w in words[1:]:
        next_candidates = set()
        for c in candidates:
            next_candidates.update(sp_join_padas(c, w))
        if len(next_candidates) > 20:
            next_candidates = set(sorted(next_candidates)[:20])
        candidates = next_candidates
    return candidates

# ----------------- Sanskrit Heritage -----------------
def heritage_join_padas(w1_slp: str, w2_slp: str) -> str:
    w1 = transliterate(w1_slp, Script.SLP1, Script.DEVANAGARI)
    w2 = transliterate(w2_slp, Script.SLP1, Script.DEVANAGARI)
    try:
        res = _heritage.sandhi(w1, w2, mode="external")
        if res:
            return transliterate(res, Script.DEVANAGARI, Script.SLP1)
    except Exception:
        pass
    return w1_slp + w2_slp

def heritage_join(words: list[str]) -> str:
    if not words: return ""
    res = words[0]
    for w in words[1:]:
        res = heritage_join_padas(res, w)
    return res

# ----------------- Ours Multi -----------------
def our_multi_join(words: list[str]) -> set[str]:
    variants = set()
    for pv, wa, yv, pr in itertools.product([True, False], repeat=4):
        res = join_sentence(words, preserve_visarga_before_sibilant=pv, write_avagraha=wa, apply_yv_lopa=yv, apply_pragrhya=pr)
        variants.add(res)
    return variants

# ----------------- Benchmark Tracker -----------------
class BenchmarkTracker:
    def __init__(self):
        self.categories = ["single_rule", "cascade", "no_sandhi"]
        self.engines = ['our_multi', 'our_det', 'samsaadhanii', 'heritage', 'vidyut', 'sp']
        self.data = {c: {e: {"ok": 0, "total": 0} for e in self.engines} for c in self.categories}

    def increment(self, cat: str, engine: str, is_correct: bool):
        self.data[cat][engine]["total"] += 1
        if is_correct:
            self.data[cat][engine]["ok"] += 1

def main():
    datasets_dir = Path(__file__).resolve().parent / "datasets"
    datasets = [
        'real_corpus_aitareya_n2_dedup.jsonl',
        'real_corpus_hitopadesha_n2_dedup.jsonl',
        'real_corpus_caraka_n2_dedup.jsonl',
        'real_corpus_bhagavata_n2_dedup.jsonl'
    ]
    
    sentences = []
    for name in datasets:
        path = datasets_dir / name
        if not path.exists():
            continue
        with open(path, 'r', encoding='utf-8') as f:
            for line in f:
                if not line.strip(): continue
                entry = json.loads(line)
                sentences.append({
                    'entry': entry,
                    'golds': set(entry['X_string_alternatives'])
                })

    n_multi_gold = sum(1 for s in sentences if len(s['golds']) > 1)
    print(f"Loaded {len(sentences)} unique word pairs from pre-deduplicated real corpora "
          f"({n_multi_gold} pairs have >1 attested gold target).")
    
    tracker = BenchmarkTracker()
    
    # Track the sentences categorized
    single_rule_sentences = []
    cascade_sentences = []
    no_sandhi_sentences = []
    
    for item in sentences:
        entry = item['entry']
        words = entry['original_sequence']
        flags = entry.get('flag_variant', {})
        wa = flags.get("write_avagraha", True)
        pv = flags.get("preserve_visarga_before_sibilant", False)
        yv = flags.get("apply_yv_lopa", False)
        pg = flags.get("apply_pragrhya", True)

        _, sutra = join_padas_traced(
            words[0], words[1],
            write_avagraha=wa,
            preserve_visarga_before_sibilant=pv,
            apply_yv_lopa=yv,
            apply_pragrhya=pg
        )

        if sutra is None:
            cat = "no_sandhi"
            no_sandhi_sentences.append(entry)
        else:
            is_cascade = "+" in sutra or "chain" in sutra
            cat = "cascade" if is_cascade else "single_rule"
            if is_cascade:
                cascade_sentences.append(entry)
            else:
                single_rule_sentences.append(entry)

        gold_set = {_normalize(g) for g in item['golds']}

        # 1. Ours Multi
        our_m_vars = {_normalize(v) for v in our_multi_join(words)}
        tracker.increment(cat, 'our_multi', bool(our_m_vars & gold_set))

        # 2. Ours Det
        our_det_res = _normalize(join_sentence(words))
        tracker.increment(cat, 'our_det', our_det_res in gold_set)

        # 3. Samsaadhanii
        sam_vars = {_normalize(v) for v in samsaadhanii_join(words)}
        tracker.increment(cat, 'samsaadhanii', bool(sam_vars & gold_set))

        # 4. Heritage
        her_res = _normalize(heritage_join(words))
        tracker.increment(cat, 'heritage', her_res in gold_set)

        # 5. Vidyut
        vid_res = _normalize(vidyut_join_padas(words[0], words[1]))
        tracker.increment(cat, 'vidyut', vid_res in gold_set)

        # 6. SP
        sp_vars = {_normalize(v) for v in sp_join(words)}
        tracker.increment(cat, 'sp', bool(sp_vars & gold_set))

    # Prepare markdown results
    output_lines = []
    output_lines.append("=======================================================")
    output_lines.append("Comparative Accuracy by Join Type (Length-2 Sentences)")
    output_lines.append("=======================================================")
    output_lines.append(f"| Engine | Single-Rule (n={len(single_rule_sentences)}) | Cascading (n={len(cascade_sentences)}) | No-Sandhi (n={len(no_sandhi_sentences)}) |")
    output_lines.append("| :--- | :---: | :---: | :---: |")
    
    for eng in tracker.engines:
        s_ok = tracker.data['single_rule'][eng]['ok']
        s_tot = tracker.data['single_rule'][eng]['total']
        s_acc = s_ok / s_tot * 100 if s_tot > 0 else 0
        
        c_ok = tracker.data['cascade'][eng]['ok']
        c_tot = tracker.data['cascade'][eng]['total']
        c_acc = c_ok / c_tot * 100 if c_tot > 0 else 0
        
        n_ok = tracker.data['no_sandhi'][eng]['ok']
        n_tot = tracker.data['no_sandhi'][eng]['total']
        n_acc = n_ok / n_tot * 100 if n_tot > 0 else 0
        
        output_lines.append(f"| {eng:<12} | {s_acc:.1f}% ({s_ok}/{s_tot}) | {c_acc:.1f}% ({c_ok}/{c_tot}) | {n_acc:.1f}% ({n_ok}/{n_tot}) |")
        
    report = "\n".join(output_lines)
    print(report)
    
    # Save the output results to the project directory
    results_path = Path(__file__).resolve().parent / "single_vs_cascade_results.txt"
    with open(results_path, "w", encoding="utf-8") as f:
        f.write(report)
    print(f"\nSaved benchmark results to {results_path}")

if __name__ == "__main__":
    main()
