# Manuscript revision 18 (2026-12-07): final editorial and language review

- **Manuscript:** `logs/manuscript_v18_20261207-194509.docx` (10 figures, 19 tables, the same as revision 17).
- **Builder:** `experiments/build_manuscript_v18.py`. It was generated from revision 17. The main-text prose is new.
  Every table, the figure code and the supplement are reused from revision 17 by exact line range. Revision 17 and
  its outputs are unchanged.
- **Figures:** `experiments/results/figures/manuscript_v18_20261207-194509/`. Figure 1 is
  `manuscript_fig1_framework.{png,pdf,svg}` (300 dpi PNG plus vector PDF and SVG).
- **Superseded build:** `…194312`. Its abstract and main text were over length. It is kept and was not overwritten.
- **Scope:** language, length and Figure 1 only. No experiment, threshold, frozen file, result value or audit was
  changed.

## Editorial changes

| Area | Change |
|---|---|
| Title, RQs | Unchanged: the title and RQ1–RQ4 (with RQ2a and RQ2b) are word for word as in revision 17. |
| Language | <ul><li>Rewritten in plain American English, first person plural and active voice.</li><li>Shorter sentences and fewer parentheticals.</li><li>Prose semicolons appear only in lists and citations.</li><li>No em dashes in the text. The only one in the document is inside the verbatim MedGemma prompt in S1.</li><li>Scanned for the listed AI-style words and for British spellings: none found.</li><li>E5 "robustness" became "additional checks", and S5 is now "Alternative MAIRA-2 scores".</li></ul> |
| Abstract | <ul><li>About 300 words (316 including the section labels).</li><li>Covers longitudinal generation, claim-blinded presence and localization, the laterality experiment, the calibrated rule, the checker-only baseline (CheXagent alone 0.840), screening for omissions, and the exploratory, unblinded radiologist evaluation.</li><li>Keeps the VinDr-CXR training-overlap qualification.</li><li>Makes no claim of clinical benefit.</li></ul> |
| Introduction | Defines vision-language model, checker, grounding model and likelihood ratio in plain words. The contributions list was removed because it previewed results. Ends with the RQs. |
| Related work | Same citations. The CLEAR paragraph was merged into "Checking generated findings against the image". The reference-based measures were condensed into one paragraph. |
| Methods | <ul><li>Model hashes, snapshot and software details moved from Table 3 to S2. Table 3 is now a short model list.</li><li>MedGemma hyperparameters moved to S2, still marked for Jay to confirm.</li><li>MAIRA-2 teacher-forcing details moved to S1.</li><li>Platt formula, band edges, Clopper–Pearson bound, tail rule and freeze tag moved to S8.</li><li>Fusion percentile sources, balanced-accuracy definitions, editing-rule record and bootstrap p-value formula moved to S7.</li><li>The engine states are given as a four-item list.</li><li>The flag definition states that "Not agree" asks for review and does not mean incorrect.</li></ul> |
| Results | <ul><li>Each subsection follows RQ order and keeps its "Answer to RQx".</li><li>Fusion is reported once (4.2), as is editing (4.5).</li><li>The duplicate 4.6 bullet ("conditions reports omit", already in 4.1) was removed.</li><li>All values are unchanged.</li></ul> |
| Discussion | <ul><li>The "principal findings" paragraph that restated the Results was removed.</li><li>The EDV and fact-checking comparisons are merged into one paragraph.</li><li>Limitations are grouped into three paragraphs: training exposure, measurement, and design and analysis.</li><li>Future work is now five future studies: reader validation, a matched-runtime MedGemma comparison, interval-change accuracy, the checkers' free-text reports, and a prospective radiologist study.</li></ul> |
| Conclusion | One paragraph with no new claims. Ends with "Clinical utility was not established." |
| Figure 1 | <ul><li>Keeps the four colored bands, RQ labels, EDV and IXA (the same checker), presence vs anatomical grounding, the frozen engine and its four states, the Agree / Not agree / Consider comparisons, the Evidence-Annotated Radiology Report, and the exploratory radiologist evaluation.</li><li>Adds drawn prior and current radiographs, a notes document, small radiographs with grounding boxes, an annotated-report icon with colored flag tags, and a radiologist at a monitor.</li><li>States that flags are review prompts and that "Not agree" does not mean incorrect or refuted.</li><li>Legend: solid boxes were evaluated in this study; the dashed final-report box is intended use and was not evaluated.</li><li>No patient images and no numbers.</li></ul> |

## Disclosures and negative findings kept (main text location)

| Item | Location |
|---|---|
| CheXagent training-overlap risk (NIH 89.9% in train_val; VinDr training split) | 4.2, 4.4, Discussion (Limitations), Table 4 |
| Patient separation and its exceptions (20 NIH review pairs in E4; 42 grounding patients) | 3.2 |
| Prior exposure to NIH raw scores; Indiana development use | 3.2, 3.6 |
| Test-informed REFUTING amendment | 3.6, 4.4, Limitations, Table 8 |
| Post hoc likelihood-ratio score intervals | 3.9, Limitations, S10 |
| Base vs fine-tuned configuration differences | 3.4, 4.1, Limitations |
| Report-reader limitations | Limitations |
| Test-informed editing components (provisional states, fallback, rule design) | 3.6, 3.7 |
| Exploratory, unblinded radiologist evaluation | 3.8, 4.5, Discussion |
| Combination not better than CheXagent alone | Abstract, 4.2, Discussion, Conclusion |
| No reliable NIH refuting evidence | Abstract, 4.4, Discussion |
| MAIRA-2 side-free result inconclusive | 4.3 |
| Editing gave limited benefit | 4.5, Discussion, Conclusion |
| Flags also marked findings rated correct (46 of 96) | 4.5, Discussion |
| Comparison language is not interval-change accuracy | Abstract, 4.1, Discussion, Conclusion |
| Clinical utility not evaluated | Abstract, 4.5, Limitations, Conclusion |

## Word counts (main text: Introduction to Conclusion, excluding headings, captions and tables)

| Section | Revision 17 | Revision 18 |
|---|---|---|
| Abstract (including section labels) | 310 | 316 |
| 1. Introduction | 607 | 548 |
| 2. Related work | 745 | 676 |
| 3.1 Study design and framework | 278 | 204 |
| 3.2 Datasets and patient separation | 349 | 262 |
| 3.4 Step 1 | 338 | 237 |
| 3.5 Step 2 | 592 | 410 |
| 3.6 Step 3 | 547 | 460 |
| 3.7 Experiments | 637 | 609 |
| 3.8 Step 4 | 608 | 419 |
| 3.9 Statistical analysis | 331 | 203 |
| 4.1 RQ1 | 294 | 221 |
| 4.2 RQ2a | 468 | 347 |
| 4.3 RQ2b | 290 | 293 |
| 4.4 RQ3 | 534 | 424 |
| 4.5 RQ4 | 632 | 595 |
| 4.6 Additional analyses | 86 | 76 |
| 5. Discussion | 1,647 | 1,023 |
| 6. Conclusion | 184 | 123 |
| **Main text total** | **9,167** | **7,130** |
| Supplementary text (excluding references and table cells) | 1,306 | 1,923 |

Section 3.3 has no prose; it is tables only. The supplement grew because of the details moved there. The
revision 17 change log gave 1,808 supplementary words with a different counting rule; both columns above use the
same rule (`wc18.py`).

## Final consistency check

- **Traceability:** `experiments/manuscript_v18_traceability.py` →
  `results/manuscript_v18_traceability_20261207-194528.md`. 165 of 165 entries pass both the source check and the
  manuscript-location check. Section and table numbering are unchanged from revision 17.
- **References:** `results/reference_verification_table_20261207-194529.md`. 64 references; all cited, all with
  audit records. No reference was added or removed.
- **Text scan:** no listed AI-style words; no British spellings; only the seven confirmation TODOs remain (one
  appears in two places: the training details in 3.4 and S2).

## Remaining human confirmations

| # | Who | Question | Where marked |
|---|---|---|---|
| 1 | Jay | Are the MedGemma training details correct as written? | 3.4 and S2 |
| 2 | Jay | Were any of the 46 MIMIC-CXR review pairs used for training, validation or checkpoint selection? | 3.2 |
| 3 | Dr. Franco, Dr. Siddharth | What are your qualifications and years of chest-radiograph experience? | 3.8 |
| 4 | Faculty mentor | What is the ethics statement and IRB determination or exemption? | 3.1 |
| 5 | Faculty mentor | Which journal is targeted, and what are its abstract and main-text limits? | Front matter |
| 6 | Faculty mentor | What is the repository URL? | S9 |
| 7 | Faculty mentor | What data availability statement should be used, in the journal's format? | S11 |
