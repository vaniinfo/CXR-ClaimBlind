# Manuscript revision 16 (2026-12-07): change log

- **Manuscript:** `logs/manuscript_v16_20261207-190528.docx` (10 figures, 20 tables).
- **Builder:** `experiments/build_manuscript_v16.py`, generated from revision 15 by checked replacements. Revision 15 is unchanged.
- **Figures:** new folder `experiments/results/figures/manuscript_v16_20261207-190528/`.
- **Superseded same-day builds:** `…190311`, `…190405`, `…190440`. These were intermediate abstract trims and a schematic-label fix.
- **Scope:** no experiment was run and no frozen file or result was changed.

## Changes

| Area | Change |
|---|---|
| Montefiore | Removed:<ul><li>dataset row (3.2) and provenance row (3.3);</li><li>Methods 3.9 and Results 4.8, with its table;</li><li>the S9 provenance row;</li><li>the data-availability sentence.</li></ul>No reference was specific to it. Tables after Table 10 are renumbered (the S8 cut-off table is now Table 16). Code, results and documentation are kept for future work: `experiments/sonya_*.py`, `logs/sonya/`, and `manuscript_v15_changelog_20261207.md`, Section 4. |
| VinDr images | Publication permission could not be established, so Figure 4's VinDr radiographs are replaced by a drawn schematic of the three prompt arms. The caption and the figure itself say it is illustrative and not model output. S11 states that no VinDr image is reproduced. The quantitative results (Figure 3, Section 4.2, Table 7) are unchanged. |
| Framing | **Title:** now "Claim-Induced Bias in Verifying Generated Chest X-ray Reports, and Claim-Blinded Evidence Collection as an Alternative". The previous title was about longitudinal generation and claim-blinded verification.<br>**Abstract:** reordered to lead with claim-induced bias and the claim-blinded evidence. MAIRA-2's side-free result added. The fine-tuned MedGemma comparison-language sentence moved out of the abstract; it remains in Results 4.1. Length about 300 words (was 413).<br>**Introduction:** names the concept "claim-induced verification bias" where the question is posed. Contributions reordered (bias, claim-blinded evidence, evidence rule, downstream, MedGemma).<br>**Discussion:** opens with the central finding.<br>**Conclusion:** rewritten in the same order. |
| Overstatement | "The evidence contributes most where the report is silent or wrong, which is what a flag for the reader needs" is now "adds information mainly where the report is silent; whether this helps readers was not tested". The Conclusion no longer implies that change accuracy was established. |
| Length and detail moved | **3.5:** "Development history" condensed (commits are in S9).<br>**3.7:** likelihood-ratio interval paragraph condensed (full description now in S10); bootstrap p-value explanation moved to S7.<br>**4.3:** refuting results shortened to the conclusions (all values stay in Table 7).<br>**4.5:** editing-rule sensitivity paragraph moved to S7.<br>All essential disclosures stay in the main text: the test-informed REFUTING amendment, the post hoc interval method, prior raw-score exposure, and the unblinded exploratory radiologist review. |
| TODOs | Only these remain:<ul><li>Jay: training details (3.3) and the 46 MIMIC-CXR pairs' separation (3.2);</li><li>radiologist qualifications (3.8);</li><li>ethics/IRB statement (3.1);</li><li>target journal and abstract limit (front matter);</li><li>repository URL (S9);</li><li>data availability statement (S11).</li></ul> |

## Checks

- **Traceability:** `experiments/manuscript_v16_traceability.py` → `results/manuscript_v16_traceability_20261207-190609.md`. 165 of 165 entries pass both the source check and the manuscript check. This is the revision-15 set minus the Montefiore and abstract-only entries.
- **References:** `results/reference_verification_table_20261207-190616.md`. All 63 references are cited, and each has an audit record.
- **Rendered text:** contains no "Montefiore", no stray escape characters, and only the TODOs listed above.
