import os
import re
import sys
import json
import csv
import itertools
from pathlib import Path

# Add src to python path so we can import sandhi_joiner
src_path = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(src_path))

from sandhi_joiner.joiner import join_sentence
from sandhi_joiner.transliterate import transliterate, Script
import sandhi

# Initialize Samsaadhanii
_samsaadhanii = sandhi.Sandhi()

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
            next_candidates.update(get_samsaadhanii_variants_padas(c, w))
        if len(next_candidates) > 20:
            next_candidates = set(sorted(next_candidates)[:20])
        candidates = next_candidates
    return candidates

# Helpers
_TEXT_RE = re.compile(r"^# text\s*=\s*(.+)$")
_MISC_KV = re.compile(r"([A-Za-z][A-Za-z0-9_]*)=([^|]+)")

def _parse_misc(misc: str) -> dict[str, str]:
    if not misc or misc == "_":
        return {}
    return {m.group(1): m.group(2) for m in _MISC_KV.finditer(misc)}

def _parse_feats(feats: str) -> dict[str, str]:
    if not feats or feats == "_":
        return {}
    res = {}
    for part in feats.split("|"):
        if "=" in part:
            k, v = part.split("=", 1)
            res[k] = v
    return res

def parse_conllu_file(path: Path):
    surface = None
    tokens = []
    multi_token_ranges = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line:
                if surface is not None and tokens:
                    yield surface, tokens, multi_token_ranges
                surface, tokens, multi_token_ranges = None, [], []
                continue
            if line.startswith("#"):
                m = _TEXT_RE.match(line)
                if m:
                    surface = m.group(1).strip()
                    tokens, multi_token_ranges = [], []
                continue
            cols = line.split("\t")
            if len(cols) < 10:
                continue
            if "-" in cols[0]:
                start, end = map(int, cols[0].split("-"))
                multi_token_ranges.append((start, end, cols[1]))
                continue
            misc = _parse_misc(cols[9])
            feats = _parse_feats(cols[5])
            tokens.append({
                "id": int(cols[0]),
                "form": cols[1],
                "lemma": cols[2],
                "unsandhied": misc.get("Unsandhied", ""),
                "reconstructed": misc.get("UnsandhiedReconstructed", "") == "True",
                "case": feats.get("Case", ""),
                "number": feats.get("Number", ""),
                "gender": feats.get("Gender", ""),
            })
    if surface is not None and tokens:
        yield surface, tokens, multi_token_ranges

def cycle_match(words: list[str], surface_no_ws: str):
    for wa, pv, yv, pg in itertools.product([True, False], repeat=4):
        j = join_sentence(
            words,
            preserve_visarga_before_sibilant=pv,
            write_avagraha=wa,
            apply_yv_lopa=yv,
            apply_pragrhya=pg,
        ).replace(" ", "")
        if j == surface_no_ws:
            return True
    return False

def get_unsandhied_adverb(surface: str) -> str:
    if re.search(r"(to|taḥ|tas|taś|tar)$", surface):
        return re.sub(r"(to|taḥ|tas|taś|tar)$", "taḥ", surface)
    if re.search(r"(śo|śaḥ|śas|śaś)$", surface):
        return re.sub(r"(śo|śaḥ|śas|śaś)$", "śaḥ", surface)
    return surface

def _normalize(s: str) -> str:
    return s.replace(" ", "").replace("'", "").strip()

def loose_norm(s: str) -> str:
    s = s.replace(" ", "").replace("'", "").replace("M", "m").strip()
    s = s.replace("ss", "Hs").replace("zz", "Hz").replace("SS", "HS")
    return s

def has_placeholder(words):
    return any(w == "_" or w == "" or w is None for w in words)

def has_duplicates(words):
    for i in range(len(words) - 1):
        if words[i] == words[i+1] and len(words[i]) > 1:
            return True
    return False

def main():
    base_dir = Path(os.environ.get(
        "DCS_CONLLU_DIR",
        "/Users/awesome/projects/sanskrit/vidyut/data/raw/dcs/conllu/files",
    ))
    corpora = ["Aitareyabrāhmaṇa", "Hitopadeśa", "Carakasaṃhitā", "Bhāgavatapurāṇa"]

    triaged_records = []
    category_counts = {}

    processed_count = 0
    total_mismatches = 0

    print("Analyzing 4 corpora for full feature-based triage...", file=sys.stderr)

    for corpus in corpora:
        corpus_dir = base_dir / corpus
        if not corpus_dir.exists():
            continue
        print(f"Scanning {corpus}...", file=sys.stderr)
        files = sorted(corpus_dir.glob("*.conllu"))
        
        for f in files:
            for surface_iast, tokens, multi_token_ranges in parse_conllu_file(f):
                unsandhied_iast = [t["unsandhied"] for t in tokens if t["unsandhied"]]
                if len(unsandhied_iast) != len(tokens):
                    continue

                surface_slp1 = transliterate(surface_iast, Script.IAST, Script.SLP1)
                surface_no_ws = _normalize(surface_slp1)
                gold_words = [transliterate(w, Script.IAST, Script.SLP1) for w in unsandhied_iast]

                # Run standard cycle match
                if cycle_match(gold_words, surface_no_ws):
                    continue

                # It fails! This is one of our 8,812 mismatches
                total_mismatches += 1
                
                # Check vocative/adverb feature-based signatures
                has_voc_bug = False
                has_adv_bug = False
                fixed_words_iast = []
                
                for t in tokens:
                    is_astem = t["lemma"].endswith("a")
                    is_masc_neut = t["gender"] in ("Masc", "Neut", "")
                    if t["case"] == "Voc" and t["number"] == "Sing" and is_astem and is_masc_neut and t["unsandhied"].endswith("aiḥ"):
                        has_voc_bug = True
                        fixed_words_iast.append(t["lemma"])
                    elif t["case"] == "Abl" and t["number"] == "Sing" and (t["unsandhied"].endswith("āt") or t["unsandhied"].endswith("ād")):
                        form_surf = t["form"]
                        for start, end, range_text in multi_token_ranges:
                            if t["id"] == end:
                                form_surf = range_text
                                break
                        if re.search(r"(taḥ|tas|taś|tar|to|śaḥ|śas|śo)$", form_surf):
                            has_adv_bug = True
                            if "śas" in form_surf or "śaḥ" in form_surf or "śo" in form_surf:
                                fixed_words_iast.append(t["lemma"] + "śas")
                            else:
                                fixed_words_iast.append(t["lemma"] + "tas")
                        else:
                            fixed_words_iast.append(t["unsandhied"])
                    else:
                        fixed_words_iast.append(t["unsandhied"])

                # Try fixes
                fixed_words_slp1 = [transliterate(w, Script.IAST, Script.SLP1) for w in fixed_words_iast]
                
                category = "UNKNOWN"
                reason = ""
                
                if (has_voc_bug or has_adv_bug) and cycle_match(fixed_words_slp1, surface_no_ws):
                    if has_voc_bug and not has_adv_bug:
                        category = "VOCATIVE_INSTRUMENTAL_CONFUSION"
                        reason = "Vocative singular incorrectly exported as instrumental plural ending in -aiḥ (resolved via feature correction)"
                    elif has_adv_bug and not has_voc_bug:
                        category = "ADVERB_NOMINAL_CONFUSION"
                        reason = "Adverb suffix -tas/-śas incorrectly exported as nominal ablative singular (resolved via feature correction)"
                    else:
                        category = "COMBINED_EXPORTER_BUG"
                        reason = "Both vocative and adverb exporter bugs occurred and were resolved"
                else:
                    # 1. Orthographic/Avagraha
                    default_join = join_sentence(gold_words)
                    if loose_norm(default_join) == loose_norm(surface_slp1):
                        category = "ORTHOGRAPHIC_DIFF"
                        reason = "Minor orthographic difference (avagraha, spacing, or final spelling variations)"
                    
                    # 2. Zero-Sandhi
                    elif _normalize(" ".join(gold_words)) == surface_no_ws:
                        category = "ZERO_SANDHI_OMISSION"
                        reason = "No sandhi was applied; gold words joined with spaces match surface exactly"
                        
                    # 3. Duplicate tokens
                    elif has_duplicates(gold_words):
                        category = "DCS_ANNOTATION_DUPLICATION"
                        reason = "Consecutive duplicate words found in gold word list"
                        
                    # 4. Placeholders
                    elif has_placeholder(gold_words):
                        category = "DCS_MISSING_OR_PLACEHOLDER_TOKEN"
                        reason = "Gold words list contains placeholders or empty fields"
                        
                    else:
                        # Fix spacing normalization bug: count words from original space-retaining surface string
                        surface_words_raw = [w for w in surface_iast.strip().split() if w and w != "_"]
                        surface_word_count = len(surface_words_raw)
                        gold_word_count = len(gold_words)
                        
                        if abs(gold_word_count - surface_word_count) >= 2:
                            category = "DCS_MISSING_TOKEN"
                            reason = f"Significant word count discrepancy: gold has {gold_word_count} words, surface has {surface_word_count}"
                        elif abs(gold_word_count - surface_word_count) == 1:
                            category = "DCS_SEGMENTATION_MISMATCH"
                            reason = f"Minor word count discrepancy of 1: gold has {gold_word_count} words, surface has {surface_word_count} (potential compounding/splitting difference)"
                        elif len(gold_words) <= 12 and (loose_norm(surface_slp1) in {loose_norm(v) for v in samsaadhanii_join(gold_words)}):
                            category = "PARTIAL_SANDHI_SPACING"
                            reason = "Validated optional sandhi variation or minor spacing discrepancy"
                        else:
                            category = "OTHER_UNRESOLVED"
                            reason = "Complex structural divergence, Vedic register gap, or long sentence mismatch"

                triaged_records.append({
                    "corpus": corpus,
                    "category": category,
                    "surface": surface_slp1,
                    "gold_words": str(gold_words),
                    "default_join": join_sentence(gold_words),
                    "reason": reason
                })
                category_counts[category] = category_counts.get(category, 0) + 1
                
                processed_count += 1
                if processed_count % 500 == 0:
                    print(f"Processed {processed_count} mismatches...", file=sys.stderr)

    # Write to CSV
    csv_path = Path(__file__).resolve().parent.parent / "benchmark" / "dcs_catch_all_triage_full.csv"
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["corpus", "category", "surface", "gold_words", "default_join", "reason"])
        writer.writeheader()
        writer.writerows(triaged_records)

    print(f"\nSaved {len(triaged_records)} full triage records to {csv_path.name}")
    print("\nSummary by Category for all 8,812 mismatches:")
    for cat in sorted(category_counts.keys()):
        count = category_counts[cat]
        print(f"  {cat:<35}: {count:<5} ({count/total_mismatches*100:.2f}%)")

if __name__ == "__main__":
    main()
