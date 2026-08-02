# Reproducing the paper

This is the manifest and reproduction package for `paper/submission/main.tex`
(the actual submission -- not tied to a specific venue's name; see
`main.tex`'s own header comment). It lists every final data file and script
behind each table/number in the paper, in the order they need to run, and
tells you exactly which stages need something outside this repo to
regenerate from scratch (an external corpus, a local install, or a paid API
key) versus which stages will just work off the checked-in caches.

Earlier in this project's history, the paper was drafted as a Markdown
manuscript (`manuscript_v3.md` through `manuscript_v15.md`) before being
hand-ported to LaTeX; those drafts were an editing convenience, not part of
the submission, and are not included in this release. The changelog entries
below that reference specific manuscript versions (v7, v8, v15, etc.)
predate that LaTeX port and are kept as historical record of how each
number was corrected -- they do not describe a currently-runnable step.

Audited 2026-07-11, updated 2026-07-12, 2026-07-14, 2026-07-15, 2026-07-15,
2026-07-15, 2026-07-31, 2026-07-31, 2026-07-31, 2026-08-01. All file paths
below are relative to `01-joiner/` unless stated otherwise. Everything in
this document was written against v7 and then re-verified against v8
through v15; where drafts differ, see the changelogs below (most recent
first).

## Post-v15: Vasu sutra-gloss extraction for the expert-review web app (no manuscript change)

Follow-up to reviewer item (a) (see the v14 → v15 changelog below): the
author's plan is a web app where an expert sees the candidate, the author's
attestation notes, and a link to ashtadhyayi.com, then gives a thumbs up/down
-- but ashtadhyayi.com has no plain-English translation or worked examples
per sutra, only the Sanskrit text and cross-references, which isn't enough
for someone who isn't already fluent in reading Pāṇini's sutras to judge
whether a candidate applied one correctly. This adds that missing piece from
an authentic, citable source rather than an LLM-generated gloss.

**Source**: Srisa Chandra Vasu's two public-domain English translations
(Vasu died in 1918; translations published 1891-1907, so out of copyright):
*The Ashtadhyayi of Panini* (8 vols., 1891-1898) -- a direct translation of
Panini's own sutras in Panini's own numbering -- and *The Siddhanta Kaumudi
of Bhattoji Dikshita* (4 vols./parts, 1905-1907) -- Bhattoji's topical
rearrangement of the same sutras, of which LSK (this project's LSK gold
battery source) is itself an abridgment. Both added to the bibliography
(`release/scripts/build_references_bib.py`, keys `vasu1891ashtadhyayi` and
`vasu1906siddhantakaumudi`; mirrored in `manuscript_v15.md`'s References
section). Note: neither is `\cite{}`-d anywhere in `main.tex` yet, since no
manuscript prose currently describes the web-app tool -- so as of this
writing they're in the bibliography source of truth but won't appear in the
compiled PDF's reference list (natbib/acl.bst only emits cited entries).
They're ready to cite whenever that methods text gets written.

**Local copies**: `release/scripts/download_vasu_sources.py` fetches, for
every volume, both the OCR'd plain-text (`_djvu.txt`, what
`build_vasu_sutra_glosses.py` actually parses) and the plain page-scan PDF
(for a human to visually check a disputed OCR reading against the real page
image), into `release/sources/vasu_ashtadhyayi/vol{1..8}.{txt,pdf}` and
`release/sources/vasu_siddhanta_kaumudi/vol{1,2_part1,2_part2,3}.{txt,pdf}`
(~183MB total, ~7MB of which is text), with a `SOURCES.md` in each folder
recording the archive.org identifiers and sha256 checksums. The script is
safe to re-run -- it skips any file already on disk rather than
re-downloading it, and retries transient archive.org errors with backoff.

**Extraction**: `release/scripts/build_vasu_sutra_glosses.py` finds every
sutra actually cited across the three adjudication worksheets' `notes`
columns (97 distinct, all in Panini's own numbering, e.g. `6.1.77` --
including in the LSK worksheet, so the Siddhantakaumudi volumes turned out
not to be needed for extraction, only for the bibliography) and pulls the
"N. &lt;English translation&gt; &lt;explanation&gt; &lt;examples&gt;" passage
for each from the matching `vasu_ashtadhyayi/vol{adhyaya}.txt`, using the
book's own "Chapter First/Second/Third/Fourth" headers to find the right
pada (each pada restarts sutra numbering from 1) and the line starting
`"{n}. "` up to the line starting `"{n+1}. "` as the passage bounds. Output:
`release/output/vasu_sutra_glosses.json`, one entry per sutra with the
volume/pada/source-URL, the raw OCR'd English passage, and (where available)
the clean SLP1/Devanagari sutra text already in this project's own
`ashtadhyayi_sandhi_corpus.jsonl` (`sutra_name_slp1`/`sutra_name_dev` --
used for the Sanskrit rather than Vasu's scan, because the embedded
Devanagari in a 130-year-old scan OCRs to unreadable noise; Vasu's text is
used only for the English explanation and examples, which OCRs much better).

This does not attempt to correct OCR errors in the prose -- an expert
reviewer will hit occasional garbled words, but nothing is silently
"cleaned up" by guessing, which would risk fabricating content in a document
meant to let a human verify grammatical claims. 82 of 97 sutras were located
by exact automatic pattern match. 11 needed a hand-verified manual anchor
because the book's own printed sutra number was itself OCR'd wrong (most
commonly a stray space before the period, e.g. `"88 ."` instead of `"88."`,
which a strict `^88\. ` pattern doesn't match; one case, 6.1.16, had the
number itself misread as `"10."`) -- see `MANUAL_START_ANCHORS` in the
script for the full list and how each was verified unique before being
added. One sutra, 8.3.7, has OCR corruption bad enough (several consecutive
section numbers duplicated/out of sequence in the scan) that it's left as
`status: "not_found"` rather than guessed; resolving it needs the actual
page image at `https://archive.org/details/wg1045`, not further
pattern-matching against already-corrupted OCR text.

## Post-v15: adjudication worksheet quality fixes (no manuscript change)

Two bugs found in the released adjudication worksheets after v15, both
fixed without touching any manuscript version or paper-reported number --
neither affects `attested` verdicts, row counts, or precision figures,
confirmed by diffing before/after on both.

1. **Devanagari companion columns silently dropped a vowel at a hiatus.**
   `build_devanagari_worksheets.py`'s first version transliterated each
   candidate string in one call; when two vowels are adjacent with no
   consonant between them (exactly the shape of "no sandhi applied"
   candidates, and, worse, exactly the shape of the vowel-duplication
   artifact the paper's own satva-defect finding documents), the API
   silently dropped the second vowel. `Avizkftam` (correct gold) and
   `Aviizkftam` (the documented-bad candidate, see the v14 → v15 changelog
   item (g)) were rendering to the *identical* Devanagari string -- exactly
   the rows an expert reviewer most needs to see clearly. Root cause: such
   a vowel needs its independent-letter form, not a dependent matra, and
   whole-string transliteration doesn't trigger that. Fixed by splitting
   at every hiatus (including vowel-after-visarga/anusvara) and
   transliterating each side separately; a round-trip verification pass
   (Devanagari back through to SLP1, compared against the original) is now
   a permanent, built-in step in the script, not a one-off check -- 0
   failures across all 1,217 rows in all three files as of this writing.
2. **`notes` column mixed IAST and SLP1.** The free-text grammatical
   justifications cited sutra names in IAST (`'iko yaṇaci'`) while the
   rest of the file (word_pair/gold/candidate) uses SLP1, per the author's
   request to standardize on one Sanskrit encoding. New script
   `standardize_notes_slp1.py` tokenizes each note (treating an apostrophe
   as part of a token only when flanked by letters on both sides --
   avagraha, e.g. `mo'nusvāraḥ` -- not when it's a quote-delimiter) and
   transliterates any token containing an IAST-specific diacritic,
   leaving English words and already-SLP1 codes untouched. Rewrote
   122/170 (LSK), 277/436 (Real-Corpus), and 352/611 (Aṣṭādhyāyī) notes.
   Two hand-verified exceptions outside the general rule: `ō` in one LSK
   note (not a real IAST distinction for Sanskrit, not recognized by the
   transliteration API's IAST scheme; normalized to plain `o`) and a rare
   anusvara+candrabindu notation in one Aṣṭādhyāyī note (mapped to `~`,
   this project's existing SLP1 convention for optional nasalization).
   Verified zero stray non-ASCII characters remain in any note afterward
   (excluding pre-existing, unrelated decorative bracket notation `≍⟨⟩` in
   a handful of notes). `build_devanagari_worksheets.py` was re-run
   afterward to propagate the corrected notes into the three
   `*_devanagari.csv` companion files.

## Changelog: v14 → v15

A revision pass responding to a reviewer's report (`01-joiner/paper/submission/reviewer_1.md`),
addressing every item the author accepted (all except the reviewer's item (a),
single-annotator precision -- see that item's note below for the author's
alternative plan, a community web-validation tool, not yet built).

1. **(b) Abstract no longer names bare "Vidyut" as a surveyed engine.** The
   v14 rename of table labels to "LUT-based" didn't reach the Abstract or
   §2's tool-survey sentence, so a reader who only read the abstract would
   still conclude Vidyut itself was benchmarked. Both now read "...
   sanskrit_parser, a LUT-based simulator built from vidyut-sandhi's
   published rule table, and Panini Engine..."; §2's own tool-list sentence
   was already adequately qualified and did not need a change.
2. **(c) Internal Sandhi scoping caveat added to §5.3.** The five surveyed
   tools are pada-boundary (external) joiners; none claim intra-word
   morphological derivation. A new paragraph makes this explicit next to
   the Internal Sandhi category's definition, framing its 12.7%-29.1%
   scores as a scoping observation rather than a comparative deficiency.
3. **(d) Krishnan, Kulkarni, and Huet (2023) discussed in body, not just cited.**
   Previously listed only in References, never mentioned in prose. A new
   paragraph in §5.2 clarifies their DCS validation targets
   morphological/segmentation agreement against the Sanskrit Heritage
   segmenter -- a different part of the DCS pipeline than this paper's
   CoNLL-U exporter defect (§5.2.1), so the two audits don't overlap or
   preempt each other. Verified by reading the actual paper (fetched from
   ACL Anthology), not assumed from the title.
4. **(e) §5.5's Samsaadhanii/DCS causal claim quantified where possible,
   softened where not.** The original claim ("substantially overlaps with
   DCS data-quality issues") was asserted with no number, and sat awkwardly
   next to sanskrit_parser's 91.8% on the same gold data. Investigation
   found a different, quantified answer: 3 of Samsaadhanii's 43 single-rule
   misses are directly attributable to the §5.6 ṣatva defect (a tool bug,
   not a DCS or rule-coverage issue) -- itself only found by re-examining
   this exact claim, see item 7 below. The remaining 40 misses' split
   between DCS annotation issues and genuine rule gaps is explicitly left
   unquantified rather than asserted.
5. **(f) Per-engine sūtra coverage now delivered, not just argued for.**
   §5.3 argued sūtra coverage is the primary metric but never reported it
   per engine. The author recalled scripts for this
   ("we must have lost track of plans to include those results") -- the
   existing `plot_sutras.py`/`analyze_rules_cascades.py` turned out to
   compute a different thing (corpus-level sūtra *frequency*, already used
   for Figure 1), not per-engine pass/fail. New script
   `release/scripts/build_sutra_coverage_by_engine.py` computes the actual
   result directly from data already on disk (the Aṣṭādhyāyī corpus's
   `sutra` field, cross-referenced against `ashtadhyayi_precision_raw.json`'s
   candidates) -- no live engine queries needed. New §5.3.2 reports it:
   Samsaadhanii 59/203 (29.1%), Sanskrit Heritage 32/203 (15.8%),
   sanskrit_parser 29/203 (14.3%), LUT-based 25/203 (12.3%), Panini Engine
   excluded (not evaluated on this corpus). `build_sutra_coverage_by_engine_tex.py`
   renders the LaTeX table (Table 5 in the compiled PDF); both wired into
   `run_pipeline.sh` Stages 8/9.
6. **(g) §5.7 "Implementation Performance Note" (latency) removed entirely**
   per the author's explicit instruction ("we agreed to not even mention
   latency anywhere"), not merely corrected. `build_latency_stats.py` is no
   longer called from `run_pipeline.sh` Stage 8, and the stale
   `release/output/latency_stats.txt` it produced is deleted; the script
   itself is left in `release/scripts/` unused rather than deleted, in case
   it's wanted again. The old §5.8 ("Reproducibility and Released
   Artifacts") is now §5.7; the one internal cross-reference to it
   (§5.5's "released side by side (§5.8)") was updated to §5.7.
7. **(g) The "175/175 LSK no-sandhi" claim in §5.6 was traced and fully
   corrected, not just flagged.** Prior manuscript versions back to v5 (10
   versions, undetected for months) carried a sentence claiming the ṣatva
   defect fix "brings Samsaadhanii to 100% (175/175) on the LSK no-sandhi
   category" -- impossible on its face, since §5.2.3 states the LSK
   battery has exactly 1 no-sandhi item, not 175. Root cause, found by
   diffing v5 against v10: an adjacent paragraph (about sanskrit\_parser,
   §5.6.1 in old numbering, since removed) originally reported the
   real-corpus no-sandhi category's *then-current* size as 175/178; a later
   copy/paste of "175" plus the word "no-sandhi" onto the *following*
   ṣatva-defect paragraph produced a sentence that combined the wrong
   corpus name (LSK, not real-corpus), the wrong category
   (no-sandhi -- these are actually single-rule boundaries, since the ṣatva
   rule fires), and a stale count (175, from a dataset size that has since
   changed twice: a mid-v10 correction, then full deduplication to the
   current 239-pair set). Corrected by tracing the three named word pairs
   (`aDvaryuH+pratyAha` etc.) directly in `real_corpus_precision_raw.json`:
   they are Samsaadhanii misses in the *current* real-corpus single-rule
   category (n=110). The corrected claim: fixing these three brings
   Samsaadhanii from 67/110 (60.9%) to 70/110 (63.6%) on real-corpus
   single-rule boundaries. A full regex scan for the same defect signature
   (`-ui-` insertion / duplicated vowel before `k/kh/p/ph`) across both
   `real_corpus_precision_raw.json` and `ashtadhyayi_precision_raw.json`
   found the three known cases plus five previously-undocumented instances
   in the Aṣṭādhyāyī corpus's External category (`sarpiH+pASam`,
   `AviH+kftam`, `dviH+karoti`, `sarpiH+karoti`, `DanuH+Palam`), zero in
   LSK -- confirming "LSK" was never the right corpus. §5.6 now reports
   both corrections (all eight instances share the identical root cause):
   Samsaadhanii 74/132 (56.1%) → 79/132 (59.8%) on Aṣṭādhyāyī External.
8. **(g) DCS token-count arithmetic in §5.2.1 corrected against a fresh,
   independent rescan**, not by picking one of the two existing
   (mutually-inconsistent) sources. `paper/dcs_mismatches_documentation.md`
   (the original hand-written audit report) and the manuscript's own
   summary of it disagreed with each other by a small but real margin, and
   the manuscript's specific phrasing ("non-reconstructed tokens are clean
   in 7,635/7,635 cases (100%)") directly contradicted its own very next
   sentence ("113 additional corrupted, non-reconstructed tokens"). Rather
   than reconcile two stale documents, the full DCS corpus (13,610
   `.conllu` files, confirmed present on this machine) was rescanned fresh
   with a one-off verification script (reusing `verify_vocative_bug.py`'s
   exact CoNLL-U parser and eligibility criteria, not a new implementation).
   Result, internally consistent and matching the total exactly: 39,148
   eligible tokens; 31,304 reconstructed-and-corrupted + 55
   reconstructed-but-clean (31,359 total, 99.8% corrupted, not literally
   100%); 113 non-reconstructed-but-corrupted + 7,676 non-reconstructed-and-clean
   (7,789 total, 98.6% clean, not literally 100%); 31,417 total corrupted
   (80.3%), unchanged from and consistent with every other "31,417"/"35,951"
   figure already used elsewhere in the paper -- only the specific
   clean/reconstructed sub-breakdown sentence was wrong, not the paper's
   headline corpus-wide corruption estimate.
9. **(g) Reference author name corrected**: `build_references_bib.py`'s
   `prasad2024prakriya` entry had `"author": "Prasad, Ambuda"`, rendering
   as "Ambuda Prasad" in the compiled PDF. Verified against ACL Anthology
   directly (fetched the paper, not just the metadata page): the author is
   Arun Prasad; "Ambuda" is the project name and email domain
   (`arun@ambuda.org`), not part of the person's name. The manuscript's own
   hand-written References section already said "Prasad, A." correctly --
   only the auto-generated `references.bib` (and therefore only the compiled
   PDF, not `manuscript_v15.md`) had the error.
10. **(h) LSK battery provenance sentence added to §5.1.** Previously
    unstated. Per the author (exact recollection uncertain): the 80 items
    are drawn from the sandhi chapter (*sandhi-prakaraṇa*) of the
    *Laghu-Siddhānta-Kaumudī*, sourced from a scanned PDF edition on arXiv.
    No specific arXiv identifier is recorded in this repository; if a
    precise citation is wanted, that identifier needs to be tracked down
    and added.

**On reviewer item (a) (single-annotator precision, no agreement study)**:
not addressed by editing the paper. The author's plan instead is a
community web-validation tool: present each adjudicated candidate (with the
author's attestation note and a link to supporting material on
ashtadhyayi.com) to volunteer/expert reviewers blind to which engine
produced it, collecting a thumbs up/down per judgment (optionally with
reviewer credentials). Not yet built; format to be finalized after the
items above are through review. In the meantime, Devanagari-rendered
adjudication worksheets were prepared for the author to send directly to
specific experts by email as an interim, smaller-scale check --
see `release/output/*_adjudication_devanagari.csv`.

## Changelog: v13 → v14

A display-name-only rename, requested by the author: "Vidyut-sim" (our
rule-table simulator built from vidyut-sandhi's published rules, §2.4)
became "LUT-based" everywhere it appears as a results label -- table
headers, column headers, and inline mentions of its measured scores.
Rationale: the tool's results reflect the single-shot lookup-table approach
and the specific rules vidyut-sandhi happens to publish, not a claim about
the Vidyut project itself, which never intended its published rule table to
be used as a standalone forward joiner; repeating the "Vidyut" name next to
every mediocre/poor score risked reading as an unfair judgment of that
project. The provenance explanation itself is unchanged and still names
vidyut-sandhi explicitly (§2.4's "Missing forward-join APIs" bullet, the
tool survey in §2, the References entry) -- only the repeated results-table
label changed, not the transparency about where the rule table came from.

Renamed in: `manuscript_v14.md` and `main.tex` (13 and 7 occurrences
respectively, one of which in each was a possessive construction --
"Vidyut-sim's single-shot rule application" -- reworded to "the LUT-based
simulator's single-shot rule application" rather than left as the
grammatically awkward "LUT-based's"); the engine-name constants in
`build_lsk_full_results.py`, `build_lsk_sample_tex.py`, `build_recall_comparisons.py`,
`build_cross_benchmark_precision.py`, `build_lsk_recall_summary.py`,
`build_precision_worksheet.py`, and `build_lsk_precision_summary.py`; the
`"Vidyut-sim"` dict key in `dump_real_corpus_candidates.py` and
`dump_ashtadhyayi_candidates.py` (both raw JSON caches regenerated after,
confirmed same underlying values under the new key); and the `engines`
column text (display-only, not a lookup key) in all three committed
adjudication worksheets, `{lsk,real_corpus,ashtadhyayi}_precision_adjudication.csv`
(confirmed identical row counts and `attested` distributions before and
after, i.e. a pure text substitution with no data change). Internal
identifiers that were never paper-facing -- `vidyut_result` (JSON field
name), `vidyut_lsk_results.json` (filename), `vidyut_join`/`vidyut_join_padas`
(Python function names) -- were deliberately left unchanged to avoid
unrelated churn; see each affected script's docstring.

Full pipeline re-run after the rename: Table 1 still 400/400 exact match,
all Recall/Precision numbers byte-identical to v13 under the new label,
`main.tex` recompiles clean to 15 pages.

## Changelog: v12 → v13

A terminology and methodology correction, prompted by the author noticing
that the paper introduces Precision and Recall as the two metrics for
evaluating multi-candidate output (§2.2), but the results tables never
actually reported either by name: the measured recall metric was labeled
"Coverage" throughout (Table 1's summary, Table 2, Table 3), overloading a
term also used elsewhere for a genuinely different concept (sūtra/rule
coverage, §5.3); and Precision was reported exactly once, as "Purity"
(97.8%), computed only for this paper's own oracle candidate-generation
harness on its own synthetic 94-candidate space, never against any of the
five surveyed tools' actual output.

Changes made:

1. **"Coverage" renamed to "Recall" everywhere it was functioning as the
   §2.2 recall metric**: Table 1's summary and full table, Table 2 (now
   "Cross-Benchmark Recall Comparison", was "...Accuracy Comparison"),
   Table 3 (now "Comparative Recall by Boundary Type", was "...Accuracy by
   Boundary Type"), and the surrounding prose in §2.2, §2.3, §5.1, §5.4,
   §5.5, and the Conclusion. "Coverage" is now reserved for genuine rule/sūtra
   coverage (§1's three-axis framing, §2.4, §5.3's cumulative sūtra-coverage
   analysis, §5.5's "rule-coverage gap" note) — a real, different concept
   from recall that the paper also needs, so this is a disambiguation, not a
   blanket find-and-replace. Table/script internals (file names, variable
   names like `lsk_recall_summary.md`) were **not** renamed to avoid an
   unrelated churn across every script that imports them; only rendered,
   user-visible strings (headers, captions, prose) changed. See each
   affected script's docstring for a pointer back to this note.
2. **Formal definition of "attested" added to §2.2**: a candidate is
   attested if it is licensed by at least one applicable Pāṇinian sūtra for
   the boundary, including cases where the grammatically correct output
   involves no visible transformation, or differs from a specific gold
   target only in orthographic convention (spacing, avagraha notation)
   rather than grammar.
3. **Precision computed for all five surveyed tools** on the LSK battery
   (not just this paper's own harness), using the definition above:
   `release/scripts/build_precision_worksheet.py` extracts every candidate
   any engine returned that does not exactly match its item's gold form
   (170 unique word-pair/candidate combinations across the five engines);
   each was manually classified attested/non-attested by the author,
   citing the governing sūtra where applicable, in
   `release/output/lsk_precision_adjudication.csv` (released alongside the
   paper for independent audit). `release/scripts/build_lsk_precision_summary.py`
   computes final per-engine precision from that worksheet; results:
   Samsaadhanii 89.4% (93/104), sanskrit_parser 53.3% (113/212), Sanskrit
   Heritage 85.0% (68/80), Vidyut-sim 65.0% (52/80), Panini Engine 87.5%
   (70/80). A new "Precision summary" table (§5.1, Table 2 in the compiled
   PDF) reports this; `build_lsk_precision_summary_tex.py` renders the LaTeX
   version. Both scripts are wired into `run_pipeline.sh` Stages 8 and 9.
   (This item originally scoped Precision to the LSK battery only, judged
   tractable given the battery's size; item 3b below extends it to the
   other two benchmarks, and the headline ranges quoted in the Abstract/
   Conclusion reflect that extended scope, not this item alone.)
3b. **Precision extended to the Real-Corpus and Aṣṭādhyāyī benchmarks**
   (author's explicit follow-up request: "weren't you also going to give
   me a csv with all the other benchmark datasets we report on too?").
   These two datasets have no per-item candidate cache the way the LSK
   battery's `benchmark/*_lsk_results.json` files do —
   `evaluate_single_vs_cascade.py` and `evaluate_ashtadhyayi_corpus.py`
   compute every candidate live but only ever persisted aggregate ok/total
   counts. Two new scripts close that gap by importing each evaluation
   script as a module (reusing its exact join functions and engine
   initialization, not reimplementing them) and dumping every candidate to
   JSON: `benchmark/dump_real_corpus_candidates.py` →
   `real_corpus_precision_raw.json`, `benchmark/dump_ashtadhyayi_candidates.py`
   → `ashtadhyayi_precision_raw.json`. Both were verified, before any
   worksheet was built from them, to reproduce Table 2's already-published
   Recall numbers exactly (Real-Corpus: 78.2/93.7/59.0/54.4/55.6%;
   Aṣṭādhyāyī External: 56.1/30.3/30.3/27.3%; Internal: 28.0/13.3/15.3/12.7%)
   — so the extraction pipeline is trustworthy independent of the new
   Precision numbers it also produces.

   `release/scripts/build_precision_worksheet_realcorpus.py` and
   `build_precision_worksheet_ashtadhyayi.py` extract every non-gold
   candidate into adjudication worksheets: 436 rows (Real-Corpus) and 611
   rows (Aṣṭādhyāyī), a combined 1,047 — roughly 6x the LSK worksheet's
   170 rows, consistent with the author being warned of this scale
   up front and confirming "both datasets, full scope" anyway. Unlike the
   LSK worksheet's first pass, no row was pre-filled by a mechanical
   heuristic even for literal no-sandhi concatenations: the LSK worksheet
   showed roughly 1-in-7 of those auto-classified rows were actually
   attested on manual review (e.g. "no visible change" being itself the
   correct optional-rule output), so at this larger scale every row was
   left blank for full manual adjudication rather than trusting the
   heuristic at all. The author adjudicated all 1,047 rows, citing a
   governing sūtra per verdict, in
   `release/output/real_corpus_precision_adjudication.csv` and
   `ashtadhyayi_precision_adjudication.csv` (both released for independent
   audit). One transcription error was caught during review before being
   merged (a one-character typo in a candidate string for
   `citragrIvaH`+`uvAca`, verified against the source JSON and corrected
   by the author before the final merge).

   `build_precision_summary_realcorpus.py` and
   `build_precision_summary_ashtadhyayi.py` compute final precision from
   these worksheets. Results: Real-Corpus — Samsaadhanii 89.5%
   (306/342), sanskrit_parser 78.7% (436/554), Sanskrit Heritage 80.8%
   (193/239), Vidyut-sim 72.0% (172/239), Panini Engine 86.2% (206/239).
   Aṣṭādhyāyī Overall — Samsaadhanii 43.6% (161/369), sanskrit_parser
   19.2% (106/552), Sanskrit Heritage 31.9% (90/282), Vidyut-sim 29.8%
   (84/282), Panini Engine n/a (not evaluated on this corpus, same gap as
   Table 2). A new "Cross-Benchmark Precision Comparison" table
   (`build_cross_benchmark_precision.py` / `build_cross_benchmark_precision_tex.py`, Table 6
   in the compiled PDF) reports all three benchmarks side by side with
   Table 2's Recall comparison, same benchmark-row and engine-column
   order. The Abstract/Conclusion's headline precision range (19.2%–89.5%)
   and §2.2's "1,217 candidates" total reflect all three benchmarks
   combined (170 + 436 + 611). Unlike the LSK-only finding, the extended
   data shows the specific *ranking* among tools is not fixed either:
   Samsaadhanii is highest precision on all three benchmarks, but the
   lowest-precision tool changes from sanskrit_parser (LSK, Aṣṭādhyāyī) to
   Vidyut-sim (Real-Corpus).

   The two dump scripts are wired into `run_pipeline.sh` as Stages 5c and
   6b (same `HERITAGE_PLATFORM_DIR` gate as the evaluation scripts they
   depend on); the two new summary scripts and the combined precision
   table are wired into Stages 8 and 9 alongside the LSK ones.
4. **Removed the oracle's self-referential "Purity" claim** (97.8%,
   §3.2.1) and its restatement in the Conclusion. It measured whether this
   paper's own harness generates a clean candidate set from its own
   4-flag combinatorial design, a different and much easier question than
   whether the five *surveyed* tools' actual output is precise, and with
   (3) now answering the real question directly, the self-referential
   number no longer added anything and risked being read as a substitute
   for it. §3.2.1 is retitled "Empirical Oracle Compactness Analysis" and
   keeps its still-relevant Compactness finding (candidate-set size: 66/80
   items collapse to exactly one candidate, average 1.18); only the Purity
   bullet is removed.
5. **Worksheet adjudication status**: all three worksheets are complete --
   170 (LSK), 436 (Real-Corpus), and 611 (Aṣṭādhyāyī) candidates, 1,217
   total, every row carrying an attested/non-attested verdict and a
   citation. The LSK worksheet went through two passes: a first pass
   where mechanically auto-classified rows (literal no-sandhi
   concatenations) carried only a generic placeholder note, and a second
   where the author added real grammatical citations to those rows
   without changing any verdict (confirmed by diffing the two passes'
   `attested` columns before merging). The two later worksheets skipped
   that first pass entirely, per the note in item 3b above.

## Changelog: v11 → v12

A provenance correction, prompted by the author asking directly whether
Samsaadhanii was tested via "the official and latest pip package." The pip
package (`sandhi`, PyPI) turned out to be genuinely the latest version from
the live PyPI index, not stale, but **not an official University of
Hyderabad artifact** — it's a third-party Python port by Hrishikesh
Terdalkar of the original Perl module (`github.com/samsaadhanii/scl`,
maintained by Prof. Amba Kulkarni's UoH team). Confirmed via `uv.lock`
(`source = registry, pypi.org`, no `direct_url.json`) and PyPI's live JSON
API (release history `[0.1.0, 0.1.1, 0.1.2, 1.0.0]`, nothing newer).

Before deciding whether to rerun the benchmark against the official Perl
codebase, we found the real API in the official source
(`sandhi/web_interface/sandhi_json.cgi` in the samsaadhanii/scl repo) and
queried the live official server (`sanskrit.uohyd.ac.in`) directly with the
exact three word pairs `apavaada.py`'s bug report cites. All three
returned the identical erroneous vowel-duplication output as the Python
port (e.g. `adhvaryuḥ` → `adhvaryuiḥ`, matching exactly). This means the
defect is not a porting artifact — it reproduces against the official
implementation itself — so a full rerun against the official codebase was
judged unnecessary for this specific finding; the numbers would not change
for this defect. No other divergence between the port and the official
tool was tested.

Changes made:
1. **§2's tool list and a new §2.4 bullet** now state that Samsaadhanii is
   accessed via a third-party Python port, not an official UoH package.
2. **§5.6 retitled and rewritten** ("A Verified Defect in Samsaadhanii's
   Ṣatva-Substitution Rule", was "...in the Samsaadhanii Python Wrapper")
   to name the port explicitly and add the live-server confirmation
   paragraph. Bug-report attribution corrected from a generic "Samsaadhanii
   maintainers" to the actual University of Hyderabad team, since the
   defect is now known to be upstream, not port-specific.
3. **New reference added** (`terdalkarsandhi` in `build_references_bib.py`)
   for the `sandhi` package, distinct from the existing official
   `samsaadhanii/scl` reference (kept, since it's still the origin of the
   rules being tested).
4. **Table column headers left unchanged** ("Samsaadhanii", not renamed to
   e.g. "Samsaadhanii-port") — unlike Vidyut-sim, which runs an independent
   simulator we built ourselves, this port runs a faithful translation of
   the real algorithm (confirmed by the matching bug), so the tool identity
   in the tables is accurate; only the provenance/access-method prose
   needed correcting, following the same pattern as Heritage's
   local-install caveat in §2.4.

## Changelog: v10 → v11

An editorial pass on writing style and two structural table changes, per
direct author feedback on the v10/LaTeX drafts:

1. **Removed all em dashes** from both `manuscript_v11.md` and `main.tex`
   prose (parenthetical asides rewritten with commas/colons/periods).
   Number and section ranges (e.g. `2010–2024`, `\S2.2--2.3`) keep en dashes;
   only em-dash-as-punctuation was in scope.
2. **Removed comparative "previously X%, now Y%" and "earlier draft said"
   language throughout** (§5.4's and §5.5's reproducibility/gap-analysis
   notes, §5.2.3's sūtra-distribution intro). Readers never saw a prior
   draft, so framing findings against one is noise, not information.
3. **Removed narration of this project's own (already-fixed) internal
   bugs**, keeping only third-party tool defects (Samsaadhanii's
   `apavaada.py`, the DCS exporter) as genuine findings. §5.6.1
   (sanskrit_parser encoding bug, our harness) and §5.6.3 (duplicate-row
   defect, our dataset script) are removed entirely; §5.6.2 is promoted to
   §5.6 standalone. §2.4's Heritage CGI-fallback discussion and Appendix
   A's "previously undeclared... now closed" sentence are trimmed/removed
   the same way — once something is fixed, the paper states the current
   methodology, not its history.
4. **Reworded the Heritage/Vidyut-sim cascading-boundary finding** to
   attribute the gap to single-output *architecture* generally (with
   Heritage and Vidyut-sim as examples), not to the tools as if personally
   weak, and added two verified concrete mismatch examples (LSK035,
   LSK026) to the Gap Analysis prose, cross-checked directly against the
   `*_lsk_results.json` caches rather than reconstructed from memory.
5. **Fixed an unsupported "Java bindings" claim** in §2.4 (no evidence any
   of the five tools touch Java; confirmed via dependency-metadata and
   repo-wide search) — reworded to name the Sanskrit Heritage Platform's
   OCaml toolchain specifically, the one genuine heavy-dependency case.
6. **Engine column order standardized** (Samsaadhanii, `sanskrit_parser`,
   Sanskrit Heritage, Vidyut-sim, Panini Engine) across Table 1, the
   coverage summary, Table 2, and Table 3 — previously Table 1 led with
   `sanskrit_parser` while Table 2/3 led with Samsaadhanii.
7. **Table 2 and Table 3 transposed to engines-as-columns**, matching
   Table 1's orientation (was: engines as rows, benchmarks/boundary-types
   as columns). `build_recall_comparisons.py` and `build_recall_comparisons_tex.py`
   gained `table2_rows()`/`table3_rows()`/`engine_header_names()` for this;
   the LaTeX versions needed `\resizebox` on both (Table 3 grew from 4 to 6
   columns).

Side finding (not a paper change): confirmed `sandhi` (Samsaadhanii) is a
fully self-contained pip package with no external dependency, while
`heritage`'s local-install requirement is real — its wrapper silently
falls back to a network CGI endpoint without a separately-built OCaml
`Heritage_Platform` tree on disk, per `heritage/heritage.py`'s
`valid_installation()`/`set_method("web")` logic.

## LaTeX submission package (01-joiner/paper/submission/)

This is the actual submission. Its prose (`main.tex`) is hand-written
directly in LaTeX -- it was originally ported from `manuscript_v15.md`, but
is now maintained independently; the markdown draft is not regenerated from
it and is not part of this release. Only the data-driven parts (six tables,
the recall summary, two precision
summaries, and the bibliography) are generated, by eight sibling scripts to
the ones above: `build_references_bib.py` (→ `references.bib`),
`build_lsk_recall_summary_tex.py`, `build_lsk_precision_summary_tex.py` (→
`lsk_precision_summary.tex`; reads the manually-adjudicated
`release/output/lsk_precision_adjudication.csv` via
`build_lsk_precision_summary.py`'s `collect()`, so it is not regenerable from
caches alone -- see the v12 → v13 changelog above),
`build_lsk_sample_tex.py` (mechanically selects ~6 illustrative rows from
the 80-item LSK battery rather than reproducing all 80 -- see that script's
module docstring for the exact selection rule; the full table stays at
`release/output/lsk_full_results.md`), `build_dcs_triage_table_tex.py`,
`build_recall_comparisons_tex.py` (→ `cross_benchmark_recall.tex`, `recall_by_boundary_type.tex`),
`build_cross_benchmark_precision_tex.py` (→ `cross_benchmark_precision.tex`; same
not-regenerable-from-caches-alone caveat, this time against the
Real-Corpus and Aṣṭādhyāyī adjudication worksheets), and (new in v15)
`build_sutra_coverage_by_engine_tex.py` (→ `table_sutra_coverage.tex`).
`run_pipeline.sh` Stage 9 runs all eight and then compiles with
`xelatex → bibtex → xelatex → xelatex`, skipping gracefully with a warning
if `xelatex`/`bibtex` aren't on `PATH`. Confirmed byte-identical against the
official 2026 ISCLS template
(`https://iscls.github.io/assets/files/{iscls.tex,scl.sty,acl.bst,iscls.bib}`,
which our own `main.tex`/`references.bib` were originally named after and
derived from before being renamed for venue-neutrality -- see `main.tex`'s
own header comment)
before any edits -- `main.tex`'s prose additions and the eight scripts
above are the only changes to that template. Compiles clean to 16 pages
(well under the 20-page limit) with zero LaTeX errors, no undefined
citations/references, and no overfull/missing-character warnings as of this
writing; verified by rendering select pages to PNG and reading them, not
just checking the exit code.

## Changelog: v9 → v10

Addresses five reviewer-style critiques on the v9 draft — no new computation
involved, only text/citation additions and a naming fix plus real dependency
pinning:

1. **Dependency versions moved to a new Appendix A**, not the main body (§4/§5
   were already long). Records exact installed versions for all five engines'
   supporting packages (`sanskrit-parser` 0.2.6, `vidyut` 0.4.0, `sandhi` 1.0.0,
   `heritage` 1.1.0, plus `indic-transliteration`, `pandas`, `xlrd`), and
   separately notes the two components that don't fit normal package
   versioning: the local Sanskrit Heritage Platform (OCaml, not a git checkout
   — recorded by install-directory date, 2026-07-02) and Panini Engine (a
   commercial REST API with no version number — recorded by query date: LSK
   battery 2026-07-11, real-corpus 2026-07-09). `sandhi` and `heritage` were
   installed but absent from `pyproject.toml`/`uv.lock` entirely; both are now
   pinned there (`uv lock` + `uv sync` re-run and verified against the existing
   venv — this also surfaced that `matplotlib`, `pandas`, `xlrd`, and
   `indic-transliteration` were installed but undeclared too, since `uv sync`
   silently pruned `matplotlib` and its transitive deps on the first re-lock;
   all four are now declared in `pyproject.toml` directly, matching their
   actual direct imports in `benchmark/evaluate_single_vs_cascade.py`,
   `benchmark/build_comprehensive_corpus.py`, and
   `benchmark/run_and_save_lsk_json.py`).
2. **Corpus-selection rationale added to §5.2.1.** No original documented
   rationale existed anywhere in the repo; confirmed with the author it was
   primarily genre-diversity (Vedic ritual prose / classical narrative prose /
   technical treatise / devotional verse) plus availability of complete,
   richly-annotated CoNLL-U exports in the DCS — not an exhaustive or
   statistically representative sample of Sanskrit literature, and the text
   now says so explicitly.
3. **Length-2 restriction in §5.5 now has an explicit methodological
   justification and a limitation caveat**, rather than silently differing in
   scope from §5.2.3's full-corpus (2–20 word) analysis. The justification:
   Table 3's gold-set scoring needs one clean boundary per test case, and
   extending to longer sentences would require decomposing them into
   sequential per-boundary judgments where a single-output tool's resolution
   of boundary N can depend on how it resolved boundary N−1 — a different,
   more complex evaluation design. The caveat: sentence-medial/-final position
   effects on accuracy are explicitly flagged as untested.
4. **SandhiKosh citation added.** It was used as a primary data source
   throughout §5.3/§5.3.1 but missing from References — added as Bhardwaj,
   Gantayat, Chaturvedi, Garg, & Agarwal (2018), LREC 2018,
   `aclanthology.org/L18-1712` (verified via web search, not recalled from
   memory), with an inline citation at its first mention in §5.3.
5. **"Vidyut" renamed to "Vidyut-sim" in every results-reporting location** —
   Table 1's two headers, Table 2's and Table 3's row labels, and both
   gap-analysis prose mentions in §5.5 (8 spots total, found via a full grep
   audit rather than the smaller set originally estimated). Left unchanged
   everywhere the real `vidyut-sandhi` crate or the Vidyut project itself is
   being discussed (Abstract, §2.4 twice, §5.3.1, References). A one-sentence
   clarification of what "Vidyut-sim" means is added just above Table 1's
   coverage summary, its first appearance. `build_lsk_full_results.py`,
   `build_lsk_recall_summary.py`, and `build_recall_comparisons.py` were all
   updated to render "Vidyut-sim" so regenerating from scratch reproduces this
   rename automatically rather than requiring another manual patch; the LSK
   coverage-summary parser regex in `build_recall_comparisons.py` needed a fix too
   (its engine-name character class didn't include `-`, so it silently failed
   to match the renamed row). `run_pipeline.sh`'s final verify call now points
   at `manuscript_v10.md`. Re-verified: Table 1 is 400/400 exact against v10;
   Table 2/3's regenerated output matches the manuscript's embedded tables
   cell-for-cell.

A sixth idea (a new section contrasting this paper's methodology against
SandhiKosh's) was proposed but not added — SandhiKosh is a splitter benchmark
and this is a joiner benchmark, so a formal head-to-head isn't apples-to-apples;
recommended instead as a short paragraph noting the genuine lineage (this
paper reuses SandhiKosh's Aṣṭādhyāyī source but adds real-corpus/DCS data,
cascade analysis, and a fifth engine) if and when the author wants it.

## Changelog: v8 → v9

Closes out every open item from the v8 review except one (Panini Engine's
LSK-battery figure, which needs a live API key nobody has supplied yet — see
below). Unlike v7→v8, this round involved actual new computation, not just
reassembly, so it's summarized by item rather than by script:

1. **§5.2.3's numbers were computed and inserted, hedge removed.**
   `release/scripts/build_sutra_distribution.py` needed two real fixes first:
   its self-test (checking every `sutra=` string against the live rule
   registry rather than a hand-typed list) caught that a manual count had
   missed `apavada.py`'s 14 rules entirely (they're constructed with
   positional, not keyword, arguments) — the registry actually has 55 rule
   objects / 37 distinct sutra strings, not 41/32. The parser was also
   rewritten to extract sutra-shaped tokens directly by regex rather than
   tokenizing-and-validating every fragment, after it choked on a format
   (`"6.1.89 (class)"`) the hand-enumerated composite list hadn't covered.
   Once fixed: **162,186 boundaries, 31/36 registry sutras fired, 50.5%
   no-sandhi** — an exact match to the numbers already published in §5.3,
   which had no reproducing script until now. LSK: 77 boundaries (not the
   stale log's 79 — two rows collapse under the canonical (words, gold)
   dedup key since LSK022/074 and LSK048/049 are deliberately duplicate word
   pairs with different gold targets), 85.7% single-rule / 13.0% cascade /
   1.3% no-sandhi.
2. **Canonical dedup and schema handling extracted into `dataset_common.py`**,
   used by `build_sutra_distribution.py`. Key = `(words, gold)`, not
   `Y_mask`/`source_file` (that pair is forensic evidence for *why*
   duplicates exist, not the definition of one). Whole-sentence dedup (not
   the length-2-only dedup Table 3 uses) is the correct granularity for a
   corpus-wide frequency claim: it removes the same extraction-bug artifact
   without flattening genuine repetition of common boundaries across
   distinct sentences. Not yet wired into `benchmark/plot_sutras.py` /
   `plot_boundaries.py`, which still have their own inline, narrower
   (words-only) dedup — flagged, not fixed, since that means editing
   canonical pipeline scripts.
3. **§3.2.1's compactness/purity claim is now backed by a working script.**
   `s_valid_metric.py` had a `SyntaxError` (stray escaped quotes in an
   f-string) and never computed the purity half at all. Fixed and extended:
   reproduces 66/80 (82.5%) single-candidate, 92/94 (97.9%) pure exactly,
   and independently rediscovers the same two "impure" candidates the prose
   already named (`kavI`+`etO`, `sADU`+`imO`, the dual-noun pragṛhya cases).
   Saved to `benchmark/s_valid_metric_results.json`.
4. **New Figure 1**: a cumulative sutra-coverage comparison
   (`release/scripts/plot_sutra_coverage_comparison.py`,
   `paper/figures/sutra_coverage_comparison.png`), added to §5.3. Real-corpus
   text reaches 90% boundary coverage with 15 of its 31 active sutras; the
   Ashtadhyayi Sandhi Corpus needs 175 of its 203. Uses the corpus's own
   `sutra` annotation for the Ashtadhyayi side (203 SandhiKosh-sourced
   targets), not a re-trace through our own 36-rule registry (which would
   only find 29/36 and measures a different thing — how well our joiner
   aligns with the corpus, not the corpus's designed coverage). Palette
   validated with the dataviz skill's `validate_palette.js` (2-color
   categorical, light mode: full pass).
5. **§5.6.3/§5.8 duplicate-row language rewritten.** The dedup was already
   complete and already backing every accuracy figure in the paper — the
   "will be fixed... before released publicly" framing was describing a fix
   to `build_corrected_datasets.py`'s root cause that isn't actually
   necessary, since evaluation-time dedup via the canonical `(words, gold)`
   key is sufficient and already applied everywhere. Revised to state plainly
   that both raw and deduplicated datasets are released side by side, by
   design, not pending anything.
6. **§5.5's Panini Engine "not yet investigated further" language removed.**
   Panini Engine is a closed commercial API; the paper has no way to inspect
   why it shows an inverse accuracy profile from Heritage/Vidyut, and
   investigating it isn't this paper's job. Reworded to report the finding
   without implying unfinished analysis.
7. **Upstream bug report language reworded** (DCS exporter defect, §5.2.1;
   Samsaadhanii wrapper defect, §5.6.2) to state plainly that these are
   documented for asynchronous upstream reporting, not a gate on this paper.

8. **[Resolved after initial v9 draft] Panini Engine's LSK-battery figure is
   now live-verified, no API key needed.** The "missing credential" framing
   above was wrong on two counts: the endpoint accepts unauthenticated
   requests (confirmed by a successful live call), and a fresh 80-item run
   surfaced a real bug in `panini_engine_join.py`, not in Panini Engine
   itself — it round-tripped every word through IAST before querying the
   API, and the API's IAST parser mis-splits aspirate digraphs
   (`dh`/`ch`/`bh`/`th`/`gh`/`kh`/`jh`/`ph`) into two separate consonants
   (e.g. `madhu` → `मद्हु` instead of `मधु`), corrupting any result
   containing one. Confirmed by direct testing: the same query with SLP1 or
   Devanagari input (both natively accepted) returns the correct result. The
   fix — send SLP1 directly, which is this project's own canonical encoding
   anyway, so the IAST round-trip was never necessary — plus stripping a
   trailing ZWNJ (U+200C) the API's Devanagari output emits after certain
   word-final consonants, took coverage from a raw, uncorrected 58.8%
   (47/80) to **66/80 (82.5%), an exact match to the previously-published
   figure**. That number was correct all along; it just had no reproducing
   script or cache anywhere in this repo until now. Real-corpus Panini data
   (Table 2/3) was independently checked and found *not* to have this
   defect — it was built from Devanagari input from the start (via
   `panini_extract_2word_entries.py`), never routed through the buggy IAST
   path, so no rerun was needed there. `benchmark/panini_engine_join.py` and
   `benchmark/panini_engine_lsk_results.json` are both updated; the stale
   root-level cache (`01-joiner/panini_engine_lsk_results.json`, the old
   57/80 figure) has been deleted. Table 1's reproducibility note has been
   updated accordingly — no caveat remains.

## Changelog: v7 → v8

`manuscript_v8.md` was assembled from `manuscript_v7.md` by
`release/scripts/assemble_manuscript_v8.py` — a script, not a hand edit, so
the change is itself reproducible and auditable. It changed exactly three
things, each traceable to a specific verification script:

1. **Table 1** (full 80-row LSK battery) was regenerated from
   `build_lsk_full_results.py`'s output. This corrected 14 cells where v7 marked only
   one of several candidates that normalize-equal to gold with ✅ and
   demoted the rest to 🔹, contrary to §5.1's own stated scoring rule (no
   aggregate percentage changes — these rows already counted as correct
   some other way). The Panini Engine column was deliberately **not**
   regenerated (its only cache is stale, see gap #1) and is carried over
   from v7 verbatim, with a note added under the table saying so.
   Re-verified with `verify_lsk_full_results_against_manuscript.py paper/manuscript_v8.md`:
   394/400 cells now match the regenerated source exactly, 6/400 differ only
   in cosmetic rendering, 0/400 are substantive.
2. **Table 2** (Cross-Benchmark Accuracy) was regenerated from
   `build_recall_comparisons.py`'s output. This corrected two cells that
   disagreed with Table 1 / the underlying cache for no stated reason:
   Sanskrit Heritage LSK-Battery (52.5% → 81.2%) and Samsaadhanii
   LSK-Battery (90.0% → 92.5%). Panini's LSK-Battery cell was, again,
   deliberately left as v7's published 82.5% rather than swapped for the
   stale cache's 71.2%.
3. One sentence was appended to §5.8 pointing at this `release/` package.

Table 3 and the §5.2.2 DCS triage table were regenerated and compared to v7
as well, byte-identical, so left untouched.

**What v8 did not fix** (still open, listed in "Known gaps" below): Panini
Engine's LSK-battery number remains unverified; `s_valid_metric.py` still
can't run; §5.2.3's sūtra-distribution numbers are still withheld pending
rerun; the DCS/Heritage/Panini external dependencies are still
machine-specific. v8 is a more internally-consistent draft, not a fully
reproducible one yet — see "Bottom line" at the end of this document.

## Quick start

```bash
cd release
./run_pipeline.sh          # regenerates what it can, uses caches for the rest
cat output/recall_comparisons.md
```

Set `FORCE=1 ./run_pipeline.sh` to force-regenerate every stage that has its
external dependency available, ignoring existing output files. See
"External dependencies" below before doing this — most people reproducing
this paper will only have the DCS corpus and Heritage local install, not a
Panini Engine API key, so full regeneration from a bare clone isn't possible
end-to-end; the pipeline is designed to degrade gracefully to cached data.

## Directory map

- `01-joiner/benchmark/` — canonical scripts and data live here (unchanged by
  this release package; this document only *points at* them).
- `01-joiner/src/sandhi_joiner/` — this project's own multi-variant joiner,
  used both as evaluation infrastructure and, in `§4.1`, as the harness that
  categorizes each boundary as single-rule/cascading/no-sandhi.
- `release/scripts/` — **new** scripts written for this release package to
  close gaps where no script in `benchmark/` currently produces a number the
  paper cites (see "Known gaps" below). Everything else is a pointer to an
  existing `benchmark/*.py` script, not a copy. Includes `build_lsk_full_results.py`
  (full LSK table). Two scripts from the markdown-drafting era,
  `verify_lsk_full_results_against_manuscript.py` (diffed the generated
  table against a manuscript draft) and `assemble_manuscript_v8.py`
  (produced v8 from v7), are no longer part of the active pipeline now that
  the markdown manuscript is not part of the release -- kept in this
  project's own history for anyone who wants to see how earlier drafts were
  mechanically corrected, not shipped in the public reproduction package.
- `release/output/` — generated by `run_pipeline.sh`; final rendered tables
  land here.
- `release/datasets/` — curated copies of exactly the data files the paper
  cites and releases (§5.8) — the gold LSK battery, the four real-corpus
  datasets and their n2-dedup subsets, the Aṣṭādhyāyī Sandhi Corpus, and the
  DCS triage artifacts — with everything exploratory/dead deliberately left
  out. See `release/datasets/README.md` for the full list and what was
  excluded and why.
- `release/sources/` — local copies of external primary sources, not part of
  this project's own data. Currently: `vasu_ashtadhyayi/` and
  `vasu_siddhanta_kaumudi/`, Srisa Chandra Vasu's public-domain English
  translations of Panini's Ashtadhyayi and Bhattoji Dikshita's
  Siddhantakaumudi, used by `build_vasu_sutra_glosses.py` for the
  expert-review web app (not part of the paper itself — see "Post-v15: Vasu
  sutra-gloss extraction" above).

## External dependencies

| Dependency | Needed for | How to get it |
| --- | --- | --- |
| Raw DCS CoNLL-U corpus | §5.2 (DCS audit), §5.3 sūtra-trigger counts, real-corpus dataset construction | External to this repo. Hardcoded (not env-configurable) in `build_corrected_datasets.py`, `collect_dcs_mismatches.py`, `triage_all_mismatches_v2.py`, `verify_vocative_bug.py` as `/Users/awesome/projects/sanskrit/vidyut/data/raw/dcs/conllu/files`. Download DCS (Hellwig, 2010–2024, CC BY 4.0) and either place it at that exact path or edit the hardcoded `base_dir` in those four scripts. |
| Local Sanskrit Heritage Platform install | Any stage that scores the Heritage engine (Table 1, Table 2, Table 3) | `heritage` (PyPI) local-shell mode needs an actual OCaml build of the Heritage Platform on disk. Set `HERITAGE_PLATFORM_DIR` (default assumed: `<sandhi_paper_stack>/heritage-local/Heritage_Platform`). **If this wrapper falls back silently to the web CGI endpoint when the path is wrong** (§2.4) — verify with `HeritagePlatform(...).method == "shell"` before trusting output. |
| Panini Engine API key | Any stage that scores Panini Engine (Table 1, Table 2's real-corpus column, Table 3) | Commercial API, `paniniengine.com`. Set `PANINI_ENGINE_API_KEY`. Not required if you're happy using the checked-in `benchmark/panini_real_corpus_*_results.json` caches — but see "Known gaps": the LSK-battery cache is stale and has no working replacement checked in. |
| `heritage` and `sandhi` PyPI packages | Any stage touching Heritage or Samsaadhanii | **Not declared in `01-joiner/pyproject.toml`** (only `sanskrit-parser` and `vidyut` are). They're installed in the checked-in `.venv` but a fresh `uv sync` will not pull them. Run `uv pip install heritage sandhi` (or `pip install heritage sandhi` inside the venv) after `uv sync`. Also needed but undeclared: `pandas`, `xlrd` (used by `build_comprehensive_corpus.py` to read the SandhiKosh `.xls`), `indic_transliteration`. |
| `sandhi_joiner` itself | Everything | Installed editable via `uv sync` / the checked-in `.venv` (`pyproject.toml`, `uv.lock`). |

None of the local-only stages (dedup, Ashtadhyayi corpus scoring against the
four non-Panini engines, the boundary-type reconstruction, the latency
wrapper) need the DCS corpus or a network connection — they run against data
already checked into `benchmark/`.

## Manifest by manuscript section

### §3.2.1 — Empirical Oracle Compactness Analysis (82.5%/17.5% split)

| Item | File | Status |
| --- | --- | --- |
| Gold battery | `benchmark/lsk_gold_battery.jsonl` | Hand-curated, static input. |
| Compactness computation | `benchmark/s_valid_metric.py` | Runs cleanly as of this audit (2026-07-15) and reproduces 66/80 (82.5%) single-candidate / 92/94 (97.9%) pure exactly, including rediscovering the same two impure candidates the (now-removed) prose named. Saved to `benchmark/s_valid_metric_results.json`. An earlier pass of this manifest (and "Known gaps" item 4 below, not yet corrected as of this writing) called this script broken with a `SyntaxError` -- that was true at some prior point in this repo's history per the v9 → v10 changelog's fix note, but is not the current state; verified by running it directly, not by trusting either note. |

This section previously also cited a "Purity" figure in the manuscript
(97.8%, 92/94 candidates attested) computed from this paper's own oracle
candidate-generation harness -- note the harness's own script actually
reports 97.9% (92/94), a minor rounding/transcription mismatch against the
manuscript's 97.8% that was never reconciled. That claim was removed in v13
not because it was unreproducible (it is, per above) but because the author
judged it no longer useful once Precision was computed against the five
*surveyed* tools' actual output instead of this paper's own harness; see the
v12 → v13 changelog above and the §5.1 manifest entry below.

### §5.1 — LSK Gold Battery (Table 1)

| Item | File | Producing script | Status |
| --- | --- | --- | --- |
| Per-engine raw results (Heritage, Samsaadhanii, sanskrit_parser, Vidyut) | `benchmark/{heritage,samsaadhanii,sanskrit_parser,vidyut}_lsk_results.json` | `benchmark/run_and_save_lsk_json.py` | Working, local-only (needs Heritage local install). Reproduces Table 1's coverage summary exactly for all four engines: `release/scripts/build_lsk_recall_summary.py` verified this against the committed caches. |
| Panini Engine raw results | `benchmark/panini_engine_lsk_results.json` | `panini_engine_join.py --input lsk_gold_battery.jsonl --out panini_engine_lsk_results.json` | **Working, live-verified 2026-07-11.** No API key needed (confirmed unauthenticated access works). Fixed a real bug first: the script round-tripped every word through IAST before querying, and the API's IAST parser corrupts aspirate digraphs; sending SLP1 directly (natively accepted, and this project's own canonical encoding) fixes it. Reproduces 66/80 (82.5%) exactly. Old stale root-level cache (57/80, 71.2%) deleted. |
| Full 80-row multi-candidate table (the big table with ✅/🔹/❌ per engine, Devanagari, "additional candidates") | `release/output/lsk_full_results.md` | `release/scripts/build_lsk_full_results.py` (**new**) | **Now scripted, replacing hand assembly.** `generate_lsk_table.py` (the old candidate for this job) recomputes live rather than reading the JSON caches, and separately calls `heritage.HeritagePlatform()` with no `base_dir` (an uncorrected instance of §2.4's documented web-fallback footgun) — it was not used. `build_lsk_full_results.py` instead reads the same five JSON caches `build_lsk_recall_summary.py` uses, applies §5.1's own stated matching rule (whitespace-normalized, avagraha meaningful) mechanically, and renders Devanagari with a hyphen only for literal, unmodified word concatenation. Verified 400/400 exact match against the manuscript, all five engines. |
| Table 1 vs. markdown-manuscript verification (historical, no longer run) | *(was `release/output/lsk_full_results_verification.txt`)* | `release/scripts/verify_lsk_full_results_against_manuscript.py` | Diffed the generated table against the markdown manuscript's Table 1, cell by cell, during the v7→v15 drafting period. Last run: 302/400 cells matched exactly, 82/400 differed only in cosmetic rendering, 16/400 were substantive — see "Known gaps" item 9. Not part of the pipeline or the public release since the markdown manuscript no longer exists to diff against; `main.tex` is now the sole source of truth. |

**Recall-summary reproduction**: `release/scripts/build_lsk_recall_summary.py`
(reads the four JSON caches; flags the Panini gap explicitly rather than
silently using the stale number).

**Precision-summary reproduction** (new in v13): candidate-level manual
adjudication, not a pure function of the JSON caches. Extraction script
`release/scripts/build_precision_worksheet.py` reads the same five JSON
caches plus `benchmark/lsk_gold_battery.jsonl` and lists every returned
candidate that does not exactly match its item's gold form; the author
adjudicated each as attested/non-attested (citing the governing sūtra where
applicable) in `release/output/lsk_precision_adjudication.csv`, which is
released as a data file, not regenerated by the pipeline.
`release/scripts/build_lsk_precision_summary.py` computes final per-engine
precision from that worksheet, cross-checking every candidate against it
(raises `KeyError` if the worksheet is stale relative to the caches, rather
than silently skipping unattested candidates). Reproduces: Samsaadhanii
89.4% (93/104), sanskrit_parser 53.3% (113/212), Sanskrit Heritage 85.0%
(68/80), LUT-based 65.0% (52/80), Panini Engine 87.5% (70/80).

### §5.2 — DCS Audit (vocative/adverb defect, full mismatch triage)

| Item | File | Producing script | Status |
| --- | --- | --- | --- |
| Real-corpus datasets | `benchmark/datasets/real_corpus_{aitareya,hitopadesha,caraka,bhagavata}.jsonl` | `build_corrected_datasets.py` | Canonical, needs DCS corpus to regenerate. Contains the duplicate-row defect described in §5.6.3 (not yet fixed — see "Known gaps"). |
| Cycle-consistency mismatches | `raw_cycle_mismatches.json` (350,643 lines) | `collect_dcs_mismatches.py` | Canonical, needs DCS corpus. Source of the 8,812-mismatch figure. |
| Full triage, 11-category taxonomy | `benchmark/dcs_catch_all_triage_full.csv` (8,812 rows) | `triage_all_mismatches_v2.py` (**v2**, not v1) | Canonical, needs DCS corpus. **v1 (`triage_all_mismatches.py`) writes to the identical filename** — never run v1 after v2, it will silently clobber this file with stale methodology. |
| §5.2.2 category/count/% table | *(derived)* | `release/scripts/build_dcs_triage_table.py` (new) | Verified: reproduces all 11 rows and the 8,812 total exactly from the CSV above. |
| §5.2.1 vocative-bug verification (39,148/31,304/7,635/427/139/113 token counts) | stdout only | `verify_vocative_bug.py` | Needs DCS corpus; independent re-verification script, not re-run as part of this pipeline (stdout-only, no cached artifact to check against). |

### §5.2.3 — Sūtra and Rule-Type Distribution

**Explicitly marked "pending final reconfirmation" in the manuscript itself.**
`analyze_rules_cascades.py` → `analyze_rules_cascades.log` is stale (predates
the DCS-exporter fix and the reachability-filter removal). Not re-run by this
pipeline; needs DCS corpus and a decision from the paper author on whether to
publish precise percentages or keep the qualitative-only framing currently in
the draft.

### §5.3 — Aṣṭādhyāyī Sandhi Corpus (282 entries)

| Item | File | Producing script | Status |
| --- | --- | --- | --- |
| Source spreadsheet | `benchmark/datasets/sandhikosh/Rule-based Corpus and Literature Corpus.xls` | *(external curation, checked in)* | Static input. |
| Compiled corpus | `benchmark/datasets/ashtadhyayi_sandhi_corpus.jsonl` (282 entries: 132 external + 150 internal) | `build_comprehensive_corpus.py` | Working, local-only (needs `pandas`/`xlrd`, not DCS or Heritage). |

### §5.4 — Cross-Benchmark Recall (Table 2) + Precision (Table 6) and §5.5 — Boundary-Type Breakdown (Table 3)

| Item | File | Producing script | Status |
| --- | --- | --- | --- |
| Deduplicated n=2 datasets (239 distinct pairs) | `benchmark/datasets/real_corpus_*_n2_dedup.jsonl` | `build_dedup_n2_datasets.py` | Working, local-only, needs Stage-1 `real_corpus_*.jsonl`. |
| Boundary-type scoring, 4 of 5 engines (Samsaadhanii, sanskrit_parser, Heritage, Vidyut) | `benchmark/single_vs_cascade_results.txt` | `evaluate_single_vs_cascade.py` | Canonical, this **is** Table 3 for those four engines and, summed across the three categories, the Real-Corpus column of Table 2 for those four engines. Needs Heritage local install (no DCS, no network). |
| Ashtadhyayi scoring, same 4 engines | `benchmark/ashtadhyayi_corpus_results.txt` | `evaluate_ashtadhyayi_corpus.py` | Canonical, this **is** the Ashtadhyayi columns of Table 2. Needs Heritage local install. |
| Panini Engine, real-corpus + boundary-type | *(no producing script existed)* | `release/scripts/build_panini_realcorpus_boundary.py` (**new**) | **Gap, now filled.** Nothing in `benchmark/` scores Panini Engine against the deduplicated real-corpus set at all — `evaluate_single_vs_cascade.py` never calls it. This new script reconstructs it by joining the already-cached `benchmark/panini_real_corpus_*_results.json` against the dedup datasets using the *same* categorization/scoring logic as `evaluate_single_vs_cascade.py`. **Verified exact**: reproduces 45/110 single-rule, 53/61 cascading, 35/68 no-sandhi, 133/239 (55.6%) overall — matching Table 2/3 to the digit. Uses cached data only; does not call the live API. |
| LSK Battery column of Table 2 | *(same caches as Table 1)* | `release/scripts/build_lsk_recall_summary.py` | See §5.1 above — Panini's entry is a known gap; **also see "Known gaps" below, Sanskrit Heritage's Table 2 LSK figure does not match Table 1 or the underlying cache.** |
| Assembled Table 2 + Table 3 | `release/output/recall_comparisons.md` | `release/scripts/build_recall_comparisons.py` (**new**) | Combines all of the above. Verified against the manuscript: exact match on every cell **except** the two discrepancies noted below, which this script surfaces rather than hides. |
| Real-Corpus per-item candidates, 5 engines (new in v13) | `benchmark/real_corpus_precision_raw.json` | `benchmark/dump_real_corpus_candidates.py` (**new**) | Reuses `evaluate_single_vs_cascade.py`'s join functions via import (not reimplemented); folds in the already-cached Panini real-corpus results. Verified against Table 2's Real-Corpus row before use: 78.2/93.7/59.0/54.4/55.6% exactly. Needs Heritage local install. |
| Aṣṭādhyāyī per-item candidates, 4 engines (new in v13) | `benchmark/ashtadhyayi_precision_raw.json` | `benchmark/dump_ashtadhyayi_candidates.py` (**new**) | Reuses `evaluate_ashtadhyayi_corpus.py`'s join functions via import. Verified against Table 2's Aṣṭādhyāyī External/Internal rows before use: 56.1/30.3/30.3/27.3% and 28.0/13.3/15.3/12.7% exactly. Needs Heritage local install. |
| Real-Corpus / Aṣṭādhyāyī precision worksheets (new in v13) | `release/output/{real_corpus,ashtadhyayi}_precision_worksheet.csv` | `release/scripts/build_precision_worksheet_{realcorpus,ashtadhyayi}.py` (**new**) | Extracts every non-gold candidate from the two raw JSON caches above (436 and 611 rows). Fully manually adjudicated by the author; see the v12 → v13 changelog item 3b. |
| Real-Corpus / Aṣṭādhyāyī precision summaries (new in v13) | `release/output/{real_corpus,ashtadhyayi}_precision_summary.md` | `release/scripts/build_precision_summary_{realcorpus,ashtadhyayi}.py` (**new**) | Computes final per-engine precision from the adjudicated worksheets, cross-checked against the raw JSON caches (raises `KeyError` if a worksheet is stale relative to the caches). |
| Cross-Benchmark Precision Comparison, Table 7 in the compiled PDF (new in v13) | `release/output/cross_benchmark_precision.md` | `release/scripts/build_cross_benchmark_precision.py` (**new**) | Combines the LSK, Real-Corpus, and Aṣṭādhyāyī precision summaries into one table, same benchmark-row/engine-column order as Table 2. |

### §5.6.3 — Duplicate-row defect

Documented, not yet fixed in `build_corrected_datasets.py` per the manuscript
itself ("will be fixed... before the datasets are released publicly"). The
released `real_corpus_*.jsonl` files as checked in still contain the
duplicate rows; all accuracy figures in the paper already correct for this at
evaluation time via `build_dedup_n2_datasets.py` + gold-set scoring, not by
fixing the source file.

### §5.7 (formerly §5.7 latency, now §5.7 = old §5.8) — Released artifacts

**Removed in v15**: the former "Implementation Performance Note" (latency)
subsection is gone from the manuscript entirely, per the author's explicit
instruction, not merely corrected -- see the v14 → v15 changelog above,
item (g). `release/scripts/build_latency_stats.py` still exists (unused,
not wired into `run_pipeline.sh`) in case the measurement is wanted again
later; `release/output/latency_stats.txt` was deleted since nothing in the
paper cites it anymore. What follows is the (renumbered) Released Artifacts
manifest, formerly §5.8:

Per the manuscript: corrected LSK battery, four corrected real-corpus
datasets plus their `*_n2_dedup.jsonl` subsets, the full DCS mismatch triage,
and all evaluation scripts. DCS-derived data carries the DCS CC BY 4.0
license requirement (Hellwig, 2010–2024) — retain that attribution on
anything derived from `real_corpus_*.jsonl` / `dcs_catch_all_triage_full.csv`.

## Known gaps and discrepancies

These are real findings from auditing the current repo state against
`manuscript_v7.md`, not bugs in this release package. Flagging them here so
they don't get silently reproduced or silently "corrected" without the
author's sign-off.

1. **[Resolved, see v8→v9 changelog item 8]** Panini Engine's LSK-battery
   number originally had no reproducing cache — the only file on disk
   predated several fixes and gave 71.2% (57/80). Now live-verified at
   66/80 (82.5%), an exact match, after finding and fixing a real IAST-input
   bug in `panini_engine_join.py`.
2. **Table 2's Sanskrit Heritage LSK figure (52.5%, 42/80) does not match
   Table 1's coverage summary or the underlying cache (both 81.2%, 65/80).**
   This is a large discrepancy (not a rounding/methodology nuance) — most
   likely a stale number left in Table 2 from before the Heritage
   `base_dir` off-by-one fix described in §2.4/PIPELINE.md was applied to
   Table 1 but not ported to Table 2. Needs author review before the next
   draft.
3. **Table 1's Samsaadhanii figure (92.5%, 74/80) differs from Table 2's
   (90.0%, 72/80)** for the same battery. Smaller than #2 and plausibly
   intentional (e.g. a self-referential-row exclusion or an avagraha-scoring
   difference between the two tables), but not explained anywhere in the
   prose — worth a one-line footnote either way.
4. ~~`s_valid_metric.py` cannot run (`SyntaxError`)~~ — **stale as of
   2026-07-15**: it runs cleanly and reproduces §3.2.1's compactness claim
   exactly (see the §3.2.1 manifest entry above). Left here struck through
   rather than deleted, as a record that this manifest previously asserted
   something not re-verified before being written down.
5. **`generate_lsk_table.py` has its own uncorrected Heritage
   web-fallback bug** (bare `HeritagePlatform()`, no `base_dir`) — distinct
   from, and not covered by, the two fixes §2.4 documents. Its output also
   doesn't match any table currently on disk.
6. **Hardcoded, machine-specific absolute paths**: the DCS corpus location
   is hardcoded (not an env var) in four scripts; `generate_lsk_table.py`'s
   Heritage call has no path override at all. A true one-command
   reproduction from a bare clone on someone else's machine is not possible
   for the DCS- and Panini-dependent stages without either matching this
   machine's directory layout or editing those scripts.
7. **§5.2.3's sūtra-distribution numbers are explicitly marked pending
   reconfirmation** in the manuscript's own prose — not a packaging gap,
   just carried forward here so it isn't missed.
8. **`triage_all_mismatches.py` (v1) and `triage_all_mismatches_v2.py` share
   an output filename** — running v1 after v2 destroys the canonical v2
   output. `run_pipeline.sh` only ever invokes v2.
9. **[Fixed in v8]** Table 1, as published in v7, disagreed with the current
   LSK JSON caches in 16/400 cells (found by
   `verify_lsk_full_results_against_manuscript.py`). 14 of the 16 were the same
   failure mode: v7 marked only *one* of several candidates that all
   normalize-equal to gold with ✅ and demoted the rest to 🔹, even though
   §5.1's own stated rule ("matching under whitespace-normalized
   comparison") says every one of them should be ✅ (e.g. LSK035: `rAmo
   gacCati` and `rAmogacCati` both normalize to the same string and both
   should score correct, but v7 only marked one). This did not change any
   published aggregate percentage, but was an internal-consistency error in
   the table as typeset. The other rows (LSK018, LSK051, LSK061) showed
   genuine data drift — `sanskrit_parser_lsk_results.json` contains
   different/additional candidate strings than v7 printed. v8 fixes all of
   this by regenerating Table 1 from `build_lsk_full_results.py`; re-verified at
   394/400 exact, 6/400 cosmetic-only, 0/400 substantive. (This verification
   step, and the markdown draft it checked against, are no longer part of
   the pipeline -- `main.tex`'s Table 1 is generated directly from
   `build_lsk_full_results.py`/`build_lsk_sample_tex.py` with no separate
   manuscript to drift from.)

## Bottom line

**Is a new researcher or student able to reproduce every result and claim in
this paper from a bare clone, and is the paper internally consistent?**
Not yet, but it's closer after v8. Concretely:

- **Internal consistency**: v8 fixed the two contradictions that existed
  purely from hand-editing drift (Table 1's 14-cell marking error, Table 2's
  Heritage/Samsaadhanii LSK figures disagreeing with Table 1). Re-verified
  by script, not by re-reading the prose. No other cross-table
  contradictions were found in this audit.
- **Reproducibility from a bare clone**: still no, for three structural
  reasons, none of them fixed by v8 because none of them are table-assembly
  bugs: (1) the DCS corpus and Heritage local install are external,
  machine-specific resources with no portable setup path in this repo yet;
  (2) Panini Engine's LSK-battery number (82.5%) has no reproducing script
  or cache anywhere, on any machine, until someone with API access reruns
  `panini_engine_join.py`. (`s_valid_metric.py`, previously listed here as
  broken, was re-verified 2026-07-15 and runs cleanly -- see "Known gaps"
  item 4 above.)
- **What a student *can* do today, from this release package alone, with no
  external accounts**: run `release/run_pipeline.sh`, get Table 2, Table 3,
  the DCS triage table, the per-engine sūtra coverage table, and — as of
  v8 — Table 1, all regenerated and verified against the checked-in caches,
  and see exactly which numbers are and aren't independently checkable and
  why.

Closing the remaining gaps needs the paper's author, not another packaging
pass: a Panini Engine API key to regenerate one cache, a decision on
`s_valid_metric.py` (fix it or soften §3.2.1's claim), and either committing
to the DCS/Heritage machine-specific paths in a documented setup step or
accepting that those two stages will only ever run on the author's machine.
