import json
from pathlib import Path

def main():
    datasets_dir = Path(__file__).resolve().parent / "datasets"
    datasets = [
        'real_corpus_aitareya.jsonl',
        'real_corpus_hitopadesha.jsonl',
        'real_corpus_caraka.jsonl',
        'real_corpus_bhagavata.jsonl'
    ]
    
    for filename in datasets:
        src_path = datasets_dir / filename
        if not src_path.exists():
            print(f"Skipping {filename} (not found)")
            continue
            
        # Group by the exact word pair to deduplicate
        pairs = {}
        with open(src_path, 'r', encoding='utf-8') as f:
            for line in f:
                if not line.strip(): continue
                entry = json.loads(line)
                words = entry['original_sequence']
                if len(words) != 2:
                    continue
                key = tuple(words)
                if key not in pairs:
                    pairs[key] = {
                        'original_sequence': entry['original_sequence'],
                        'original_sequence_dev': entry.get('original_sequence_dev', []),
                        'X_string_alternatives': set(),
                        'flag_variant': entry.get('flag_variant', {}),
                        'source': entry.get('source', '')
                    }
                # Track all target versions attested for this pair
                pairs[key]['X_string_alternatives'].add(entry['X_string'])
                
        # Format the output entries nicely
        output_entries = []
        for key, info in pairs.items():
            golds = sorted(list(info['X_string_alternatives']))
            entry_out = {
                'original_sequence': info['original_sequence'],
                'original_sequence_dev': info['original_sequence_dev'],
                # For compatibility, put the first gold target in X_string
                'X_string': golds[0],
                # List all alternative targets if there are multiple
                'X_string_alternatives': golds,
                'flag_variant': info['flag_variant'],
                'source': info['source']
            }
            output_entries.append(entry_out)
            
        out_filename = filename.replace('.jsonl', '_n2_dedup.jsonl')
        out_path = datasets_dir / out_filename
        
        with open(out_path, 'w', encoding='utf-8') as f:
            for entry in output_entries:
                f.write(json.dumps(entry, ensure_ascii=False) + '\n')
                
        print(f"Generated {out_filename}: {len(output_entries)} entries (deduplicated from length-2)")

if __name__ == "__main__":
    main()
