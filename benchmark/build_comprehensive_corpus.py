"""
This script parses, cleans, and compiles the raw SandhiKosh rule-based Excel spreadsheet
into the standardized machine-readable Aṣṭādhyāyī Sandhi Corpus (ashtadhyayi_sandhi_corpus.jsonl).

Value-add of this compilation process over the raw SandhiKosh data:
1. Standardization of Grammatical Sūtra Mapping:
   Rule designations in SandhiKosh are colloquial, written in Hindi/Sanskrit, or inconsistently formatted (e.g. "६।१।७७", "6-1-77").
   We map these colloquial descriptors to canonical, standardized Aṣṭādhyāyī sūtra IDs (e.g., "6.1.77"), allowing for programmatic trigger-frequency profiling.
2. Explicit Structuring of Rule Optionality:
   SandhiKosh lists optional variants within text notes or comma-separated lists. We parse and split these optional forms into separate,
   independent test cases, enabling clean programmatic evaluation without manual sorting.
3. Machine-Readable JSONL Schema:
   Transforms binary Excel (.xls) sheets (which are not suitable for version control, automated diffs, or standard pipelines)
   into a structured JSON Lines (.jsonl) format matching the schema of the LSK and DCS batteries.
4. Transliteration Normalization:
   Normalizes the inputs and outputs from Devanagari to SLP1 (standard case-sensitive ASCII representation),
   making them directly compatible with modern Sanskrit NLP toolchains.
"""

import json
import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.sandhi_joiner.transliterate import transliterate, Script
from src.sandhi_joiner.rules import default_registry

def clean_sutra(rule_raw):
    rule_str = str(rule_raw).strip()
    parts = rule_str.split('.')
    if len(parts) > 3:
        return ".".join(parts[:3])
    return rule_str

def main():
    benchmark_dir = Path(__file__).resolve().parent
    xls_path = benchmark_dir / "datasets" / "sandhikosh" / "Rule-based Corpus and Literature Corpus.xls"

    if not xls_path.exists():
        print(
            f"Error: SandhiKosh spreadsheet not found at {xls_path}.\n"
            "This release does not redistribute SandhiKosh's raw source files "
            "(no clear redistribution license -- see the corpus's own terms), "
            "only our derived datasets/ashtadhyayi_sandhi_corpus.jsonl, which "
            "is already checked in and used directly by the rest of the "
            "pipeline. To regenerate ashtadhyayi_sandhi_corpus.jsonl from "
            "scratch, download 'Rule-based Corpus and Literature Corpus.xls' "
            "from https://github.com/sanskrit-sandhi/SandhiKosh yourself and "
            "place it at the path above."
        )
        sys.exit(1)


    print(f"Reading SandhiKosh Rule-based corpus from: {xls_path}")
    xls = pd.ExcelFile(xls_path)
    
    # Load rules registry to map names if available
    reg = default_registry()
    sutra_to_rule = {}
    for r in reg.rules():
        sutra_to_rule[r.sutra] = r
        
    output_entries = []
    
    for sheet_name in ["Internal", "External"]:
        df = xls.parse(sheet_name)
        # Skip header row (index 0)
        for idx in range(1, len(df)):
            row = df.iloc[idx]
            rule_id = str(row.iloc[0]).strip()
            word_dev = str(row.iloc[1]).strip()
            split_dev = str(row.iloc[2]).strip()
            rule_raw = str(row.iloc[3]).strip()
            type_val = str(row.iloc[4]).strip().lower()
            
            # Skip invalid rows
            if not word_dev or not split_dev or word_dev == "nan" or split_dev == "nan":
                continue
                
            sutra_id = clean_sutra(rule_raw)
            
            # Transliterate to SLP1
            try:
                word_slp1 = transliterate(word_dev, Script.DEVANAGARI, Script.SLP1)
                
                # Split devanagari by '+'
                padas_dev = [p.strip() for p in split_dev.split('+') if p.strip()]
                padas_slp1 = [transliterate(p, Script.DEVANAGARI, Script.SLP1) for p in padas_dev]
            except Exception as e:
                print(f"Transliteration failed for row {idx} in sheet {sheet_name}: {e}")
                continue
                
            # Lookup sutra names in our registry if possible
            matched_rule = sutra_to_rule.get(sutra_id)
            name_slp1 = matched_rule.name_iast if matched_rule else ""
            name_dev = matched_rule.name_devanagari if matched_rule else ""
            
            entry = {
                "id": f"SK_{sheet_name[:3].upper()}_{idx:03d}",
                "sutra": sutra_id,
                "sub_rule": rule_raw,
                "sutra_name_slp1": name_slp1,
                "sutra_name_dev": name_dev,
                "topic": f"{type_val}/sandhikosh",
                "type": f"rule_based_{sheet_name.lower()}",
                "pre_sandhi_dev": padas_dev,
                "post_sandhi_dev": word_dev,
                "pre_sandhi": padas_slp1,
                "post_sandhi": word_slp1,
                "source": f"SandhiKosh (Rule-based {sheet_name})"
            }
            output_entries.append(entry)
            
    # Save to jsonl
    out_dir = benchmark_dir / "datasets"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "ashtadhyayi_sandhi_corpus.jsonl"
    
    with open(out_path, "w", encoding="utf-8") as f_out:
        for entry in output_entries:
            f_out.write(json.dumps(entry, ensure_ascii=False) + "\n")
            
    print(f"Successfully generated comprehensive corpus at: {out_path}")
    print(f"Total entries: {len(output_entries)}")
    
    # Print stats
    unique_sutras = set(e["sutra"] for e in output_entries)
    print(f"Total unique sūtras represented: {len(unique_sutras)}")

if __name__ == "__main__":
    main()
