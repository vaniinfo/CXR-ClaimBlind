# Evidence Engine v1.0 and related evaluations: final methodological audit (2026-12-07)

This audit closes the methodological review using existing data and results only. No model was run, no threshold
or frozen file was changed, and no earlier result file was edited. Numbers come from the computed companion report
`experiments/results/evidence_engine_audit_final_20261207-181228.md`, produced by
`experiments/evidence_engine_audit.py` (read-only). Where this report corrects an earlier file, the earlier file is
left as it is and the correction is recorded here.

---

## 1. How to classify the NIH supporting rule

| Question | Answer | Evidence |
|---|---|---|
| Was the supporting rule written before any engine-state result on the NIH test set? | Yes | Protocol `47c6b64` (2026-09-27 16:36) precedes the first engine-state results `9871ee8` (16:37) |
| Did the supporting rule change after its first evaluation? | No | D3 protocol `aee83a3`: "SUPPORTING ... is left unchanged"; bundle cut-offs equal D2's |
| Was the protocol written before any NIH test-set result was examined? | **No** | The p_present validation (`14b4dde`, 16:28) had already reported, on the NIH test images, raw-score AUC, Brier score, calibration, reliability by score band, and operating points (`results/ppresent_nih.md`) |

**Classification:** *pre-specified evaluation of engine states on a test set already used for raw-score
diagnostics; rule unchanged after its first evaluation.* It is not "a protocol established before any test-set
results were examined." The calibration parameters themselves were fitted on development data only and frozen
before test scoring (`nih_frozen_dev_params.json`, created 16:22:24).

The NIH refuting rule is classified separately: *amended after its first test evaluation (`9871ee8` → `aee83a3`)
and re-evaluated on the same test images (`3643e42`); test-informed.*

## 2. VinDr refuting likelihood-ratio intervals

The likelihood ratio of a state is a ratio of two independent proportions, P(state | positive) ÷ P(state | negative).
The revised intervals are score intervals for that ratio (Koopman 1984; Miettinen and Nurminen 1985), so they carry
the uncertainty of both proportions. Three checks (companion report, Section 7):

| Condition | Engine | Positives refuted | Negatives refuted | Numerator-only bound (false-refutation proportion, not an LR) | Score interval for the LR (closed form) | Same, solved numerically | Clopper–Pearson ratio bounds |
|---|---|---|---|---|---|---|---|
| Cardiomegaly | NIH (primary) | 0 / 358 | 1,434 / 2,642 | ≤ 0.0103 | 0–0.0196 | 0–0.0196 | 0–0.0196 |
| Cardiomegaly | Indiana (comparator) | 0 / 358 | 1,515 / 2,642 | ≤ 0.0103 | 0–0.0185 | 0–0.0185 | 0–0.0185 |
| Pleural effusion | NIH (primary) | 0 / 120 | 2,224 / 2,880 | ≤ 0.0303 | 0–0.0402 | 0–0.0402 | 0–0.0400 |
| Pleural effusion | Indiana (comparator) | 0 / 120 | 1,600 / 2,880 | ≤ 0.0303 | 0–0.0558 | 0–0.0558 | 0–0.0564 |

The LR bounds differ from the proportion-only bounds (for example 0.0196 vs 0.0103), so they are not intervals for
the false-refutation proportion. The closed form and the numerical solution agree to four decimals. The originally
reported bootstrap intervals were 0.00–0.00 for all four (degenerate).

## 3. Zero-event and degenerate intervals

Scanned: every SUPPORTING and REFUTING likelihood ratio under the primary rule (5 / 0.2) in
`evidence_engine_d1_d2.md` (primary and secondary tables), `evidence_engine_d3.md` (primary and secondary), and
`vindr_external_validation.md` (primary endpoints), for both calibration sources (NIH primary engine and Indiana
comparator engine). The Indiana images themselves were never evaluated with engine likelihood ratios and confidence
intervals; `chexagent_reliability.md` reports Indiana decision proportions with Wilson intervals (valid with zero
events) and LR+ point estimates without intervals.

- 73 cells scanned; **38 degenerate or unreliable**; recomputed point estimates matched every reported value.
- Problems found: no positives in the state (LR = 0, interval 0.00–0.00): 13 cells; bootstrap lower bound 0 although
  positives were in the state (typically one positive): 25 cells.
- Full side-by-side table (original bootstrap vs score and Clopper–Pearson intervals): companion report, Section 8.

Key revisions for the paper (primary engine, primary rule):

| Setting | Condition | State | Pos / neg in state | Original | Revised (score) |
|---|---|---|---|---|---|
| NIH test, n = 1,500 (v1.0) | Cardiomegaly | Refuting | 1/35, 876/1,465 | 0.05 [0.00–0.17] | 0.05 (0.01–0.24) |
| NIH test, n = 1,500 (v1.0) | Pneumothorax | Refuting | 1/18, 247/1,482 | 0.33 [0.00–1.15] | 0.33 (0.06–1.55) |
| NIH test, n = 1,500 (v1.0) | Pulmonary edema | Refuting | 0/10, 286/1,490 | 0.00 [0.00–0.00] | 0 (0–1.45) |
| NIH test, n = 1,500 (v1.0) | Atelectasis | Refuting | 1/93, 409/1,407 | 0.04 [0.00–0.12] | 0.04 (0.01–0.20; upper 0.2013) |
| NIH test, n = 1,500 (D2) | Consolidation | Supporting | 3/27, 10/1,473 | 16.4 [0.00–49.0] | 16.4 (4.95–50.1) |
| NIH test + supplement, n = 1,680 (v1.0) | Pulmonary edema | Refuting | 0/59, 288/1,621 | 0.00 [0.00–0.00] | 0 (0–0.34) |
| NIH test + supplement, n = 1,680 (v1.0) | Cardiomegaly | Refuting | 1/85, 914/1,595 | 0.02 [0.00–0.07] | 0.02 (0.00–0.11) |
| VinDr, n = 3,000 (v1.0) | Cardiomegaly | Refuting | 0/358, 1,434/2,642 | 0.00 [0.00–0.00] | 0 (0–0.020) |
| VinDr, n = 3,000 (v1.0) | Pleural effusion | Refuting | 0/120, 2,224/2,880 | 0.00 [0.00–0.00] | 0 (0–0.040) |

Interpretation: with the score interval, NIH refuting upper bounds are 0.24 (cardiomegaly), 0.35 (effusion), 1.55
(pneumothorax), 1.45 (edema) and 0.201 (atelectasis); none is clearly at or below 0.2 on the 1,500 random test
images. On VinDr, refuting upper bounds are 0.020 (cardiomegaly) and 0.040 (effusion), well below 0.2.

## 4. CheXagent training data

Sources checked on 2026-12-07:
- Model card, StanfordAIMI/CheXagent-2-3b (https://huggingface.co/StanfordAIMI/CheXagent-2-3b): no training-data
  section; cites arXiv:2401.12208; license MIT.
- Chen Z, et al. "A Vision-Language Foundation Model to Enhance Efficiency of Chest X-ray Interpretation."
  arXiv:2401.12208 v2 (18 Dec 2024; v1 22 Jan 2024 titled "CheXagent: Towards a Foundation Model for Chest X-Ray
  Interpretation"). States: "we first collected 32 publicly available datasets from diverse institutions" (the list
  includes ChestXray14, VinDr-CXR, MIMIC-CXR, CheXpert, OpenI, PadChest, SIIM, RSNA, BRAX); "We strictly followed
  the official or traditional dataset splits (training, validation, and test) to prevent data leakage"; "the OpenI
  dataset was held out from training." It describes a model with 3.1 billion parameters.
- Not verified: that the released CheXagent-2-3b checkpoint is the model described in v2, and which splits or tasks
  of each source dataset entered training.

| Our evaluation data | Dataset-level overlap | Image-level overlap | Classification |
|---|---|---|---|
| NIH ChestX-ray14 (5,600 images; 499 pairs) | ChestXray14 is a listed source | Our sample was drawn from all on-disk images without reference to the official train/test lists, which are not on disk | **Confirmed dataset in sources; image-level unknown** (suspected for images in the official training split) |
| VinDr-CXR (3,000 images; 153 findings) | VinDr-CXR is a listed source | Our images come from VinDr's official training split (Kaggle release); the paper says official splits were followed | **Suspected image-level overlap** (not confirmed: per-task use undocumented) |
| Indiana / OpenI (544 images) | Listed, but "held out from training" | — | **No overlap, per the authors' statement** |
| MIMIC-CXR (46 review pairs) | MIMIC-CXR is a listed source | Split membership of our pairs in the official MIMIC-CXR split not checked | **Confirmed dataset in sources; image-level unknown** |
| CheXpert Plus (60 images on disk; not in the final review set) | CheXpert is a listed source | CheXpert Plus shares images with CheXpert | Suspected; not used in reported results |
| Montefiore (20 images) | Not public | — | **No overlap expected** (private clinical data) |

No overlap claim in this audit is based on AUC. The earlier draft sentence "CheXagent's very high performance on
VinDr-CXR (AUC 0.98–0.999) suggests that it saw these images" must be removed (Section 7).

## 5. Corrected VinDr-CXR label description

`results/vindr_external_validation.md` (header line) states "VinDr-CXR test split: 3000 images ... 5-radiologist
consensus labels." That text was carried over from the original protocol (`5280b43`) and is incorrect for the data
actually used after Amendment 2 (`73a9d4f`, `vindr_amendment_2_data_source.md`). Correct description:

> VinDr-CXR, Kaggle "VinBigData Chest X-ray Abnormalities Detection" (2021) release, which is VinDr-CXR's training
> split (15,000 labeled images, each read independently by three radiologists, with no consensus label). We used a
> label-independent random sample of 3,000 images. A finding was labeled present if at least two of the three
> readers drew at least one box for it; otherwise absent. Pulmonary edema is not a class in this release. Patient
> identifiers are not available. (Folder and file names ending in "_test" in the derived data refer to our sample,
> not to VinDr's official test split.)

## 6. Patient-level separation

| Comparison | Result | Source |
|---|---|---|
| NIH development random (3,500) vs test random (1,500) | 0 shared patients | companion report, Section 6 |
| NIH development supplement (420) vs test supplement (180) | 0 | same |
| Random vs supplement (all four pairings) | 0 | same |
| Images per patient within each NIH group | 1 | same |
| 499 prior images in any NIH group | 0 of 499 | same |
| Prior-image patients in development (random or supplement) or test supplement | 0 | same; each prior belongs to the same patient as its test-split current image, by design |
| NIH radiologist-review pairs (20) | All 40 images are in the 499-pair set; all 20 patients are in the test random group; none in development | same. **Disclose:** the same 20 pairs appear in the presence analysis and the radiologist review |
| NIH grounding set (947 findings, 699 patients) | 42 patients also have a different image in the test split | `results/review_analyses.md` |
| Indiana dev (381) vs test (163) | Split by image; no patient identifiers | `split_indiana_70_30.json` |
| VinDr | No patient identifiers | Amendment 2 |
| MIMIC-CXR training/validation vs the 46 review pairs | Not verifiable here; needs the training split | Pending written confirmation from the training team; 5 review pairs share a patient with another review pair |

## 7. Statements that overstate, and revised wording

Locations refer to `experiments/build_manuscript.py` and to the draft sections exchanged on 2026-12-05/06.

| # | Location | Current wording (abridged) | Problem | Revised wording |
|---|---|---|---|---|
| 1 | build_manuscript.py:548–553 (engine) | "...REFUTING if its upper bound is at most 0.2 and the upper bound of an empirical-band LR is also at most 0.2 ... frozen (tag evidence-engine-v1.0, 2026-09-27)." | Omits that the empirical refuting check was added after the first test evaluation | Add: "The empirical-band requirement for REFUTING was added after the original rule (likelihood-ratio bound only) had been evaluated on the NIH test images and had not met its criterion for some conditions; the amended rule was then evaluated on the same images. NIH refuting results are therefore test-informed. The SUPPORTING rule was not changed." |
| 2 | Draft Methods 3.6 / Table 2 note "frozen thresholds ... evaluated on the test set" and dataset table "Held-out threshold evaluation" | Implies a clean held-out test of all thresholds | "The supporting cut-offs were evaluated on the NIH test set as specified before any engine result was seen; the test images had earlier been used for raw-score checks. The refuting cut-offs were evaluated after a test-informed amendment. VinDr-CXR provides an independent, pre-registered evaluation of the frozen engine." |
| 3 | build_manuscript.py:510–513 (training provenance table) | NIH: "Unknown for CheXagent"; VinDr: "Unknown; our images come from the public training release" | Understates what the paper documents | NIH: "ChestXray14 is among CheXagent's source datasets; image-level overlap unknown." VinDr: "VinDr-CXR is among CheXagent's source datasets and our images come from its official training split; image-level overlap suspected, not confirmed." |
| 4 | Draft Methods 3.3 | "CheXagent's very high performance on VinDr-CXR (AUC 0.98–0.999) suggests that it saw these images." | Infers overlap from AUC | Delete. Replace with the sentence in row 3. |
| 5 | build_manuscript.py:262–266 (abstract) and 641–648 (3.8 Cases) | "Two radiologists independently evaluated a selected sample of 100 prior-current pairs (60 held-out MIMIC-CXR, 20 CheXpert Plus, 20 NIH)" | Wrong sample; "independently" implies blinding | "Two radiologists rated 66 selected prior-current pairs (20 NIH ChestX-ray14, 26 from an earlier MIMIC-CXR set, 20 held-out MIMIC-CXR; 19 pairs rated by both). Raters saw the reference report and the model outputs." |
| 6 | build_manuscript.py:292–302 (Introduction) | "CheXagent independently evaluates ... Because the checker never sees the claim it is checked against, it cannot simply agree with it" | CheXagent receives the condition name; "cannot simply agree" is too strong | "CheXagent evaluates a predefined list of conditions without receiving MedGemma's report text, stated side, or certainty; it is told only the condition name. This limits, but does not remove, the chance that the check repeats the draft." |
| 7 | build_manuscript.py:836 and 909 | "on an unseen dataset" | MedGemma's pretraining data are not fully documented | "on a dataset not used in its fine-tuning" |
| 8 | build_manuscript.py:1021–1025 (S8) | Cut-offs 0.4285, 0.005, 0.8025, 0.4905, 0.0005, 0.014, 0.0195 | Values from a 0.0005 search grid, not the engine's stored values | Use the stored values (4 decimals): supporting 0.8006, 0.7427, 0.4280, 0.8022, 0.4900, 0.7908; refuting 0.0145, < 0.02, 0.0052, none, 0.0006, < 0.02; add calibrated ranges |
| 9 | build_manuscript.py:1046–1075 (S9 log and timeline caption) | Engine row lists only Indiana and NIH as prior evidence; VinDr Part A absent; "Each protocol and amendment was committed before its results" | Omits that D3 followed D2's test results; omits the independent VinDr evaluation | Engine row, "development evidence already known": "CheXagent on Indiana; NIH raw-score test diagnostics (14b4dde); D2 engine-state results on the NIH test set (9871ee8) before the refuting amendment (aee83a3)". Add row: "Engine external validation (VinDr), protocol 5280b43 (09-27), data-source amendment 73a9d4f (10-04), results 4357857 (10-05); no VinDr data seen before". Add to caption: "The REFUTING amendment was committed after the first test-set results." |
| 10 | Draft Results / slides 7 and 9 ("Held-out threshold evaluation") and Table 3 refuting LRs | Bootstrap intervals 0.00–0.00 and lower bounds of 0 | Degenerate | Report score intervals (Section 3) with the bootstrap as the pre-specified method, and label NIH refuting as test-informed |
| 11 | build_manuscript.py:464 / draft dataset table (VinDr) | Correct in the builder ("3,000 training-set images ... present if at least 2 of the 3 marked it") | `vindr_external_validation.md` header is wrong | Use the description in Section 5; do not cite the header |
| 12 | Draft dataset table, NIH review pairs | Not stated that the 20 NIH review pairs are part of the 499-pair test set | Same images in two analyses | Add: "The 20 NIH review pairs were drawn from the 499 test pairs." |

## 8. Experiment provenance

| Experiment | Dataset (n) | Purpose | Protocol commit | Prior exposure to these data | Amendments | Evaluation independence | Main limitations |
|---|---|---|---|---|---|---|---|
| p_present discovery | Indiana / OpenI (544; dev 381, test 163) | Develop CheXagent yes/no scoring; comparator calibration | None before analysis (tag ppresent-validation-v1, `14b4dde`) | None | — | Discovery (not independent) | Selected sample; MeSH labels; query chosen on these images |
| p_present validation A/B/C | NIH random 5,000 + supplement 600 | Calibration and raw-score transfer | Freeze of NIH parameters (16:22, inside file), committed `14b4dde` | Indiana results | — | Development / test split by patient; test used for raw-score diagnostics | NLP labels; CheXagent source dataset |
| Engine D1/D2 | NIH test random 1,500 (+180 supplement) | First evaluation of engine states | `47c6b64` | Raw-score test diagnostics (`14b4dde`) | — | Supporting: pre-specified engine-state evaluation on a previously used test set | As above |
| Engine D3 (refuting amendment) and v1.0 freeze | NIH dev random + supplement (bands); NIH test (evaluation) | Add empirical refuting check | `aee83a3`; freeze `a277a8a`; runtime `c30c5d7` | D2 test results (`9871ee8`); development supplement used for Youden/target thresholds (`14b4dde`) | — | **Test-informed** for refuting | Score bands built and test evaluated in one run; zero-event intervals |
| Engine external validation (Part A) | VinDr-CXR Kaggle-derived 3,000 | Independent test of frozen v1.0 | `5280b43` (09-27, after freeze) | None ("committed before the data was on this machine") | Amendment 2 data source `73a9d4f` (10-04, before data) | **Independent, pre-registered** | Suspected CheXagent image-level overlap; only cardiomegaly, effusion, consolidation evaluable; header text wrong |
| E1 laterality | VinDr-CXR, 153 one-sided findings | Effect of naming a side | Amendment 1 `daeb6fa` (10-04) | VinDr Part A protocol only; exploratory side agreement on NIH and Indiana dev | Amendment 2 `73a9d4f` | **Independent, pre-registered** | Suspected CheXagent overlap; 2 of 4 conditions evaluable |
| Provisional cut-offs (7 conditions) | NIH dev (fit), NIH test (check) | Extend states to 7 conditions | `a4c832d` / values `2eefcb8` / code `cda34fe` (10-09) | NIH test used in D2/D3 and E2 | — | Selection used the NIH test set | Not independent of E4 test images |
| E2 presence, CheXagent vs MAIRA-2 | NIH test 1,500; Indiana 544; VinDr 3,000 | Checker comparison | `79578de` (10-13); A1 `9459f6d`; A2 `9a14988` | All three datasets previously read with CheXagent | A1, A2 | Pre-registered comparison; not independent of earlier CheXagent use | CheXagent source datasets (NIH, VinDr) |
| E4 fusion, base MedGemma | NIH 499 pairs | Report + checker | `ed54d95` (10-19) | E2 results | — | Pre-registered | Labels from current image; placeholders for prior report |
| E4 fusion, trained MedGemma | NIH 499 pairs | Report + checker | `9362ffb` (10-24) | Settings a and b | — | Pre-registered (H3, H3b); CheXagent-alone comparisons exploratory | As above |
| Radiologist review | 66 pairs (20 NIH from the 499; 46 MIMIC-CXR) | Rate findings, flags, change, boxes | `9bad291` (11-13), after form A was read | NIH pairs used in E4 | — | **Exploratory** (analyses chosen after scores) | Not blinded; selected cases; κ low for change |
| Montefiore external check | 20 patients, single image | Exploratory external detection | None | None | — | Exploratory | 10 positives; infant cases; one corrected reading |
| This audit | All of the above | Re-verification and sensitivity intervals | None (post hoc) | All results known | — | Post hoc | Score intervals are a sensitivity analysis, not pre-specified |

## 9. Files

- `experiments/evidence_engine_audit.py` — read-only audit script (new).
- `experiments/results/evidence_engine_audit_final_20261207-181228.md` — computed tables.
- `experiments/results/evidence_engine_audit_final_report_20261207.md` — this report.
- Superseded, not committed: `experiments/results/evidence_engine_audit_20261206-183349.md` (first run, without
  Sections 7–8 and the extended patient checks).
