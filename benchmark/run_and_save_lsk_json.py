import json
import logging
import sys
from pathlib import Path

# Suppress logs
logging.getLogger('sanskrit_parser').setLevel(logging.CRITICAL)
logging.getLogger('urllib3').setLevel(logging.CRITICAL)

project_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_dir / "src"))

from sandhi_joiner.transliterate import transliterate, Script
from indic_transliteration import sanscript
from sanskrit_parser.parser.sandhi_analyzer import LexicalSandhiAnalyzer
from sanskrit_parser.base.sanskrit_base import SanskritObject
import sandhi
import heritage
import os

try:
    _sp_analyzer = LexicalSandhiAnalyzer()
except Exception:
    _sp_analyzer = None

_samsaadhanii = sandhi.Sandhi()
heritage_dir = os.environ.get(
    "HERITAGE_PLATFORM_DIR",
    str(project_dir.resolve().parents[1] / "heritage-local" / "Heritage_Platform")
)
_heritage = heritage.HeritagePlatform(method="shell", base_dir=heritage_dir)

# Load Vidyut rules
vidyut_rules = []
rules_path = project_dir / "scratch" / "vidyut_data" / "sandhi" / "rules.csv"
if rules_path.exists():
    with open(rules_path, "r", encoding="utf-8") as f:
        lines = f.readlines()
        for line in lines[1:]:
            if not line.strip(): continue
            parts = line.strip().split(',')
            if len(parts) == 3:
                first, second, result = parts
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

def clean_samsaadhanii_slp1(text: str) -> str:
    text = text.replace("><k", "Zk").replace("><K", "ZK")
    text = text.replace("><p", "Vp").replace("><P", "VP")
    return text

def get_samsaadhanii_variants(words: list[str]) -> set[str]:
    if len(words) != 2:
        return {"".join(words)}
    w1 = transliterate(words[0], Script.SLP1, Script.DEVANAGARI)
    w2 = transliterate(words[1], Script.SLP1, Script.DEVANAGARI)
    res = _samsaadhanii.sandhi(w1, w2)
    variants = set()
    if res:
        for opt in res:
            slp_opt = transliterate(opt[0], Script.DEVANAGARI, Script.SLP1)
            variants.add(clean_samsaadhanii_slp1(slp_opt))
    return variants if variants else {"".join(words)}

def heritage_join(words: list[str]) -> str:
    if len(words) != 2: return "".join(words)
    w1 = transliterate(words[0], Script.SLP1, Script.DEVANAGARI)
    w2 = transliterate(words[1], Script.SLP1, Script.DEVANAGARI)
    try:
        res = _heritage.sandhi(w1, w2, mode="external")
        if res:
            return transliterate(res, Script.DEVANAGARI, Script.SLP1)
    except Exception:
        pass
    return "".join(words)

def _normalize(s: str) -> str:
    return s.replace(" ", "")

def main():
    lsk_path = project_dir / "benchmark" / "lsk_gold_battery.jsonl"
    entries = []
    with open(lsk_path, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                entries.append(json.loads(line))

    heritage_results = []
    samsaadhanii_results = []
    sanskrit_parser_results = []
    vidyut_results = []

    for entry in entries:
        words = entry["pre_sandhi"]
        gold = entry["post_sandhi"]
        target = _normalize(gold)

        # 1. Heritage
        try:
            her_res = heritage_join(words)
            heritage_results.append({
                "id": entry["id"],
                "pre_sandhi": words,
                "gold": gold,
                "heritage_result": her_res,
                "match": _normalize(her_res) == target
            })
        except Exception as e:
            heritage_results.append({
                "id": entry["id"],
                "pre_sandhi": words,
                "gold": gold,
                "heritage_result": None,
                "match": False,
                "error": str(e)
            })

        # 2. Samsaadhanii
        try:
            sam_vars = list(get_samsaadhanii_variants(words))
            samsaadhanii_results.append({
                "id": entry["id"],
                "pre_sandhi": words,
                "gold": gold,
                "samsaadhanii_result": sam_vars,
                "match": any(_normalize(v) == target for v in sam_vars)
            })
        except Exception as e:
            samsaadhanii_results.append({
                "id": entry["id"],
                "pre_sandhi": words,
                "gold": gold,
                "samsaadhanii_result": [],
                "match": False,
                "error": str(e)
            })

        # 3. sanskrit_parser
        try:
            sp_vars = []
            if len(words) == 2 and _sp_analyzer:
                w1 = SanskritObject(words[0], encoding=sanscript.SLP1, unicode_encoding="utf-8", strict_io=False, replace_ending_visarga=None)
                w2 = SanskritObject(words[1], encoding=sanscript.SLP1, unicode_encoding="utf-8", strict_io=False, replace_ending_visarga=None)
                joins = _sp_analyzer.sandhi.join(w1, w2)
                if joins:
                    sp_vars = list(joins)
            sanskrit_parser_results.append({
                "id": entry["id"],
                "pre_sandhi": words,
                "gold": gold,
                "sanskrit_parser_result": sp_vars,
                "match": any(_normalize(v) == target for v in sp_vars)
            })
        except Exception as e:
            sanskrit_parser_results.append({
                "id": entry["id"],
                "pre_sandhi": words,
                "gold": gold,
                "sanskrit_parser_result": [],
                "match": False,
                "error": str(e)
            })

        # 4. Vidyut
        try:
            vid_res = vidyut_join(words)
            vidyut_results.append({
                "id": entry["id"],
                "pre_sandhi": words,
                "gold": gold,
                "vidyut_result": vid_res,
                "match": _normalize(vid_res) == target
            })
        except Exception as e:
            vidyut_results.append({
                "id": entry["id"],
                "pre_sandhi": words,
                "gold": gold,
                "vidyut_result": None,
                "match": False,
                "error": str(e)
            })

    # Save to JSON
    with open(project_dir / "benchmark" / "heritage_lsk_results.json", "w", encoding="utf-8") as f:
        json.dump(heritage_results, f, indent=2)
    with open(project_dir / "benchmark" / "samsaadhanii_lsk_results.json", "w", encoding="utf-8") as f:
        json.dump(samsaadhanii_results, f, indent=2)
    with open(project_dir / "benchmark" / "sanskrit_parser_lsk_results.json", "w", encoding="utf-8") as f:
        json.dump(sanskrit_parser_results, f, indent=2)
    with open(project_dir / "benchmark" / "vidyut_lsk_results.json", "w", encoding="utf-8") as f:
        json.dump(vidyut_results, f, indent=2)

    print("Successfully ran and saved JSON files for all other engines.")

if __name__ == "__main__":
    main()
