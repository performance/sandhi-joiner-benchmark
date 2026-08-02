import sys
import os
import re
import json
from pathlib import Path
from collections import Counter

# Add src to sys.path
src_dir = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(src_dir))

from sandhi_joiner.joiner import join_padas, join_sentence
from sandhi_joiner.transliterate import transliterate, Script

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
                "annotator": misc.get("Annotator", ""),
                "case": feats.get("Case", ""),
                "number": feats.get("Number", ""),
                "gender": feats.get("Gender", ""),
            })
    if surface is not None and tokens:
        yield surface, tokens, multi_token_ranges

def _prefix_suffix_matches(acc: str, w: str, joined: str) -> tuple[int, int]:
    p_len = 0
    while p_len < len(acc) and p_len < len(joined) and acc[p_len] == joined[p_len]:
        p_len += 1
    s_len = 0
    while (
        s_len < len(w) and s_len < len(joined)
        and w[-(s_len + 1)] == joined[-(s_len + 1)]
    ):
        s_len += 1
    return p_len, s_len

def words_to_boundaries(words: list[str]) -> tuple[str, list[int]]:
    if not words:
        return "", []
    acc = words[0]
    bounds: list[int] = []
    for w in words[1:]:
        joined = join_padas(acc, w)
        if " " in joined:
            return acc + " " + " ".join(words[len(bounds) + 1:]), bounds
        p_len, s_len = _prefix_suffix_matches(acc, w, joined)
        offset = p_len - 1 if p_len + s_len == len(joined) else p_len
        if 0 <= offset < len(joined):
            bounds.append(offset)
        acc = joined
    return acc, bounds

def cycle_match(words: list[str], surface_no_ws: str):
    import itertools
    for wa, pv, yv, pg in itertools.product([True, False], repeat=4):
        j = join_sentence(
            words,
            preserve_visarga_before_sibilant=pv,
            write_avagraha=wa,
            apply_yv_lopa=yv,
            apply_pragrhya=pg,
        ).replace(" ", "")
        if j == surface_no_ws:
            return j, (wa, pv, yv, pg)
    return None, None

def get_unsandhied_adverb(surface: str) -> str:
    if re.search(r"(to|taḥ|tas|taś|tar)$", surface):
        return re.sub(r"(to|taḥ|tas|taś|tar)$", "taḥ", surface)
    if re.search(r"(śo|śaḥ|śas|śaś)$", surface):
        return re.sub(r"(śo|śaḥ|śas|śaś)$", "śaḥ", surface)
    return surface

def main():
    base_dir = Path(os.environ.get(
        "DCS_CONLLU_DIR",
        "/Users/awesome/projects/sanskrit/vidyut/data/raw/dcs/conllu/files",
    ))
    corpora_configs = [
        ("Aitareyabrāhmaṇa", "real_corpus_aitareya.jsonl"),
        ("Hitopadeśa", "real_corpus_hitopadesha.jsonl"),
        ("Carakasaṃhitā", "real_corpus_caraka.jsonl"),
        ("Bhāgavatapurāṇa", "real_corpus_bhagavata.jsonl")
    ]

    out_dir = Path(__file__).resolve().parent / "datasets"
    
    for corpus_name, out_name in corpora_configs:
        corpus_dir = base_dir / corpus_name
        if not corpus_dir.exists():
            print(f"Skipping {corpus_name} (not found)")
            continue
            
        print(f"Rebuilding {out_name} from {corpus_name} CoNLL-U...")
        files = sorted(corpus_dir.glob("*.conllu"))
        
        n_seen = n_human = n_size_ok = n_cycle_ok = 0
        out_records = []
        
        for f in files:
            for surface_iast, tokens, multi_token_ranges in parse_conllu_file(f):
                n_seen += 1
                
                # Size filter (min 2, max 20)
                if not (2 <= len(tokens) <= 20):
                    continue
                n_size_ok += 1
                
                # Verify non-empty unsandhied
                unsandhied_iast = [t["unsandhied"] for t in tokens if t["unsandhied"]]
                if len(unsandhied_iast) != len(tokens):
                    continue
                
                # Apply vocative and adverb corrections in-memory
                token_replacements = {}
                for t in tokens:
                    token_replacements[t["id"]] = t["unsandhied"]
                    
                for t in tokens:
                    # 1. Vocative Bug
                    is_astem = t["lemma"].endswith("a")
                    is_masc_neut = t["gender"] in ("Masc", "Neut", "")
                    if t["case"] == "Voc" and t["number"] == "Sing" and is_astem and is_masc_neut and t["unsandhied"].endswith("aiḥ"):
                        token_replacements[t["id"]] = t["lemma"]
                        
                    # 2. Adverb Bug
                    elif t["case"] == "Abl":
                        is_mt_end = False
                        mt_start = None
                        surf = t["form"]
                        for start, end, range_text in multi_token_ranges:
                            if t["id"] == end:
                                is_mt_end = True
                                mt_start = start
                                surf = range_text
                                break
                        
                        if re.search(r"(taḥ|tas|taś|tar|to|śaḥ|śas|śo)$", surf):
                            fixed_word = get_unsandhied_adverb(surf)
                            token_replacements[t["id"]] = fixed_word
                            if is_mt_end:
                                for tid in range(mt_start, t["id"]):
                                    token_replacements[tid] = None
                                    
                # Get the corrected words list
                corrected_words_iast = [token_replacements[t["id"]] for t in tokens if token_replacements[t["id"]] is not None]
                
                try:
                    gold_words = [transliterate(w, Script.IAST, Script.SLP1) for w in corrected_words_iast]
                    surface_slp1 = transliterate(surface_iast, Script.IAST, Script.SLP1)
                except Exception:
                    continue
                    
                surface_no_ws = surface_slp1.replace(" ", "")
                joined, variant = cycle_match(gold_words, surface_no_ws)
                is_reachable = True
                if joined is None:
                    joined = surface_no_ws
                    variant = (True, False, False, True) # default configs
                    is_reachable = False
                    
                n_cycle_ok += 1
                
                # Reconstruct boundaries and y_mask
                recon, bnds = words_to_boundaries(gold_words)
                y_mask = [0] * len(joined)
                for b in bnds:
                    if 0 <= b < len(joined):
                        y_mask[b] = 1
                        
                out_records.append({
                    "X_string": joined,
                    "original_sequence": gold_words,
                    "Y_mask": y_mask,
                    "source_surface_iast": surface_iast,
                    "source_file": f.name,
                    "is_reachable": is_reachable,
                    "flag_variant": {
                        "write_avagraha": variant[0],
                        "preserve_visarga_before_sibilant": variant[1],
                        "apply_yv_lopa": variant[2],
                        "apply_pragrhya": variant[3],
                    },
                })
                
        out_file = out_dir / out_name
        with out_file.open("w", encoding="utf-8") as wf:
            for rec in out_records:
                wf.write(json.dumps(rec, ensure_ascii=False) + "\n")
                
        print(f"  Sentences seen: {n_seen}")
        print(f"  Size pass: {n_size_ok}")
        print(f"  Cycle-pass (Emitted): {n_cycle_ok}")
        print(f"  Saved to {out_file.name}")

if __name__ == "__main__":
    main()
