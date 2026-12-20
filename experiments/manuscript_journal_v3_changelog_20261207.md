# Journal manuscript, co-author review version (v3, 2026-12-07): change log

- **Manuscript:** `logs/manuscript_journal_ryai_v3_20261207-212703.docx` (renders in Word; 41 pages).
- **Builder:** `experiments/build_manuscript_journal_v3.py`. Version 2 and its builder are unchanged.
- **Superseded same-day build:** `…212543` (before the proofreading fixes). It is kept, not overwritten.
- **Scope:** targeted corrections only. Unchanged: the title, RQs, section structure, results, tables, references and
  disclosures.

## Corrections

| # | Change |
|---|---|
| 1 | Abstract: "with supervised fine-tuning and reinforcement learning" restored. |
| 2 | Abstract conclusion now begins: "Stated laterality strongly influenced anatomical localization, supporting the use of claim-blinded evidence collection for report verification." |
| 3 | Not agree is no longer described only as a lack of supporting evidence. <ul><li>Abstract: "flagged findings … unflagged ones".</li><li>Key Point 3: "findings flagged Not agree".</li><li>Results 3.4: "because they lacked supporting evidence or had a grounding discrepancy".</li><li>Discussion 4.5: "lack supporting evidence or have a grounding discrepancy".</li><li>Already correct and unchanged: Methods 2.5 and the Figure 1 note.</li></ul> |
| 4 | Indiana: "neither checker was trained on" changed to "not among either checker's documented training datasets" (Limitations). Appendix S3 now says the same, noting that CheXagent's authors report holding it out and that MAIRA-2 used it only as an external test set. |
| 5 | Appendix S11 now gives the original definitions of the five rating categories from the review forms: <ul><li>5, completely correct</li><li>4, mostly correct</li><li>3, partially correct</li><li>2, mostly incorrect</li><li>1, completely incorrect</li><li>blank, not applicable (excluded)</li></ul>It also records that counting 3–5 as correct was adopted by the team on 2026-11-14, after the ratings had been seen, and that an earlier analysis script counted only 4–5 as correct. **The rationale is not documented**, so a new TODO asks faculty and radiologists to confirm it. Methods 2.6 points to Appendix S11. The analysis itself is unchanged. |
| 6 | Proofreading: <ul><li>missing spaces after three closing quotation marks fixed ("Yes" is, "Yes" relative, "No" as);</li><li>"Inter-reader" changed to "interreader" to match the main text;</li><li>"e.g.," in one Appendix S1 label.</li></ul>The verbatim report-reader prompt is unchanged. |
| 7 | Figure 1: the smallest Step 2 and Step 3 labels were enlarged (sizes only; layout unchanged; no overlaps after rendering). Source sizes are now at least 6.9 pt, about 5.0 pt when placed at 16 cm. Submitting the vector PDF/SVG as a full-page-width figure would print the labels at their source sizes. |

## Exact word counts (excluding headings, captions, tables, references and supplementary materials)

| Part | Words |
|---|---|
| Abstract, text only | **250** |
| Abstract including the four section labels (6) and the date-range TODO (4) | 260 |
| Main text, Introduction to Discussion | **4,638** |
| Main text including the Conclusion | 4,777 |
| Supplementary text (Appendix S1–S13, excluding tables and references) | 4,582 |

## Checks

- **Traceability:** 172 of 172 (`results/manuscript_journal_traceability_20261207-212717.md`).
- **References:** 35 main-text and 29 supplementary references; no problems (`results/manuscript_journal_reference_check_20261207-212718.md`).

## Human confirmations still open (all marked TODO in the document)

1. Jay: training details.
2. Jay: separation of the 46 MIMIC-CXR review pairs.
3. Radiologist qualifications.
4. Ethics/IRB statement.
5. Dataset date ranges.
6. Target journal and its limits.
7. Repository URL.
8. Data availability statement.
9. Authors, affiliations and disclosures.
10. **New:** the rationale for counting a rating of 3 (partially correct) as correct.
