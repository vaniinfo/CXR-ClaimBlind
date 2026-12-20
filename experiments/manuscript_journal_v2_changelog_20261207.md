# Journal manuscript, final editorial revision (v2, 2026-12-07): change log

- **Manuscript:** `logs/manuscript_journal_ryai_v2_20261207-211812.docx`.
  - Word renders it as 40 pages: the main manuscript and references are pages 1–20; the supplement is pages 21–40.
  - The main text has 6 figures and 4 tables.
- **Builder:** `experiments/build_manuscript_journal_v2.py`.
  - The previous journal manuscript and its builder (`…204721`, `build_manuscript_journal.py`) are unchanged.
- **Figures:** `experiments/results/figures/manuscript_journal_v2_20261207-211812/`.
  - Only Figures 1 and 2 changed (labels only). Figures 3–6 are regenerated from the same code and data.
- **Superseded same-day builds:** `…211312`, `…211521`, `…211613` and `…211647`, kept and not overwritten. These were
  length trims and the Figure 1 flag-note fix.
- **Scope:** editorial only.
  - No experiment, threshold, statistical method, result file or frozen artifact was changed.
  - The supplement (Appendix S1–S13) and all tables are unchanged.

## Substantive changes by section

| Section | Change |
|---|---|
| Front matter | <ul><li>Summary statement and Key Points rewritten in plain style; rating events are stated.</li><li>Author TODO now also covers author disclosures.</li><li>Abbreviations use the path names EDV (Evidence-Driven Validator) and IXA (Independent X-ray Analyzer).</li></ul> |
| Abstract | <ul><li>Your proposed abstract, verified against the results and adjusted for length.</li><li>Keeps: retrospective; the date-range TODO; the AUC difference with its 95% CI; "rating events"; the comparison-language versus accuracy distinction (in Conclusion); no claim of independence or clinical utility.</li><li>The VinDr overlap qualification did not fit and is in Results 3.3.</li></ul> |
| Introduction | <ul><li>Rewritten around your seven-step sequence.</li><li>Claim-induced verification bias is introduced with the left-side example.</li><li>Does not claim that all verification systems are affected.</li><li>RQ1–RQ4 are worded exactly as in your instructions.</li></ul> |
| 2.1 | Separates the intended end-to-end workflow from the components evaluated, and states that the full clinical workflow and final-report effect were not evaluated. |
| 2.2 | <ul><li>New opening explains why each dataset was chosen.</li><li>New "Prior use and training exposure" paragraph: Indiana's role in checker selection, prior NIH raw-score exposure, documented CheXagent sources, the VinDr training split, and MAIRA-2's encoder.</li><li>States that no evaluation set is described as unseen.</li><li>Patient separation, the overlap of the NIH review pairs, and the pending MIMIC-CXR check are kept.</li></ul> |
| 2.3 | Purpose of SFT and RL stated first; base versus fine-tuned configuration differences stated plainly; Jay TODOs kept. |
| 2.4 | <ul><li>EDV and IXA presented as two paths with the same checker.</li><li>Claim-blinding is defined as withholding the assertion, not the condition name.</li><li>"Screening is independent of report content but not of the checker."</li><li>The laterality experiment explains why its three prompts test prompt influence.</li></ul> |
| 2.5 | <ul><li>Motivation comes before the method.</li><li>The four states use the engine's names (SUPPORTING, UNCERTAIN, REFUTING, INSUFFICIENT DATA).</li><li>Evidence states are separated from review flags.</li><li>Not agree is defined as lacking supporting evidence or a box discrepancy, not as incorrect, absent or refuted.</li><li>All disclosures kept: the original vs amended refuting rule, prior NIH exposure, test-informed NIH refuting results, the prespecified VinDr evaluation, and the post hoc interval method (2.7).</li></ul> |
| 2.6 | Opens with the clinical purpose. Readers, selection, the scale, rating events, overlapping pairs and the unblinded design are all stated. |
| Results 3.1–3.4 | <ul><li>Narrative structure following your suggested text, with primary statistics kept: counts, 95% CIs, the paired difference against CheXagent alone, Holm-adjusted P, the side-free likelihood ratios, coverage ranges, and reader-level direction.</li><li>Wording corrections:<ul><li>"did not demonstrate additional discrimination benefit over CheXagent alone" replaces "gain came from CheXagent's own detection";</li><li>localizing the reference side is "not the same as localizing the abnormality";</li><li>"rating events" is stated;</li><li>"whether the others represent true omissions requires further assessment".</li></ul></li><li>Condition-level likelihood ratios are left to Table 3.</li></ul> |
| 3.5 (new) | Automatic report editing as a short secondary result, with label caveats and test-informed parts (Methods 2.5). |
| Discussion | <ul><li>Organized as 4.1–4.6 by research question.</li><li>Claim-blinding is stated not to guarantee correct evidence, accurate grounding, statistical independence, uncorrelated errors, or no training overlap.</li><li>CXRAgent and Mahmood et al. are stated as not evaluated.</li><li>Combined approaches should be compared with the strongest single model.</li><li>Uses "presenting evidence for radiologist review may be a more appropriate approach than automatic report modification, pending clinical validation".</li><li>Limitations are consolidated into four paragraphs; all listed disclosures are kept.</li></ul> |
| Conclusion | Your proposed conclusion, unchanged apart from "difficult" for "challenging". |
| Figure 1 | <ul><li>Path titles now match the text: "Independent X-ray Analyzer (IXA)" and "Evidence-Driven Validator (EDV)", with the EDV body line "claim-blinded check of conditions named in the report".</li><li>Flag note now reads: "Not agree" means the finding lacked supporting evidence or its box disagreed; it does not mean incorrect, absent or refuted.</li><li>Layout unchanged.</li></ul> |
| Figure 2 | Internal names (E1–E4) replaced by research-question labels (RQ1, RQ2a, RQ2b, RQ3, "grounding", "editing (secondary)"). The footnote points to Appendix S9 for internal names. Layout and counts unchanged. |

## Word counts (excluding headings, figure and table captions, and table text)

| Part | Previous journal version (`…204721`) | This version |
|---|---|---|
| Abstract (including section labels and the four-word date TODO) | 245 | 251 (245 without the TODO) |
| Introduction (including research questions) | 539 | 598 |
| Materials and Methods | 1,766 | 1,954 |
| Results | 862 | 1,052 |
| Discussion | 952 | 1,007 |
| **Introduction to Discussion** | **4,119** | **4,611** |
| Conclusion | 105 | 139 |
| Supplement (Appendix S1–S13 text) | 4,440 | 4,440 |

The main text grew by about 490 words. The extra length comes from the connected explanations you asked for: why each dataset and experiment was used, the evidence-state versus flag definitions, and the separate secondary-analysis section. The constraint against Radiology: AI's 3,000-word limit, documented in `manuscript_journal_mapping_20261207.md`, still applies.

## Checks

- **Traceability:** `experiments/manuscript_journal_traceability.py` (now accepts the builder name as a second argument) → `results/manuscript_journal_traceability_20261207-211825.md`. 172 of 172 checks pass: 164 revision-18 values at their mapped locations, plus 8 figure-data checks.
- **References:** `experiments/manuscript_journal_reference_check.py` → `results/manuscript_journal_reference_check_20261207-211827.md`. 35 main-text and 29 supplementary references; none missing or duplicated; all have audit records.
- **Language scan:** no listed AI-style words. The "British spelling" hits are false positives ("Towards" in a reference title, "characteristic").
- **Rendering:** the document opens and exports in Word (40 pages). Spot-checked pages show the headings, figure placement, captions and cross-references correctly.

## Remaining human confirmations (TODOs in the document)

1. Jay: MedGemma training methodology (Section 2.3, Table 1, Appendix S2).
2. Jay: separation of the 46 MIMIC-CXR review pairs from training, validation and checkpoint selection (Section 2.2).
3. Dr. Franco and Dr. Siddharth: qualifications and years of experience (Section 2.6).
4. Ethics statement and IRB determination or exemption (Section 2.1).
5. Dataset date ranges (Abstract).
6. Faculty confirmation of the target journal and its current limits. The live RSNA page returned HTTP 403, so the limits remain unverified.
7. Repository URL (Appendix S9).
8. Data availability statement (Appendix S13).
9. Author names, affiliations and author disclosures (front matter).

## Scientific issues noted but not changed (for human review)

1. **The abbreviation "EDV" is also used by CXRAgent.** In CXRAgent, EDV gives the checker the statement being verified, which is the opposite of our claim-blinded path. The related-work table (Appendix S12) labels CXRAgent's step "EDV (CXRAgent)". Co-authors may want to rename our path or add one sentence that distinguishes them.
2. **"Similar results" with the base MedGemma (Section 3.2.1).** In the base-model settings, the combination was very slightly *lower* than CheXagent alone, with CIs below zero:
   - single-image setting: −0.002 (−0.003, −0.002);
   - prior-current setting: −0.004 (−0.007, −0.002).

   The text says "similar results" (no added benefit), which is accurate. Co-authors may prefer to state that the combination was slightly lower. The values are in Appendix S7.
3. **RQ4 wording.** The RQ4 text now follows your instruction ("help identify … reports?"). Revision 18 and the previous journal version ended "… for further radiologist review?". The meaning is the same, but the two versions differ.
4. **Abstract and main-text length** depend on the unverified journal limits (see item 6 above).
