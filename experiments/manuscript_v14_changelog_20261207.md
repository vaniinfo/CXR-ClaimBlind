# Manuscript revision 14 (2026-12-07): change log, open items, number check, narrowed claims

- **Manuscript:** `logs/manuscript_v14_20261207-183047.docx` (10 figures, 21 tables). Built by
  `experiments/build_manuscript_v14.py`, which was generated from revision 13 (`experiments/build_manuscript.py`,
  unchanged) by checked text replacements.
- **Figures:** new folder `experiments/results/figures/manuscript_v14_20261207-183047/`. No earlier figure or draft
  was overwritten.
- **Superseded first build (same day):** `logs/manuscript_v14_20261207-182914.docx` and its figure folder. It
  differs only in Supplementary Table S7, where it kept revision 13's "+0.0148".
- **Scope:** no model was run, no threshold or frozen file changed, and no historical result edited. New numbers are
  score intervals recalculated from committed readings (`experiments/engine_lr_intervals.py` →
  `results/engine_lr_score_intervals_20261207-182106.md`).

## 1. Section-by-section change log

| Section | Change | Audit item |
|---|---|---|
| Title | "Report-Blinded" → "Claim-Blinded" (term used throughout the text and Figure 1) | Terminology |
| Abstract | Radiologist sample corrected (66 pairs: 20 NIH, 46 MIMIC-CXR; 19 by both; not blinded; exploratory). "Referred to the prior" → "used comparison language". Added Evidence Engine results (NIH supporting; NIH refuting not established; VinDr refuting for two conditions) and the radiologist flag result. Conclusion narrowed. Word-limit TODO added. | 5, 10, 12 |
| 1 Introduction | "CheXagent independently evaluates … cannot simply agree" replaced by claim-blinded inputs and an explicit limit (still told the condition; errors not made independent). Radiologist evaluation described as exploratory. Terminology defines claim-blinded evidence. Contributions: comparison language; exploratory radiologist evaluation; engine contribution restated with the amendment and VinDr scope. | 6 |
| 3.1 | Disclosed the two Evidence Engine departures (protocol written after raw test scores were examined; REFUTING amended after the first test evaluation). Git times give commit order, not viewing time. | 1, 9 |
| 3.2 | Dataset table: NIH enriched images (420 / 180) and their limited use; 20 NIH review pairs come from the 499; Indiana split 381 / 163 by image; VinDr described as the Kaggle release of VinDr-CXR's training split (15,000 images, 3 readers, no consensus), random sample of 3,000, present if ≥ 2 of 3 readers boxed it, no edema class; MIMIC-CXR review pairs 46 (26 + 20) with Jay TODO; CheXpert Plus rows removed; Montefiore row added. Patient-separation text updated (four NIH groups, priors, review pairs, MIMIC TODO). Prior-use text adds NIH test history and the VinDr amendment date. | 5, 11, 12 |
| 3.3 | CheXagent checkpoint: snapshot 8f19b53a in every experiment (only snapshot in the local cache; loading code does not pin a revision). Provenance table: NIH and VinDr listed among CheXagent's source datasets; VinDr image-level overlap suspected; NIH and MIMIC-CXR image-level unknown; Open-i held out; Montefiore none; model card documents no training data, and checkpoint-to-paper correspondence is assumed; overlap not inferred from performance. Fine-tuning TODO for review-pair separation. | 3, 4 |
| 3.4 | New paragraph separating five kinds of independence: claim-blinded collection, patient separation, rule development vs evaluation, training independence, statistical dependence of model outputs. Claim-blinding is not presented as statistical independence. | Item 4 of the request |
| 3.5 | Engine rule stated in full (band check, enriched development images, freeze commit). New "Development history" paragraph: 14b4dde → 47c6b64 → 9871ee8 → aee83a3 → 3643e42; NIH REFUTING test-informed; VinDr pre-registered after the freeze (5280b43, 73a9d4f). | 1, 9 |
| 3.7 | New paragraph on likelihood-ratio intervals: thresholds were set with Platt refits and Clopper–Pearson bands (unchanged); evaluation uses score intervals adopted post hoc; degenerate vs sparse-event intervals defined; bootstrap values kept in S10; E1 LR+ keeps its clustered bootstrap. Two references added. | 10 |
| 3.8 | Radiologist cases, outputs and grading rewritten from the workbook: 66 pairs, reader counts, not blinded, scoring rule, first-form rule, exclusions, rating events, exploratory analyses. Readers named A and B. "No overlap / no agreement" statements removed. TODOs for reader details, prior-image input, difference-interval method, Jay. | 5, 12 |
| 3.9 (new) | Montefiore external check (exploratory; three models; single image; masking; corrected reading; possible infants; site TODOs). | — |
| 4.1 | "Referred to the prior study" → comparison language (word search). Change correctness now points to Section 4.7. Table reference 8 → 9. | Narrowing |
| 4.3 | Training-overlap wording fixed for Indiana, NIH and VinDr. New engine-state results with Table 7: NIH supporting (pre-specified, raw scores seen earlier); NIH refuting, original and amended shown separately; none established ≤ 0.2; VinDr refuting established for cardiomegaly and effusion only, qualified for training overlap. | 2, 3, 10 |
| 4.5 | Table reference 8 → 9. | — |
| 4.7 | Placeholder replaced with exploratory radiologist results (findings, flags with Table 10, additional findings, change, boxes, agreement). Not-agree count TODO (73 vs 74). κ TODO. | 5 |
| 4.8 (new) | Montefiore results with Table 11 (three models). | — |
| 5 Discussion | Downstream: change accuracy only in the exploratory evaluation. New paragraph on supporting vs refuting evidence, limited to these models and datasets. Fine-tuned generator: "unseen dataset" → "a dataset not used in its fine-tuning"; radiologist change results with κ. Training-exposure bullet rewritten without AUC inference. New correlated-errors bullet. Limitations: exploratory radiologist evaluation, review pairs within E4, test-informed REFUTING, post hoc intervals, no prospective reader study. | 3, 4, 7 |
| 6 Conclusion | Claim-blinded wording; engine conclusion (supporting held up; refuting established only on VinDr for two conditions); "unseen" removed; change accuracy not established. | 7 |
| S7 | Editing-rule table value corrected to the source file (+0.015, not +0.0148). | Number check |
| S8 | Exact frozen cut-offs to 4 decimals, Platt REFUTING bound, bands passing the band check, effective REFUTING region, calibrated range; note on grid approximations. Calibration figure caption: grid approximation, omitted bands, link to the amendment. | 8 |
| S9 | Retitled "Pre-registration log and experiment provenance". Engine split into calibration study, D1/D2, D3 + v1.0, VinDr validation; radiologist evaluation and audit rows added; caption states the D3 order. Timeline figure removed (its title claimed every amendment preceded its results without noting the test-informed amendment). Provenance table added. | 9 |
| S10 (new) | Original (pre-specified bootstrap) and corrected (score) intervals for every engine-state LR, with notes on degenerate and sparse cells, plus pointer to the 38-cell audit table. | 10 |
| S11 | Data availability (was S10): VinDr Kaggle terms TODO; Montefiore not shareable. CheXpert Plus reference removed; Koopman and Miettinen–Nurminen added. | — |
| Whole text | American spelling (localization, labeled, quantization, normalization, behavior, judgment, center, favored, penalizing, recognized, capitalized, analyze). | Style |

## 2. Remaining TODOs requiring human confirmation

1. **Jay (MIMIC-CXR):**
   - training data counts, split, reward, settings, compute and checkpoint selection;
   - written confirmation that none of the 46 MIMIC-CXR review pairs (26 earlier + 20 held-out) was used for
     training, validation or checkpoint selection.
2. **Radiologists' details:** qualifications and years of experience.
3. **Prior image for NIH review pairs:** whether CheXagent received the prior image for the NIH review pairs (Section 3.8).
4. **Per-reader difference intervals:** the method behind them (+21, +1 to +38; +19, −6 to +40; +23, +4 to +40) in Section 3.8.
5. **κ values:** write the κ calculation (0.37, 0.19, 0.13 and their CIs) to a dated result file. The number check matched
   these values only as common decimals, not to a κ source.
6. **Not-agree total:** reconcile 73 (workbook Summary) vs 74 (recount including one finding without a box).
7. **Montefiore:**
   - site approval to name Montefiore, plus the data use or IRB reference;
   - site-radiologist confirmation of the corrected reading (pt7);
   - age confirmation for the five possible infants.
8. **VinDr figures:** confirm the Kaggle VinBigData terms allow showing VinDr images in figures.
9. **Abstract length:** about 330 words; check the journal limit.
10. **Report reader:** confirm the reader model and digest (Table 4 lists Qwen 3.5, 27.3B; the Montefiore work used a
    different Ollama reader).
11. **Unchanged placeholders:**
    - ethics/IRB statement;
    - software versions;
    - repository URL;
    - reference verification ("verify every entry").
12. **RQ numbering:** the manuscript keeps revision 13's RQ1–RQ4. The editable slides (decks of 2026-12-06) use a
    different numbering (RQ2a/RQ2b/RQ3 for calibration), so align one to the other.
13. **NIH official split check (optional, no new inference):** checking our NIH sample against NIH's official
    `test_list.txt` would turn "image-level overlap unknown" into a known count for the official training split.
    The list is not on disk.

## 3. Numerical consistency check

- **Report:** `experiments/results/manuscript_v14_number_check_20261207-183115.md` (script
  `experiments/manuscript_v14_number_check.py`, read-only).
- **Scope:** every token with a decimal point or percent sign in the paragraphs and tables of
  `manuscript_v14_20261207-183047.docx`: 945 tokens, 476 distinct.
- **Sources:**
  - committed result files (`experiments/results/*.md`, excluding the check's own reports);
  - the frozen engine bundle;
  - the radiologist workbook Summary sheet;
  - radiologist counts recomputed from the workbook rows (97/134, 59/80, 38/54, 101/132, 72/128, 50/74, 22/54) with
    Wilson intervals;
  - the Montefiore agreement workbook.
- **Result:** 904 tokens found.
  - The 41 tokens not found are 32 reference identifiers (arXiv and DOI numbers), 4 section numbers, and "4.8%".
  - "4.8%" was traced manually to `experiments/grounding_recall_report.md` (descriptive grounding without
    cardiomegaly).
  - One real inconsistency was found and fixed: S7 "+0.0148" → "+0.015".
- **Limits:**
  - Plain integers (counts) are not checked by the script. Counts in new text were taken from the same sources.
  - A match shows that a value appears in a source, not that it came from the intended source. Common decimals can
    match by coincidence (see the κ TODO).
- **Spot checks against the intended source:**
  - Table 7 and Section 4.3 vs `engine_lr_score_intervals_20261207-182106.md`;
  - Section 4.2 vs `vindr_grounding_amendment.md`;
  - Table 9 vs `review_analyses.md`;
  - Table 11 vs the Montefiore workbook;
  - S8 vs the engine bundle.

## 4. Claims narrowed or removed because of the methodological audit

| Earlier claim | Revision 14 |
|---|---|
| The Evidence Engine's cut-offs were frozen before the test outputs they analyze | SUPPORTING was evaluated as specified, but raw test scores had been seen. REFUTING was amended after its first test evaluation, so NIH REFUTING results are test-informed. |
| REFUTING "demonstrated" (✓✓) for cardiomegaly, pulmonary edema and atelectasis on NIH | No NIH REFUTING result established an upper bound ≤ 0.2 under the score interval. Edema's 0.00–0.00 interval was degenerate (0 of 10 positives). |
| Consolidation SUPPORTING 16.4 (0.00–49.0) | 16.4 (4.95–50.1). The target of 5 was not established. |
| VinDr refuting 0.00 (0.00–0.00) | 0 of 358 and 0 of 120 positives refuted (upper bounds 0.020, 0.040). Established for two conditions only, qualified for suspected training overlap. |
| "CheXagent independently evaluates … cannot simply agree" | Claim-blinded inputs limit, but do not remove, repetition of the draft, and they do not make errors statistically independent. |
| "High VinDr AUCs are consistent with overlap" (and the draft's AUC-based inference) | Removed. Overlap is stated from documentation only (dataset-level documented; VinDr image-level suspected; NIH and MIMIC-CXR unknown). |
| VinDr "test split, 5-radiologist consensus" (result-file header) | Kaggle release of VinDr-CXR's training split; 3 readers, no consensus; present if ≥ 2 of 3 boxed it. |
| "Two radiologists independently evaluated … 100 pairs (60 MIMIC-CXR, 20 CheXpert Plus, 20 NIH)", one reader per pair, no agreement analysis | 66 pairs (20 NIH from E4; 46 MIMIC-CXR); 19 by both; not blinded; exploratory; not an independent validation cohort. |
| Fine-tuned MedGemma "referred to the prior study" in 487 of 499 | "Used comparison language" (word search). |
| Reports written "on an unseen dataset" | "On a dataset not used in its fine-tuning." |
| Interval-change accuracy "not assessed" | Rated only in the exploratory radiologist evaluation (77% correct; κ 0.13). Accuracy not established. |
| Pre-registration timeline: "every protocol and amendment precedes its results" | Figure removed. The S9 caption states commit order only and the D3 order. |
| Exact cut-offs 0.4285, 0.005, 0.8025, 0.4905, 0.0005, 0.014, 0.0195 | Stored values: 0.4280, 0.0052, 0.8022, 0.4900, 0.0006, 0.0145, < 0.02 (band check). |
| Contribution: "a frozen engine with protocols committed before the outputs they analyse" | Engine contribution restated with the amendment, the test-informed REFUTING results and VinDr scope. |
