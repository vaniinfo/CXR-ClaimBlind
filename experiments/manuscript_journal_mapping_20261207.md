# Journal-oriented manuscript (2026-12-07): mapping, word counts and open items

- **Manuscript:** `logs/manuscript_journal_ryai_20261207-204721.docx`.
  - **Main text:** 6 figures and 4 tables.
  - **Supplement:** Appendix S1–S13, with 6 figures and 15 tables numbered S1 onward.
- **Builder:** `experiments/build_manuscript_journal.py`.
  - The prose follows the style and structure of CXR Draft V1.
  - Every fact, table, reference and supplementary passage comes from revision 18 (`build_manuscript_v18.py`, unchanged).
- **Figures:** `experiments/results/figures/manuscript_journal_20261207-204721/`.
- **Superseded same-day builds:** `…204309`, `…204346`, `…204415`, `…204555` and `…204652`. These were figure-label
  fixes, a citation fix and abstract trims. They are kept, not overwritten.
- **Scope:** no experiment was run, no value was changed, the frozen Evidence Engine was not touched, and revision 18
  is unchanged. Montefiore stays excluded, as decided in revision 16. V1's outdated statements were not restored:
  - V1's NIH refuting claims;
  - V1's bootstrap CIs in Table 3;
  - V1's κ values of 0.37 and 0.19.

## Journal constraints (Radiology: Artificial Intelligence, Original Research)

The live author-instructions page returned HTTP 403. The limits below come from search snippets of the official RSNA
pages, which may be out of date. **Recheck them on the live page before submission.**

| Item | Limit (per RSNA pages) | This manuscript |
|---|---|---|
| Abstract | ≤ 250 words, structured: Purpose, Materials and Methods, Results, Conclusion | 245 words (including the labels) |
| Main text, Introduction to Discussion | ≤ 3,000 words | **4,119**. See "Constraint" below |
| Section guidance (checklist) | Introduction ≤ 400; Materials and Methods ≤ 800 | Introduction 539 (402 plus the RQ list, 137); Methods 1,766 |
| Figures | ≤ 6 | 6 |
| Tables | ≤ 4 | 4 |
| References | ≤ 35 | 35 in the main list; 29 more cited only in the supplement |
| Summary statement | One sentence, ≤ 255 characters | 213 characters |
| Key Points | Up to 3, with data | 3 |
| Abbreviations | ≤ 10 | 8 |
| Reporting checklist | CLAIM 2024 | Not yet completed (see confirmations) |

**Constraint.** The full study does not fit in 3,000 words without dropping required disclosures. Most of the extra
length is in Materials and Methods:
- the two departures from the protocol order for the evidence thresholds;
- our earlier use of the Indiana and NIH data;
- the base vs fine-tuned configuration differences;
- the verification-flag definitions;
- the secondary automatic-editing rule and its test-informed parts.

The co-authors need to decide among these options:
1. ask the editor to allow about 4,100 words;
2. move the editing rule (Methods, 2.5) and its result (3.4) to the supplement, saving about 150 words;
3. present the RQ list as a short table, saving about 100 words;
4. submit as a longer article type, if the journal offers one.

Option 2 would remove a negative finding from the main text. That trade-off is for the co-authors to decide.

## Word counts by section (excluding headings, figure and table captions, and table text)

| Section | Words | | Section | Words |
|---|---|---|---|---|
| Abstract | 245 | | 3.1 RQ1 | 118 |
| 1. Introduction | 402 | | 3.2.1 RQ2a | 133 |
| 1.1 Research questions | 137 | | 3.2.2 RQ2b | 187 |
| 2.1 Study framework and design | 124 | | 3.3 RQ3 | 191 |
| 2.2 Datasets and reference standards | 258 | | 3.4 RQ4 | 233 |
| 2.3 Longitudinal report generation | 186 | | 4.1 Principal findings | 81 |
| 2.4 Claim-blinded evidence collection | 398 | | 4.2 Longitudinal report generation | 86 |
| 2.5 Calibrated evidence assessment | 452 | | 4.3 Claim-blinded verification and localization | 212 |
| 2.6 Radiologist evaluation | 202 | | 4.4 Evidence interpretation | 193 |
| 2.7 Statistical analysis | 146 | | 4.5 Limitations | 380 |
| **Introduction to Discussion** | **4,119** | | 5. Conclusion | 105 |

Supplementary text (Appendix S1–S13, excluding tables and references): 4,440 words. For comparison, revision 18's
main text was 7,130 words.

## Where revision-18 content is now

| Revision 18 | Journal manuscript |
|---|---|
| Abstract | Abstract (rewritten to ≤ 250 words), plus a summary statement and Key Points |
| 1 Introduction; 2 Related work | 1 Introduction (short related work), 4.3 (verification designs); full related work and the prior-approaches table → Appendix S12 |
| 3.1 Protocol practice | 2.1; protocol detail → Appendix S9 |
| 3.2 Datasets, patient separation, earlier use | 2.2 and Table 1; full earlier-use detail → Appendix S9 |
| 3.3 Models table, training-provenance table | Appendix S2 (training overlap summarized in 4.5) |
| 3.4 MedGemma training | 2.3; hyperparameters → Appendix S2 |
| 3.5 Evidence paths, presence score, localization | 2.4; "kinds of independence" → Appendix S9; MAIRA-2 scoring → Appendix S1 |
| 3.6 Engine rule, development history, flags | 2.5 and Table 2 (thresholds); formulas → Appendix S8 |
| 3.7 Experiments E1–E5, settings (a)–(c) | 2.4–2.5 in plain terms; E1–E5 definitions → Appendix S9; E4 settings and editing rule → Appendix S7 |
| 3.8 Radiologist evaluation | 2.6; scoring details → Appendix S11 |
| 3.9 Statistics | 2.7; p-value construction and multiplicity → Appendix S7 |
| 4.1 RQ1 and Table 5 | 3.1 and Figure 4A; base vs fine-tuned per-condition table → Appendix S7 |
| 4.2 RQ2a, Table 6, Figures 3–4 | 3.2.1 and Figure 4B; all three settings, fusion chart → Appendix S7; 29 comparisons and presence chart → Appendix S3; MAIRA-2 scoring → Appendix S5 |
| 4.3 RQ2b, Figures 5–6, Table 7 | 3.2.2, Figure 3 (schematic) and Figure 5; discordant pairs, pneumothorax check, grounding table and text → Appendix S4 |
| 4.4 RQ3 and Table 8 | 3.3 and Table 3; coverage, consolidation detail and VinDr negatives → Appendix S8 |
| 4.5 Editing and radiologist results, Table 9 | 3.4, Table 4 and Figure 6; editing detail → Appendix S7; reader-level results, Not agree reasons, κ → Appendix S11 |
| 4.6 Additional analyses | Appendix S4 (box failures) and Appendix S7 (prior image for the checker) |
| 5 Discussion and limitations | 4.1–4.5, with limitations in four paragraphs |
| 6 Conclusion | 5 Conclusion |
| S1–S10 | Appendix S1–S10 (same numbers; S8's six-condition cut-off table became main Table 2) |
| S11 Data availability and references | Appendix S13; references split into a main list (35) and a supplementary list (29) |

**Traceability.** `experiments/manuscript_journal_traceability.py` →
`results/manuscript_journal_traceability_20261207-204735.md`. 172 of 172 checks pass:
- all 164 revision-18 values, each in its own source section and at its new location;
- 8 checks of the data in the new Figures 4–6.

Figures 4 and 5 read their values from the result files at build time.

**References.** `experiments/manuscript_journal_reference_check.py` →
`results/manuscript_journal_reference_check_20261207-204736.md`. All 64 verified references are present: 35 cited in
the main text and 29 cited only in the supplement. None is unlisted or duplicated, and all have audit records.
Citation keys are kept for co-author review and will be converted to numbered references for the journal.

## Remaining human confirmations

| # | Who | Question |
|---|---|---|
| 1 | Jay | Are the MedGemma training details correct (Section 2.3, Table 1, Appendix S2)? |
| 2 | Jay | Were any of the 46 MIMIC-CXR review pairs used for training, validation or checkpoint selection? |
| 3 | Dr. Franco, Dr. Siddharth | What are your qualifications and years of chest-radiograph experience? |
| 4 | Faculty mentor | What is the ethics statement and IRB determination or exemption? |
| 5 | Faculty mentor | Confirm the target journal and its current limits (the live page could not be read), and choose an option under "Constraint". This also covers the abstract's data date ranges and the CLAIM 2024 checklist. |
| 6 | Faculty mentor | What is the repository URL? |
| 7 | Faculty mentor | What data availability statement should be used, in the journal's format? |
