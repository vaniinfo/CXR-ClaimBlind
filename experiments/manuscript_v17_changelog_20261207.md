# Manuscript revision 17 (2026-12-07): editorial change log

- **Manuscript:** `logs/manuscript_v17_20261207-192441.docx` (10 figures, 19 tables).
- **Builder:** `experiments/build_manuscript_v17.py`. It was generated from revision 16: verified v16 blocks were
  reused by exact line range, with their section, table and figure references renumbered in one pass, and new
  framing text was added only where the four-step structure needed it. Revision 16 is unchanged.
- **Figures:** `experiments/results/figures/manuscript_v17_20261207-192441/`. Figure 1 is also saved as vector
  PDF and SVG.
- **Superseded builds:** `…192142`, `…192234`, `…192335` (Figure 1 layout fixes and a pointer fix).
- **Scope:** no experiment, threshold, frozen file or audit was changed.

## Editorial changes

| Area | Change |
|---|---|
| Title | Restored: "Longitudinal Chest X-ray Report Generation and Claim-Blinded Verification Using a Multi-Model Evidence Assessment Framework". |
| Research questions | The original RQ1–RQ4 (with RQ2a/RQ2b) are stated verbatim at the end of the Introduction and used throughout. The downstream experiments are mapped as follows: E4 score fusion → RQ2a; E4 report editing and the radiologist evaluation → RQ4. Experiment identifiers E1–E5 and protocol references are kept. |
| Structure | Methods 3.4–3.8, Results 4.1–4.5 and the Discussion follow Steps 1–4. Each Results subsection ends with an explicit "Answer to RQx". Datasets (3.2), models (3.3), experiments (3.7) and statistics (3.9) remain shared sections. |
| Abstract | Rewritten to about 300 words of text (310 including the section labels). It now covers: <ul><li>the clinical motivation;</li><li>fine-tuned MedGemma, with comparison language explicitly separated from interval-change accuracy;</li><li>claim-blinded evidence;</li><li>the laterality experiment;</li><li>the calibrated rule;</li><li>fusion against the checker-only baseline;</li><li>VinDr qualified for possible training overlap;</li><li>the exploratory, unblinded radiologist review.</li></ul> It makes no claim of clinical utility. |
| Introduction | Shortened to the requested seven-point narrative, ending with the RQs and the contributions. The paragraphs comparing CXRAgent, Mahmood et al. and CLEAR moved to Related Work, and the earlier RQ table was dropped. States that claim-blinding does not guarantee correctness or statistical independence. |
| Related Work | Keeps the existing coverage and the verified citation wording. The CLEAR paragraph and the comparison table (now Table 1) moved here. New "How this study differs" paragraph, which states that we did not evaluate competing systems. |
| Methods | **3.1** New framework paragraph (intended workflow vs the inputs actually used) and an "Analysis protocols" paragraph: prospectively specified, version-controlled protocols; not publicly registered; called "pre-specified". "Pre-registered" was replaced by "pre-specified" throughout, including S9 ("Protocol log").<br>**3.4** Adds the configurations actually used: training-format inputs, NIH placeholders, MIMIC-CXR review pairs with prior report and indication, and the base model's 4-bit runtime.<br>**3.5** Adds the EDV and IXA paths, what is withheld, and the image inputs per experiment (current image vs prior + current).<br>**3.6** Adds the definitions of the verification flags (Agree / Not agree / Consider); 3.8 now refers to them instead of repeating them.<br>All disclosures from revisions 14–16 are kept. |
| Results | **4.2** (RQ2a): E2 presence, fusion with the checker-only baselines, and MAIRA-2 scoring.<br>**4.3** (RQ2b): laterality schematic (Figure 5) next to the quantitative bars (Figure 6), plus grounding.<br>**4.4** (RQ3): opens by separating the states the engine assigned from states that met their criteria (unrounded values), with how often each state was assigned (SUPPORTING 0.9–7.5%, REFUTING 0–58.5%, INSUFFICIENT DATA ≤ 0.5%).<br>**4.5** (RQ4): automatic editing plus the radiologist evaluation.<br>**4.6**: additional analyses. |
| Discussion | Reorganized into principal findings, then RQ1, RQ2 (claim-conditioned grounding as weak corroboration; claim-blinding is not independence; the checker-only baseline), RQ3 (the role of the indeterminate category; UNCERTAIN for 37–99% of images per condition; the supporting/refuting asymmetry), and RQ4 and clinical implications (review burden; limited benefit from editing; not clinically validated). The EDV and fact-checking comparisons appear once. "Alternative explanations" and "Limitations" are merged into one Limitations list. Future work is described as future studies. |
| Conclusion | Based on the supplied text, lightly edited for style. |
| Figure 1 | Redrawn in the original four-band layout with RQ labels:<ul><li>Step 1: inputs, with placeholders for NIH;</li><li>Step 2: EDV and IXA, with what each receives and what is withheld, presence score vs "Anatomical grounding evidence (box and side, where available)", and the same checker in both paths;</li><li>Step 3: the frozen engine's SUPPORTING / UNCERTAIN / REFUTING / INSUFFICIENT DATA states with their actual criteria, comparison with report assertions (Agree / Not agree, Consider), and "Evidence-Annotated Radiology Report", noting that interval-change descriptions are not verified;</li><li>Step 4: "Exploratory radiologist evaluation (this study)", with a dashed final-report box marked as not evaluated.</li></ul>It contains no numerical examples and is labeled as a schematic. |
| References | Gao 2024 (JAMIA Open; verified in `reference_audit_G3_20261207.md`) was added for the statement that next-word probabilities are not calibrated probabilities. 64 references in total, all cited and audited. |

## Checks

- **Traceability:** `experiments/manuscript_v17_traceability.py` → `results/manuscript_v17_traceability_20261207-192514.md`. 165 of 165 entries pass, with locations mapped to the reorganized sections and tables.
- **References:** `results/reference_verification_table_20261207-192516.md`. 64 references; all cited and all audited.
- **Rendered text:** no stray escapes; old RQ labels (RQ4a/b) are gone; only the TODOs below remain.

## Word counts (`manuscript_v17_20261207-192441.docx`)

| Part | Words |
|---|---|
| Abstract | 310 (about 300 excluding section labels) |
| Main text, Introduction to Conclusion (excluding headings, captions and tables) | 9,167 |
| Supplementary text (excluding references) | 1,808 |
| References | 1,626 |
| All table text (main and supplementary) | 2,841 |

## Remaining human confirmations

| # | Who | Question |
|---|---|---|
| 1 | Jay | Are the MedGemma training details in Section 3.4 correct as written? |
| 2 | Jay | Were any of the 46 MIMIC-CXR review pairs used for training, validation or checkpoint selection? |
| 3 | Dr. Franco, Dr. Siddharth | What are your qualifications and years of chest-radiograph experience? |
| 4 | Faculty mentor | What is the ethics statement and IRB determination or exemption? |
| 5 | Faculty mentor | Which journal is targeted, and what is its abstract word limit (and its main-text limit)? |
| 6 | Faculty mentor | What is the repository URL? |
| 7 | Faculty mentor | What data availability statement should be used, in the journal's format? |
