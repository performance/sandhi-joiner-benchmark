"""
Writes paper/submission/references.bib from the reference list below -- the
single source of truth for this paper's bibliography, so the .bib file is
never hand-edited directly and can't drift from what's cited in prose.

Entries mirror manuscript_v15.md's References section exactly (same author
lists, years, venues, and URLs). Citation keys are used verbatim as \\cite{}
keys in main.tex.
"""
from pathlib import Path

ISCLS_BIB_PATH = (
    Path(__file__).resolve().parents[2] / "paper" / "submission" / "references.bib"
)

ENTRIES = [
    {
        "key": "ballantyne1891",
        "type": "book",
        "fields": {
            "author": "Ballantyne, James R.",
            "title": "{The Laghu Kaumud{\\={\\i}}: A Sanskrit Grammar}",
            "year": "1891",
            "edition": "4th",
            "publisher": "E. J. Lazarus and Co.",
            "address": "Benares",
            "note": "Original translation 1867",
        },
    },
    {
        "key": "bhardwaj2018sandhikosh",
        "type": "inproceedings",
        "fields": {
            "author": "Bhardwaj, Shubham and Gantayat, Neelamadhav and "
                       "Chaturvedi, Nikhil and Garg, Rahul and Agarwal, Sumeet",
            "title": "{SandhiKosh}: A Benchmark Corpus for Evaluating {Sanskrit} "
                      "Sandhi Tools",
            "booktitle": "Proceedings of the Eleventh International Conference "
                          "on Language Resources and Evaluation (LREC 2018)",
            "year": "2018",
            "address": "Miyazaki, Japan",
            "url": "https://aclanthology.org/L18-1712",
        },
    },
    {
        # Key matches the sample references.bib's own citation example (\cite{platform12})
        # -- same paper, same key, so this is a drop-in replacement, not a duplicate.
        "key": "platform12",
        "type": "inproceedings",
        "fields": {
            "author": "Goyal, Pawan and Huet, G\\'erard and Kulkarni, Amba and "
                       "Scharf, Peter and Bunker, Ralph",
            "title": "A Distributed Platform for {Sanskrit} Processing",
            "booktitle": "Proceedings of COLING 2012",
            "year": "2012",
            "url": "https://aclanthology.org/C12-1062",
        },
    },
    {
        "key": "hellwig2010dcs",
        "type": "misc",
        "fields": {
            "author": "Hellwig, Oliver",
            "title": "Digital Corpus of {Sanskrit} (DCS)",
            "year": "2010--2024",
            "howpublished": "\\url{https://sanskrit-linguistics.org/dcs/}",
        },
    },
    {
        "key": "krishnan2023dcs",
        "type": "inproceedings",
        "fields": {
            "author": "Krishnan, Shivam and Kulkarni, Amba and Huet, G\\'erard",
            "title": "Validation and Normalization of DCS corpus and Development "
                      "of the {Sanskrit} Heritage Engine's Segmenter",
            "booktitle": "Proceedings of the Computational Sanskrit \\& Digital "
                          "Humanities: Selected papers presented at the 18th "
                          "World Sanskrit Conference",
            "year": "2023",
            "pages": "38--58",
            "url": "https://aclanthology.org/2023.wsc-csdh.3",
        },
    },
    {
        "key": "prasad2024prakriya",
        "type": "inproceedings",
        "fields": {
            "author": "Prasad, Arun",
            "title": "A Fast Prakriy\\={a} Generator",
            "booktitle": "Proceedings of the International Sanskrit "
                          "Computational Linguistics Symposium (ISCLS) 2024",
            "year": "2024",
            "url": "https://aclanthology.org/2024.iscls-1.7",
        },
    },
    {
        "key": "samsaadhanii",
        "type": "misc",
        "fields": {
            "author": "{Samsaadhanii / Sanskrit Computational Linguistics tools}",
            "title": "{Samsaadhanii}: {Sanskrit} Computational Linguistics tools",
            "year": "n.d.",
            "howpublished": "University of Hyderabad, Department of Sanskrit "
                             "Studies. \\url{https://github.com/samsaadhanii/scl}",
        },
    },
    {
        "key": "sanskritparser",
        "type": "misc",
        "fields": {
            "author": "{sanskrit\\_parser contributors}",
            "title": "sanskrit\\_parser (Python library)",
            "year": "n.d.",
            "howpublished": "\\url{https://github.com/kmadathil/sanskrit_parser}, "
                             "\\url{https://sanskrit-parser.readthedocs.io}",
        },
    },
    {
        "key": "terdalkarsandhi",
        "type": "misc",
        "fields": {
            "author": "Terdalkar, Hrishikesh",
            "title": "{sandhi} ({P}ython package): a third-party port of "
                      "{Samsaadhanii}'s sandhi rules, not an official "
                      "{University of Hyderabad} release",
            "year": "n.d.",
            "howpublished": "\\url{https://github.com/hrishikeshrt/sandhi}, "
                             "\\url{https://pypi.org/project/sandhi/}",
        },
    },
    {
        "key": "vasu1891ashtadhyayi",
        "type": "book",
        "fields": {
            "author": "Vasu, Srisa Chandra",
            "title": "{The Ashtadhyayi of Panini}",
            "year": "1891--1898",
            "publisher": "Panini Office",
            "address": "Allahabad",
            "note": "8 vols., translated into English",
        },
    },
    {
        "key": "vasu1906siddhantakaumudi",
        "type": "book",
        "fields": {
            "author": "Vasu, Srisa Chandra",
            "title": "{The Siddhanta Kaumudi of Bhattoji Dikshita}",
            "year": "1905--1907",
            "publisher": "Panini Office",
            "address": "Allahabad",
            "note": "4 vols./parts, translated into English",
        },
    },
    {
        "key": "vidyut",
        "type": "misc",
        "fields": {
            "author": "{Ambuda Project}",
            "title": "Vidyut",
            "year": "n.d.",
            "howpublished": "\\url{https://github.com/ambuda-org/vidyut}",
        },
    },
    {
        "key": "paniniengine",
        "type": "misc",
        "fields": {
            "title": "Panini Engine",
            "year": "n.d.",
            "howpublished": "\\url{https://paniniengine.com}",
        },
    },
]


def render_entry(entry: dict) -> str:
    lines = [f"@{entry['type']}{{{entry['key']},"]
    field_lines = [f"  {name} = {{{value}}}" for name, value in entry["fields"].items()]
    lines.append(",\n".join(field_lines))
    lines.append("}")
    return "\n".join(lines)


def main():
    body = "\n\n".join(render_entry(e) for e in ENTRIES)
    header = (
        "% Generated by release/scripts/build_references_bib.py -- do not "
        "hand-edit.\n% Source of truth: the ENTRIES list in that script.\n\n"
    )
    ISCLS_BIB_PATH.write_text(header + body + "\n", encoding="utf-8")
    print(f"Wrote {len(ENTRIES)} entries to {ISCLS_BIB_PATH}")


if __name__ == "__main__":
    main()
