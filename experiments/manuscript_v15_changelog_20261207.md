# Manuscript revision 15 (2026-12-07): change log, Montefiore assessment, human confirmations

- **Manuscript:** `logs/manuscript_v15_20261207-185501.docx` (10 figures, 21 tables).
- **Builder:** `experiments/build_manuscript_v15.py`, generated from revision 14 by checked replacements. Revision 14
  and its builder are unchanged.
- **Figures:** new folder `experiments/results/figures/manuscript_v15_20261207-185501/`.
- **Superseded same-day build:** `logs/manuscript_v15_20261207-185034.docx`, which still had the four-decimal
  setting-c interval.
- **Scope:** no model was run, no threshold or frozen file changed, and no historical result edited.

## 1. TODOs resolved from repository files and public sources

| TODO | Resolution | Evidence |
|---|---|---|
| Did CheXagent see prior images in the NIH review pairs? | Yes. The NIH pairs used the two-image score (prior + current). The MIMIC-CXR pairs used the current image only. | `mixed_scoring_pdf.py` line 146 (`L.CHEX_A`, the two-image readings) for forms A/B, which hold all 20 NIH pairs; `comparison_edv_pdf.py` / `chexagent_independent_screen.py` line 81 and `chexpert_plus_form.py` line 185 use `[current]` for MIMIC-CXR. Forms A/B used the trained MedGemma reports (`edv_trained.REPORTS`). |
| Per-reader difference intervals | Newcombe hybrid-score interval, reproduced exactly (+21 [+1, +38]; +19 [−6, +40]) | `disorder_agreement_tab.newcombe`; `results/radiologist_agreement_recalc_20261207-184035.md` |
| κ values | Reproduced from the workbook's own function (`doctor_scores_to_excel.agreement_stats`, seed 20261108) and saved. **Corrected:** revision 14 paired κ from all conditions (n = 52) with percent agreement that excluded emphysema and pleural thickening (n = 42). Revision 15 uses the excluding set throughout: findings 0.43 (0.24, 0.60), flags 0.22 (0.01, 0.42), change 0.13 (−0.13, 0.38), boxes 0.25 (0.01, 0.46). | same recalculation file |
| 73 vs 74 "Not agree" | The workbook rule (`key_result`) counts only rows labeled "Agree" or "Not agree". One rated finding (Reader A, form A, case 11, gastric distension) was labeled "Not agree (not located)". Table 10 therefore covers 133 of the 134 rated findings, and the text says so. | same recalculation file |
| Report reader identity | Ollama library model qwen3.8 (family qwen35, 27.3B, Q4_K_M), run as a local copy tagged `qwen3.8-edv` with an 8,192-token context; manifest SHA-256 67f762aeb910; temperature 0; thinking off. The same tag was used in E4, the change reader, the radiologist forms and Montefiore. Revision 14's "Qwen 3.5" came from the family code. | `D:/OllamaModels/manifests/.../qwen3.8-edv/latest` and its config blob; `comparison_edv_pdf.make_extractor`; `edv_*.py` |
| Base MedGemma digest | The manifest is 8b992bfb77b4 (model layer a051c2bd4ab8). Revision 14's "e3cf59767d36" is a metadata layer, not the model. | Ollama manifest |
| Software versions | Added to S2 as the installed versions. Run-time versions were recorded only for the p_present validation, which used NumPy 1.26.4. | `pip list` of `.venv` and `.venv-medgemma`; `results/REPRODUCE.md`; `ollama --version` |
| NIH official split | Downloaded from the official NIH Box share. Of our 5,600 NIH images, 5,036 (89.9%) are in the official train/validation list and 564 in the test list; for the 499 current images, 433 and 66; for the 20 review pairs, 12 and 8. Membership in the official training split is not stated as CheXagent training exposure. | `experiments/nih_official_split_check.py` → `results/nih_official_split_check_20261207-184335.md` (list SHA-256s recorded there) |
| VinDr image permission | **Only partly resolved.** VinDr-CXR on PhysioNet is under the PhysioNet Credentialed Health Data License 1.5.0, whose DUA forbids sharing the data. The Kaggle competition rules that govern the release we used need a Kaggle login to read. This remains a human item (Section 4). | physionet.org/content/vindr-cxr/1.0.0; arXiv:2012.15029 |
| MedGemma training details | Taken from the training team's text in CXR_Draft_V1 (3,548 patients; 177 validation patients; SFT 10,674/566 and RL 10,641/518 pairs; LoRA r16 / r32; 1,200 GRPO steps; reward RadGraph-XL F1 + 0.3 × format; step 600, RadGraph-F1 ≈ 0.28). Not verifiable from this repository, so Jay is asked to confirm. | CXR_Draft_V1.docx, Section 2.4 |
| References | All 63 verified. Detail in Sections 3 and 5. | `results/reference_verification_table_20261207-185634.md`; `results/reference_audit_G*_20261207.md` |

## 2. Section-by-section change log (revision 14 → 15)

| Section | Change |
|---|---|
| 1 Introduction | Laterality sentence rewritten: Kathait for laterality errors; CorBenchX described as a benchmark that includes side confusion; Other Left described as vision-language models judging left-right relations in medical images at about chance level. |
| 2 Related work | Rewritten to match the cited papers: CheXbert and RadGraph; Verification Mirage (verifiers accepted most wrong candidates, and hiding the candidate did not reliably help); Deference (a 20-question pilot; deference mainly when the finding was attributed to a radiologist); sycophancy (general language models) separated from EchoBench (medical VLMs); HEAL-MedVQA direction corrected (models often keep the original answer); C-REC; AnatomiX (RadVLM flip failure); CoVe (questions derived from the draft); CONRep (conformal certain/uncertain sets, not calibration); grounding rankings depend on the task, not "and prompt"; prior reports [Longitudinal-MIMIC; Dalla Serra 2023]; STRIVE (GRPO for the interval-change labeling step); ChexReason (small classification study). |
| 3.2 | NIH split described as iterative stratification [Sechidis 2011]. Study-flow figure label "Random 70/30 split" changed to "Stratified 70/30 split" (shared figure module not edited). |
| 3.3 | Reader row corrected (Qwen3.8, local tag qwen3.8-edv, digest, settings). Base MedGemma digest corrected. CheXagent model card cited. Provenance table: "official or traditional" splits; NIH official-split counts; MAIRA-2 encoder "self-supervised" cited to RAD-DINO; Open-i described as listed among CheXagent's sources but stated to be held out, and as MAIRA-2's external test set. Fine-tuning details added, citing LoRA, GRPO and RadGraph-XL. |
| 3.5 | Citations for Platt scaling and likelihood ratios. The band-check bound is spelled out: the ratio of 97.5% Clopper-Pearson limits. |
| 3.7 | Citations for AUC, bootstrap, Wilson, McNemar and Holm. Interval wording now says Koopman's form, "remains defined when a count is zero" (not "valid"), and that it can be liberal with small, unequal samples [Fagerland 2015]. |
| 3.8 | Prior-image TODO resolved. Duplicate rule corrected: form A/B score used, not "first form". κ method [Cohen 1968] and the Newcombe difference interval [Newcombe 1998] stated. |
| 4.3 | Indiana wording follows the CheXagent paper and the MAIRA-2 paper. |
| 4.5 / S7 | Setting-c editing change reported as −0.0005 (95% CI −0.001 to −0.000, the source's three decimals). The four-decimal interval in revision 14 had no traceable source. The point estimate was recomputed (−0.00049). |
| 4.7 | κ corrected to the same finding set as percent agreement. Agreement is based on 16 of the 19 shared pairs (3 had no rated findings). The 73-vs-74 note is replaced by the reconciliation. |
| 5 Discussion | Training-exposure bullet gives the NIH official-split counts without claiming exposure. |
| S2 | Software versions added. |
| S11 | VinDr license sentence added; permission confirmation flagged. The reference list was replaced with the verified list: 63 references, 17 added, MS-CXR removed (it was never cited), and the pointing-game reference now cited in E3. |
| Whole document | Every substantive number traced (Section 6). Terminology unchanged ("claim-blinded"; RQ1–RQ4 as in the manuscript). |

## 3. Incorrect or unsupported citations and corrections made

| Key | Problem | Correction |
|---|---|---|
| HEAL-MedVQA | The claim ran the wrong way. Changing the answer is correct in that benchmark; models often failed to change it. | Reworded. IJCAI-25 title, pages and DOI added. |
| sycophancy | Text-only assistants, cited for medical VLMs | Now cited only for general language models; EchoBench supports the medical claim |
| Verification Mirage | "Agreement bias" understated the finding; also retitled in v2 | Reworded (most wrong candidates accepted; hiding the candidate did not reliably help); v2 title |
| Deference | General claim from a 20-question pilot | Reworded with the pilot's scope and its source dependence |
| Other Left | Said "language models"; the study used VLMs on CT images | Reworded |
| AnatomiX | The flip failure belongs to RadVLM, not AnatomiX | Reworded; title punctuation and authors corrected |
| CorBenchX | Synthetic errors cited for patient safety | Cited only as a benchmark that includes side confusion; not cited as ICLR |
| Kathait 2024 | "Patient-safety" wording unconfirmed (only the abstract was accessible) | "Patient-safety" removed |
| CoVe | The checker is not blind to the claims' topics | Reworded; Findings of ACL 2024 version cited |
| CONRep | Conformal prediction is not calibration | Reworded; journal DOI added |
| RadVLM / AnatomiX / CheXOne | No paper varied the prompt | "And prompt" removed |
| Longitudinal-MIMIC | "Later methods" not supported by one paper | Dalla Serra 2023 added; wording narrowed |
| STRIVE, ChexReason | Overgeneralized | Scope stated (GRPO for change labels; small classification study) |
| CheXbert, RadGraph | These are a labeler and a schema, not the metrics | Wording adjusted |
| CheXagent | "Official splits" (the paper says "official or traditional"); OpenI both listed and held out | Wording follows the paper and notes both statements |
| MAIRA-2 | "Self-supervised" not stated in the MAIRA-2 paper | RAD-DINO cited; Open-i hold-out now cited to the MAIRA-2 paper |
| MedGemma | Peer-reviewed version available | Nat Med 2026 version cited, with the preprint noted |
| NIH | The 14-label release is in the extended arXiv version | arXiv:1705.02315v5 added |
| Banerjee DPO | Venue was ML4H | Corrected to MLHC 2024, PMLR 252 |
| Calibrated triage | v3 retitled and changed | Cites v2 |
| ChexReason, RadVLM, Longitudinal-MIMIC, EditGRPO, CONRep, Mahmood 2025, CoEV, ReXTrust, FactCheXcker, RadAgents, HEAL-MedVQA, Other Left, CoVe, MedRAX, CheXbert, GREEN, VinDr, Open-i, MIMIC-CXR | Missing peer-reviewed details, volumes, pages or DOIs | Added |

## 4. Montefiore experiment: assessment and recommendation (no structural change made)

**What it uniquely adds.** It is the only data from a clinical site that is not public, so no model was trained on
it and no cut-off was fitted on it. It is also the only test of whether CheXagent's presence evidence and the
evidence states carry over to images and reports from a routine clinical setting.

**What it does not address.**
- RQ1 (longitudinal reporting): no prior images exist.
- RQ2 (laterality): there is no side analysis.
- RQ4 (downstream integration and auditing): there is no radiologist rating and no fusion.

It contributes only a small single-image check under RQ3.

**Weaknesses.**
- **Size:** 10 site-stated conditions in 6 patients.
- **Possible infants:** 5 of the 20 patients may be infants, a population no model was built for.
- **Reference standard:** one site report, read by a language model, with one correction made after outputs were
  seen.
- **Model configuration:** the fine-tuned MedGemma ran outside its training format, with a single image.
- **Unresolved:** site approval to name the site, the IRB / data use reference, age confirmation, and confirmation
  of the corrected reading.

| Option | For | Against |
|---|---|---|
| Keep in the main text | Shows a real-site check | Takes main-text space for a result that bears on no research question's conclusion; ethics and age questions are exposed in the main text |
| Move to the supplement | Keeps the information, clearly marked exploratory, without affecting the main conclusions | Still needs ethics approval and the site's permission to publish |
| Exclude from this manuscript | Removes every open site question from the submission | Loses the only non-public external check |

**Recommendation: move it to the supplement**, with one sentence in the Limitations pointing to it, but only if site
approval and the IRB / data use reference are obtained before submission. If they are not, exclude it from this
manuscript and keep it for a later study, once prior images and confirmed ages are available. No structural change
was made in revision 15; this awaits your decision.

## 5. Remaining unresolved reference details (public sources insufficient)

1. **Koopman 1984:** the end page (517) and the zero-count statement come from secondary sources (Fagerland 2015),
   because Koopman's own text was not accessible.
2. **Platt 1999:** MIT Press dates the chapter 2000 and uses a shorter chapter title. The manuscript uses 1999,
   the common citation.
3. **North 2002:** Crossref lists a 2003 item with the same title (probably an erratum), not opened.
4. **AnatomiX:** CVPR 2026 Findings proceedings pages are not yet available, so it is cited as arXiv.
5. **Kathait 2024:** only the abstract was accessible. The citing sentence was narrowed so that it depends only on
   the abstract.

None of these affects the identity of the cited work.

## 6. Numerical traceability

- **Files:**
  - script: `experiments/manuscript_v15_traceability.py`;
  - report: `results/manuscript_v15_traceability_20261207-185549.md`.
- **Result:** 174 entries, all of which pass both checks:
  - the value is found in its own source section, or recomputed and equal;
  - the value is found in the stated manuscript section, table or figure.
- **Coverage:** counts and denominators, percentages, CIs, AUCs, likelihood ratios, agreement measures, thresholds,
  and the laterality figure's values typed into code.
- **Recomputed values:**
  - radiologist counts;
  - setting-a editing counts (22 / 59);
  - setting-c change (−0.00049);
  - "Not agree" routes (57/16, 9/7, 7/4);
  - S8 cut-offs from the bundle.
- **Limit:** figures drawn by code from result files are covered by naming their source files, not value by value.
- **Superseded:** the earlier token-matching check (`manuscript_v14_number_check.py`).

## 7. Human confirmations still required

| # | Who | Exact question |
|---|---|---|
| 1 | Jay | Are the MedGemma training details in Methods 3.3 correct as written? (3,548 patients; 177 validation patients; SFT 10,674/566 and RL 10,641/518 pairs; LoRA r16 / r32; 1,200 GRPO steps at 5 × 10^-6; reward RadGraph-XL partial F1 + 0.3 × format; checkpoint at step 600, RadGraph-F1 ≈ 0.28.) |
| 2 | Jay | Were any of the 46 MIMIC-CXR radiologist-review pairs (26 from the earlier set in `held_out_eval_images`, 20 from the "held-out" set) used in SFT/RL training, in the 177-patient validation set, or for checkpoint selection? Is the "held-out set" the same as the validation set used to select step 600? |
| 3 | Dr. Franco, Dr. Siddharth | What are your board certification, subspecialty, and years of chest-radiograph reading experience, for Methods 3.8? |
| 4 | Faculty mentor | What is the IRB / ethics status of the whole study (exemption or approval number), and which journal is targeted? Revision 15's abstract is about 330 words. |
| 5 | Faculty mentor and you | Montefiore: keep, move to the supplement (recommended), or exclude? See Section 4. |
| 6 | Montefiore site investigator (via Dr. Franco) | Only if Montefiore stays: (a) may the site be named, and what is the data use / IRB reference? (b) What are the ages of patients 7, 8, 9, 15 and 20? (c) Is "improved aeration of the right upper lobe" in patient 7 correctly not counted as atelectasis? |
| 7 | You (Kaggle account holder) | Do the VinBigData competition rules allow publishing the VinDr example images in Figure 4? If not, replace the figure with a schematic. |
| 8 | Faculty mentor | Where will the repository be published (the URL in S9)? |
