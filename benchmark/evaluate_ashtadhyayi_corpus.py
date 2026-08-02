import json
import logging
import itertools
from pathlib import Path
import sys

# Disable all logging globally
logging.disable(logging.CRITICAL)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.sandhi_joiner.joiner import join_sentence
from src.sandhi_joiner.transliterate import transliterate, Script
from sanskrit_parser.parser.sandhi_analyzer import LexicalSandhiAnalyzer
from sanskrit_parser.base.sanskrit_base import SanskritObject
import sandhi
from heritage import HeritagePlatform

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

# ----------------- Load Vidyut rules.csv -----------------
vidyut_rules = []
rules_path = Path(__file__).parent.parent / "scratch" / "vidyut_data" / "sandhi" / "rules.csv"
if rules_path.exists():
    with open(rules_path, "r", encoding="utf-8") as f:
        lines = f.readlines()
        for line in lines[1:]:
            if not line.strip(): continue
            parts = line.strip().split(',')
            if len(parts) == 3:
                first, second, result = parts.copy()
                first = first.replace(" ", "")
                second = second.replace(" ", "")
                result = result.replace(" ", "")
                vidyut_rules.append((first, second, result))
    vidyut_rules.sort(key=lambda r: -(len(r[0]) + len(r[1])))

def vidyut_join_padas(word1: str, word2: str) -> str:
    for first, second, result in vidyut_rules:
        if word1.endswith(first) and word2.startswith(second):
            w1_stem = word1[:-len(first)] if len(first) > 0 else word1
            w2_stem = word2[len(second):] if len(second) > 0 else word2
            return w1_stem + result + w2_stem
    return word1 + word2

def vidyut_join(words: list[str]) -> str:
    if not words: return ""
    res = words[0]
    for w in words[1:]:
        res = vidyut_join_padas(res, w)
    return res

# ----------------- Normalization -----------------
def _normalize(s: str) -> str:
    return s.replace(" ", "").replace("'", "").replace("`", "")

# ----------------- Samsaadhanii Cleaning -----------------
def clean_samsaadhanii_slp1(text: str) -> str:
    text = text.replace("><k", "Zk").replace("><K", "ZK")
    text = text.replace("><p", "Vp").replace("><P", "VP")
    return text

def get_samsaadhanii_variants_padas(w1_slp: str, w2_slp: str) -> set[str]:
    w1 = transliterate(w1_slp, Script.SLP1, Script.DEVANAGARI)
    w2 = transliterate(w2_slp, Script.SLP1, Script.DEVANAGARI)
    res = _samsaadhanii.sandhi(w1, w2)
    variants = set()
    if res:
        for opt in res:
            slp_opt = transliterate(opt[0], Script.DEVANAGARI, Script.SLP1)
            variants.add(clean_samsaadhanii_slp1(slp_opt))
    return variants if variants else {w1_slp + w2_slp}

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
        w1 = SanskritObject(w1_slp, strict_io=False, replace_ending_visarga=None)
        w2 = SanskritObject(w2_slp, strict_io=False, replace_ending_visarga=None)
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

# ----------------- Ours Multi-Variant -----------------
def our_multi_join(words: list[str]) -> set[str]:
    variants = set()
    for pv, wa, yv, pr in itertools.product([True, False], repeat=4):
        res = join_sentence(words, preserve_visarga_before_sibilant=pv, write_avagraha=wa, apply_yv_lopa=yv, apply_pragrhya=pr)
        variants.add(res)
    return variants

def main():
    corpus_path = Path(__file__).resolve().parent / "datasets" / "ashtadhyayi_sandhi_corpus.jsonl"
    
    if not corpus_path.exists():
        print(f"Error: Ashtadhyayi corpus not found at {corpus_path}")
        sys.exit(1)
        
    print(f"\n==========================================")
    print(f"Evaluating Aṣṭādhyāyī Sandhi Corpus ({corpus_path.name})...")
    print(f"==========================================")
    
    # Store stats per type (internal / external)
    stats = {}
    
    with open(corpus_path, 'r', encoding='utf-8') as f:
        for idx, line in enumerate(f):
            if not line.strip(): continue
            entry = json.loads(line)
            words = entry['pre_sandhi']
            gold = _normalize(entry['post_sandhi'])
            category = entry['type']  # rule_based_internal or rule_based_external
            
            if category not in stats:
                stats[category] = {
                    'our_multi': {'ok': 0, 'total': 0},
                    'our_det': {'ok': 0, 'total': 0},
                    'sp': {'ok': 0, 'total': 0},
                    'samsaadhanii': {'ok': 0, 'total': 0},
                    'heritage': {'ok': 0, 'total': 0},
                    'vidyut': {'ok': 0, 'total': 0}
                }
                
            for engine in stats[category]:
                stats[category][engine]['total'] += 1
                
            # 1. Ours Multi-Variant
            our_m_vars = {_normalize(v) for v in our_multi_join(words)}
            if gold in our_m_vars:
                stats[category]['our_multi']['ok'] += 1
                
            # 2. Ours Deterministic
            our_d_res = _normalize(join_sentence(words))
            if our_d_res == gold:
                stats[category]['our_det']['ok'] += 1
                
            # 3. sanskrit_parser
            sp_vars = {_normalize(v) for v in sp_join(words)}
            if gold in sp_vars:
                stats[category]['sp']['ok'] += 1
                
            # 4. Samsaadhanii
            sam_vars = {_normalize(v) for v in samsaadhanii_join(words)}
            if gold in sam_vars:
                stats[category]['samsaadhanii']['ok'] += 1
                
            # 5. Sanskrit Heritage
            her_res = _normalize(heritage_join(words))
            if her_res == gold:
                stats[category]['heritage']['ok'] += 1
                
            # 6. Vidyut
            vid_res = _normalize(vidyut_join(words))
            if vid_res == gold:
                stats[category]['vidyut']['ok'] += 1
                
    # Print results
    print("\nEvaluation Results on Aṣṭādhyāyī Sandhi Corpus:")
    print("| Category | Engine | Correct/Total | Accuracy |")
    print("|---|---|---|---|")
    
    for cat in sorted(stats.keys()):
        for engine in ['our_multi', 'our_det', 'sp', 'samsaadhanii', 'heritage', 'vidyut']:
            ok = stats[cat][engine]['ok']
            tot = stats[cat][engine]['total']
            pct = (ok / tot * 100) if tot > 0 else 0
            print(f"| {cat} | {engine:<12} | {ok}/{tot} | {pct:.1f}% |")
            
    # Print overall stats
    print("\nOverall Accuracy:")
    for engine in ['our_multi', 'our_det', 'sp', 'samsaadhanii', 'heritage', 'vidyut']:
        glob_ok = sum(stats[cat][engine]['ok'] for cat in stats)
        glob_tot = sum(stats[cat][engine]['total'] for cat in stats)
        glob_pct = (glob_ok / glob_tot * 100) if glob_tot > 0 else 0
        print(f"- {engine:<12}: {glob_ok}/{glob_tot} ({glob_pct:.1f}%)")

if __name__ == "__main__":
    main()
