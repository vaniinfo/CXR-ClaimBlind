# Evidence Engine v1.0: held-out evaluation audit (2026-12-07)

Read-only audit by `experiments/evidence_engine_audit.py`. No threshold, parameter, reading, or earlier report was changed, and no model was run.

## 0. Provenance

| Item | File | First commit | Last commit | SHA-256 (12) |
|---|---|---|---|---|
| Engine bundle | `medrax/evidence/evidence_engine_v1.0.json` | a277a8a 2026-09-27 16:46 | a277a8a 2026-09-27 16:46 | a39b20af001f |
| Engine specification | `medrax/evidence/EVIDENCE_ENGINE_V1.md` | a277a8a 2026-09-27 16:46 | a277a8a 2026-09-27 16:46 | ae93974f47e6 |
| Runtime | `medrax/evidence/engine.py` | c30c5d7 2026-09-27 16:49 | c30c5d7 2026-09-27 16:49 | 7e2a7dafc43a |
| D1/D2 protocol | `experiments/evidence_engine_design.md` | 47c6b64 2026-09-27 16:36 | 47c6b64 2026-09-27 16:36 | cd46e0213fc0 |
| D1/D2 script | `experiments/evidence_engine_d1_d2.py` | 47c6b64 2026-09-27 16:36 | 47c6b64 2026-09-27 16:36 | f72cd60e8a3b |
| D1/D2 report | `experiments/results/evidence_engine_d1_d2.md` | 9871ee8 2026-09-27 16:37 | 9871ee8 2026-09-27 16:37 | 6832615a7251 |
| D3 protocol | `experiments/evidence_engine_d3_design.md` | aee83a3 2026-09-27 16:42 | aee83a3 2026-09-27 16:42 | 1cb89235b6d5 |
| D3 script | `experiments/evidence_engine_d3.py` | aee83a3 2026-09-27 16:42 | aee83a3 2026-09-27 16:42 | f81b4c364b5d |
| D3 empirical bands | `experiments/results/nih_dev_empirical_bands.json` | 3643e42 2026-09-27 16:43 | 3643e42 2026-09-27 16:43 | f6fb7df6f27b |
| D3 report | `experiments/results/evidence_engine_d3.md` | 3643e42 2026-09-27 16:43 | 3643e42 2026-09-27 16:43 | e2786f30e2b2 |
| NIH Platt parameters | `experiments/results/nih_frozen_dev_params.json` | 14b4dde 2026-09-27 16:28 | 14b4dde 2026-09-27 16:28 | e256455ec871 |
| NIH split | `experiments/results/split_nih_70_30.json` | 14b4dde 2026-09-27 16:28 | 14b4dde 2026-09-27 16:28 | 79e83a88c7bd |
| NIH readings | `experiments/results/ppresent_nih.jsonl` | 14b4dde 2026-09-27 16:28 | 14b4dde 2026-09-27 16:28 | 8344d22b3145 |

Provisional cut-offs for the other 7 conditions: first commit `cda34fe 2026-10-09 09:40 Provisional cut-offs: scoring, fitting/checking and assess() for the review tool`.
Engine bundle commits: 1 (unchanged since it was frozen). Checksums verified on load by the runtime.

## 1. Exact decision boundaries (frozen bundle, primary rule 5 / 0.2)

Runtime rule (engine.py): INSUFFICIENT if dev positives < 20 or p outside [p_min, p_max]; else SUPPORTING if p ≥ p_support; else REFUTING if p ≤ p_refute **and** the development band containing p has empirical upper bound ≤ 0.2 (band = edges[i] ≤ p < edges[i+1]); else UNCERTAIN.

| Condition | Dev positives | p_support (≥) | p_refute, Platt (≤) | Bands confirming refutation | Effective refuting region | Calibrated range [p_min, p_max] |
|---|---|---|---|---|---|---|
| cardiomegaly | 80 | 0.8005922 | 0.0144857 | [0, 0.02) | 0 ≤ p ≤ 0.0144857 | [0, 0.991] |
| pleural effusion | 180 | 0.7426905 | 0.0276524 | [0, 0.02) | 0 ≤ p < 0.02 | [0, 0.991] |
| pneumothorax | 43 | 0.4280039 | 0.0051685 | [0, 0.02) | 0.001 ≤ p ≤ 0.0051685 | [0.001, 0.941] |
| consolidation | 62 | 0.8021839 | 0.0005639 | none | none | [0, 0.906] |
| pulmonary edema | 24 | 0.4900013 | 0.0005988 | [0, 0.02) | 0 ≤ p ≤ 0.0005988 | [0, 0.938] |
| atelectasis | 218 | 0.7908406 | 0.0573242 | [0, 0.02) | 0.001 ≤ p < 0.02 | [0.001, 0.965] |

Recorded p_present on the test images has at most 3 decimal places (smallest non-zero value 0.001). Boundaries finer than this cannot be distinguished in practice; e.g. a refuting limit of 0.0006 admits only p = 0.000.

## 2. State counts on the NIH test split, random part (n = 1,500), frozen runtime engine

| Condition | Pos / neg | SUPPORTING (pos / neg) | UNCERTAIN: weak (pos / neg) | UNCERTAIN: refuting not confirmed (pos / neg) | REFUTING (pos / neg) | INSUFFICIENT: outside range (pos / neg) | Total |
|---|---|---|---|---|---|---|---|
| cardiomegaly | 35 / 1465 | 18 / 50 | 16 / 539 | 0 / 0 | 1 / 876 | 0 / 0 | 1500 |
| pleural effusion | 77 / 1423 | 50 / 63 | 18 / 498 | 1 / 82 | 8 / 780 | 0 / 0 | 1500 |
| pneumothorax | 18 / 1482 | 8 / 32 | 5 / 1200 | 0 / 0 | 1 / 247 | 4 / 3 | 1500 |
| consolidation | 27 / 1473 | 3 / 10 | 22 / 1393 | 1 / 66 | 0 / 0 | 1 / 4 | 1500 |
| pulmonary edema | 10 / 1490 | 5 / 35 | 3 / 1168 | 0 / 0 | 0 / 286 | 2 / 1 | 1500 |
| atelectasis | 93 / 1407 | 41 / 56 | 43 / 718 | 4 / 221 | 1 / 409 | 4 / 3 | 1500 |

No case was classified FEW_DEV_POSITIVES (all six conditions have ≥ 20 development positives).

## 3. Reconciliation with the committed reports

Recomputed share = count / 1,500, rounded to 0.1%, versus `evidence_engine_d3.md` (Internal reasons). D3 order: SUPPORTING, REFUTING, WEAK_EVIDENCE, REFUTING_NOT_EMPIRICALLY_CONFIRMED, OUTSIDE_SUPPORT, FEW_DEV_POSITIVES.

| Condition | Recomputed (counts) | Reported (D3) | Match |
|---|---|---|---|
| cardiomegaly | 68 (4.5%), 877 (58.5%), 555 (37.0%), 0 (0.0%), 0 (0.0%), 0 (0.0%) | 4.5%, 58.5%, 37.0%, 0.0%, 0.0%, 0.0% | yes |
| pleural effusion | 113 (7.5%), 788 (52.5%), 516 (34.4%), 83 (5.5%), 0 (0.0%), 0 (0.0%) | 7.5%, 52.5%, 34.4%, 5.5%, 0.0%, 0.0% | yes |
| pneumothorax | 40 (2.7%), 248 (16.5%), 1205 (80.3%), 0 (0.0%), 7 (0.5%), 0 (0.0%) | 2.7%, 16.5%, 80.3%, 0.0%, 0.5%, 0.0% | yes |
| consolidation | 13 (0.9%), 0 (0.0%), 1415 (94.3%), 67 (4.5%), 5 (0.3%), 0 (0.0%) | 0.9%, 0.0%, 94.3%, 4.5%, 0.3%, 0.0% | yes |
| pulmonary edema | 40 (2.7%), 286 (19.1%), 1171 (78.1%), 0 (0.0%), 3 (0.2%), 0 (0.0%) | 2.7%, 19.1%, 78.1%, 0.0%, 0.2%, 0.0% | yes |
| atelectasis | 97 (6.5%), 410 (27.3%), 761 (50.7%), 225 (15.0%), 7 (0.5%), 0 (0.0%) | 6.5%, 27.3%, 50.7%, 15.0%, 0.5%, 0.0% | yes |

All six rows match: yes.

## 4. Observed likelihood ratios and confidence intervals

Observed LR for a state = (positives in state / all positives) ÷ (negatives in state / all negatives). Pre-specified CI: 2,000-sample image-level percentile bootstrap (D2/D3). The bootstrap for REFUTING is reproduced here with D3's own resample draws (seed 20260927 + 3). For SUPPORTING, D2's draws depend on the order of earlier random calls, so the same bootstrap is re-run with D3's draws; small differences from D2 in the last digit are expected.

Sensitivity intervals (not pre-specified, added in this audit): (a) asymptotic score interval for a ratio of two independent proportions (Koopman 1984; Miettinen & Nurminen 1985 without the n/(n−1) factor); (b) conservative Clopper–Pearson ratio bounds, the method pre-specified in the D3 protocol for the development bands. Both stay valid when no positive falls in the state.

| Condition | State | Pos in state / pos | Neg in state / neg | Observed LR | Bootstrap 95% CI (resamples with LR = 0 / used) | Score 95% CI | Clopper–Pearson 95% CI |
|---|---|---|---|---|---|---|---|
| cardiomegaly | SUPPORTING | 18 / 35 | 50 / 1465 | 15.1 | 9.69–22.9 (0 / 2000) | 9.60–22.3 | 7.60–27.0 |
| cardiomegaly | REFUTING | 1 / 35 | 876 / 1465 | 0.05 | 0.00–0.17 (677 / 2000) | 0.01–0.24 | 0.00–0.26 |
| pleural effusion | SUPPORTING | 50 / 77 | 63 / 1423 | 14.7 | 11.0–19.7 (0 / 2000) | 10.9–19.5 | 9.45–22.1 |
| pleural effusion | REFUTING | 8 / 77 | 780 / 1423 | 0.19 | 0.08–0.32 (0 / 2000) | 0.10–0.35 | 0.08–0.37 |
| pneumothorax | SUPPORTING | 8 / 18 | 32 / 1482 | 20.6 | 9.18–36.4 (1 / 2000) | 10.5–35.6 | 7.09–46.7 |
| pneumothorax | REFUTING | 1 / 18 | 247 / 1482 | 0.33 | 0.00–1.15 (742 / 2000) | 0.06–1.55 | 0.01–1.84 |
| consolidation | SUPPORTING | 3 / 27 | 10 / 1473 | 16.4 | 0.00–47.4 (100 / 2000) | 4.95–50.1 | 1.89–89.4 |
| consolidation | REFUTING | 0 / 27 | 0 / 1473 | not applicable (state never assigned) | – | – | – |
| pulmonary edema | SUPPORTING | 5 / 10 | 35 / 1490 | 21.3 | 6.79–39.5 (20 / 2000) | 9.50–37.6 | 5.75–49.5 |
| pulmonary edema | REFUTING | 0 / 10 | 286 / 1490 | 0.00 | 0.00–0.00 (2000 / 2000) | 0.00–1.45 | 0.00–1.79 |
| atelectasis | SUPPORTING | 41 / 93 | 56 / 1407 | 11.1 | 7.79–15.8 (0 / 2000) | 7.80–15.5 | 6.58–18.1 |
| atelectasis | REFUTING | 1 / 93 | 409 / 1407 | 0.04 | 0.00–0.12 (727 / 2000) | 0.01–0.20 | 0.00–0.22 |

## 5. Operational fallback rule

The 0.5 fallback (p ≥ 0.5 supporting, p < 0.5 against, used only by the review tool for scores outside the calibrated range) appears in the D2/D3 scripts or the runtime: no. In the evaluation, scores outside the calibrated range are INSUFFICIENT DATA (Section 2) and are not counted as supporting or refuting.

## 6. Patient disjointness (NIH)

| Group | Images | Patients |
|---|---|---|
| dev random | 3500 | 3500 |
| test random | 1500 | 1500 |
| dev supplement | 420 | 420 |
| test supplement | 180 | 180 |

| Pair of groups | Shared patients |
|---|---|
| dev random – test random | 0 |
| dev random – dev supplement | 0 |
| dev random – test supplement | 0 |
| test random – dev supplement | 0 |
| test random – test supplement | 0 |
| dev supplement – test supplement | 0 |

### 499 longitudinal pairs

- Current images in the random test split: 499 of 499.
- Prior images in any of the four groups: 0 of 499.
- Prior-image patients also in development (random or supplement): 0; in test supplement: 0 (each prior belongs, by design, to the same patient as its test-split current image).

### NIH radiologist-review pairs

- NIH pairs in the review workbook: 20 (40 images, 20 patients).
- Review images found in each group: dev random 0, test random 20, dev supplement 0, test supplement 0; in the 499-pair list: 40.
- Review patients in each group: dev random 0, test random 20, dev supplement 0, test supplement 0.

## 7. Interval method check: VinDr REFUTING (counts recomputed from `vindr_readings.jsonl`)

The likelihood ratio of a state is a ratio of two independent proportions: P(state | positive) ÷ P(state | negative). An interval for it must carry the uncertainty of both. The table compares (i) an interval for the false-refutation proportion alone (numerator only; not an LR interval), (ii) the score interval for the ratio (closed form), (iii) the same score interval found numerically (independent check), and (iv) the Clopper–Pearson ratio bounds (both proportions).

| Condition | Engine | Positives refuted / positives | Negatives refuted / negatives | (i) proportion only, 95% upper | (ii) score, closed form | (iii) score, numerical | (iv) Clopper–Pearson ratio |
|---|---|---|---|---|---|---|---|
| cardiomegaly | NIH (primary) | 0 / 358 | 1434 / 2642 | 0.0103 | 0.0000–0.0196 | 0.0000–0.0196 | 0.0000–0.0196 |
| cardiomegaly | Indiana (comparator) | 0 / 358 | 1515 / 2642 | 0.0103 | 0.0000–0.0185 | 0.0000–0.0185 | 0.0000–0.0185 |
| pleural effusion | NIH (primary) | 0 / 120 | 2224 / 2880 | 0.0303 | 0.0000–0.0402 | 0.0000–0.0402 | 0.0000–0.0400 |
| pleural effusion | Indiana (comparator) | 0 / 120 | 1600 / 2880 | 0.0303 | 0.0000–0.0558 | 0.0000–0.0558 | 0.0000–0.0564 |

## 8. Zero-event and degenerate intervals (primary rule 5 / 0.2)

Scanned: every SUPPORTING and REFUTING likelihood ratio in `evidence_engine_d1_d2.md` (primary and secondary tables), `evidence_engine_d3.md` (primary and secondary), and `vindr_external_validation.md` (primary endpoints), for both calibration sources. States were recomputed with D3's own code (NIH) or the frozen runtime engines (VinDr). Listed when the interval is degenerate or unreliable: zero positives in the state (LR = 0), zero negatives (LR infinite or capped), an interval of zero width, or a bootstrap lower bound of 0 although positives were observed in the state. Revised intervals: score interval (primary revision) and Clopper–Pearson ratio bounds (conservative).

| Setting | Condition | Calibration | State | Pos in state / pos | Neg in state / neg | Reported LR [bootstrap CI] | Recomputed LR | Score 95% CI | Clopper–Pearson 95% CI | Problem |
|---|---|---|---|---|---|---|---|---|---|---|
| NIH test, random (n = 1,500), D2 (Platt only) | cardiomegaly | NIH | REFUTING | 1 / 35 | 876 / 1465 | 0.05 [0.00–0.16] | 0.05 | 0.01–0.24 | 0.00–0.26 | bootstrap lower bound 0 |
| NIH test, random (n = 1,500), D3 / v1.0 | cardiomegaly | NIH | REFUTING | 1 / 35 | 876 / 1465 | 0.05 [0.00–0.17] | 0.05 | 0.01–0.24 | 0.00–0.26 | bootstrap lower bound 0 |
| NIH test, random (n = 1,500), D2 (Platt only) | cardiomegaly | Indiana | REFUTING | 1 / 35 | 1060 / 1465 | 0.04 [0.00–0.13] | 0.04 | 0.01–0.20 | 0.00–0.21 | bootstrap lower bound 0 |
| NIH test, random (n = 1,500), D3 / v1.0 | cardiomegaly | Indiana | REFUTING | 1 / 35 | 908 / 1465 | 0.05 [0.00–0.16] | 0.05 | 0.01–0.23 | 0.00–0.25 | bootstrap lower bound 0 |
| NIH test, random (n = 1,500), D2 (Platt only) | pneumothorax | NIH | REFUTING | 1 / 18 | 247 / 1482 | 0.33 [0.00–1.18] | 0.33 | 0.06–1.55 | 0.01–1.84 | bootstrap lower bound 0 |
| NIH test, random (n = 1,500), D3 / v1.0 | pneumothorax | NIH | REFUTING | 1 / 18 | 247 / 1482 | 0.33 [0.00–1.15] | 0.33 | 0.06–1.55 | 0.01–1.84 | bootstrap lower bound 0 |
| NIH test, random (n = 1,500), D2 (Platt only) | pneumothorax | Indiana | REFUTING | 1 / 18 | 803 / 1482 | 0.10 [0.00–0.37] | 0.10 | 0.02–0.48 | 0.00–0.53 | bootstrap lower bound 0 |
| NIH test, random (n = 1,500), D3 / v1.0 | pneumothorax | Indiana | REFUTING | 1 / 18 | 746 / 1482 | 0.11 [0.00–0.37] | 0.11 | 0.02–0.51 | 0.00–0.57 | bootstrap lower bound 0 |
| NIH test, random (n = 1,500), D2 (Platt only) | consolidation | NIH | SUPPORTING | 3 / 27 | 10 / 1473 | 16.4 [0.00–49.0] | 16.4 | 4.95–50.1 | 1.89–89.4 | bootstrap lower bound 0 |
| NIH test, random (n = 1,500), D2 (Platt only) | consolidation | NIH | REFUTING | 1 / 27 | 66 / 1473 | 0.83 [0.00–2.79] | 0.83 | 0.15–4.16 | 0.02–5.45 | bootstrap lower bound 0 |
| NIH test, random (n = 1,500), D2 (Platt only) | consolidation | Indiana | REFUTING | 0 / 27 | 325 / 1473 | 0.00 [0.00–0.00] | 0.00 | 0.00–0.57 | 0.00–0.64 | no positives in state; zero-width interval |
| NIH test, random (n = 1,500), D2 (Platt only) | pulmonary edema | NIH | REFUTING | 0 / 10 | 286 / 1490 | 0.00 [0.00–0.00] | 0.00 | 0.00–1.45 | 0.00–1.79 | no positives in state; zero-width interval |
| NIH test, random (n = 1,500), D3 / v1.0 | pulmonary edema | NIH | REFUTING | 0 / 10 | 286 / 1490 | 0.00 [0.00–0.00] | 0.00 | 0.00–1.45 | 0.00–1.79 | no positives in state; zero-width interval |
| NIH test, random (n = 1,500), D2 (Platt only) | pulmonary edema | Indiana | REFUTING | 0 / 10 | 553 / 1490 | 0.00 [0.00–0.00] | 0.00 | 0.00–0.75 | 0.00–0.89 | no positives in state; zero-width interval |
| NIH test, random (n = 1,500), D3 / v1.0 | pulmonary edema | Indiana | REFUTING | 0 / 10 | 553 / 1490 | 0.00 [0.00–0.00] | 0.00 | 0.00–0.75 | 0.00–0.89 | no positives in state; zero-width interval |
| NIH test, random (n = 1,500), D3 / v1.0 | atelectasis | NIH | REFUTING | 1 / 93 | 409 / 1407 | 0.04 [0.00–0.12] | 0.04 | 0.01–0.20 | 0.00–0.22 | bootstrap lower bound 0 |
| NIH test, random (n = 1,500), D2 (Platt only) | atelectasis | Indiana | SUPPORTING | 2 / 93 | 4 / 1407 | 7.56 [0.00–60.5] | 7.56 | 1.63–34.6 | 0.36–97.4 | bootstrap lower bound 0 |
| NIH test, random (n = 1,500), D3 / v1.0 | atelectasis | Indiana | REFUTING | 1 / 93 | 301 / 1407 | 0.05 [0.00–0.17] | 0.05 | 0.01–0.27 | 0.00–0.30 | bootstrap lower bound 0 |
| NIH test, random + supplement (n = 1,680), D2 (Platt only) | cardiomegaly | NIH | REFUTING | 1 / 85 | 914 / 1595 | 0.02 [0.00–0.07] | 0.02 | 0.00–0.11 | 0.00–0.12 | bootstrap lower bound 0 |
| NIH test, random + supplement (n = 1,680), D3 / v1.0 | cardiomegaly | NIH | REFUTING | 1 / 85 | 914 / 1595 | 0.02 [0.00–0.07] | 0.02 | 0.00–0.11 | 0.00–0.12 | bootstrap lower bound 0 |
| NIH test, random + supplement (n = 1,680), D2 (Platt only) | cardiomegaly | Indiana | REFUTING | 2 / 85 | 1121 / 1595 | 0.03 [0.00–0.09] | 0.03 | 0.01–0.12 | 0.00–0.12 | bootstrap lower bound 0 |
| NIH test, random + supplement (n = 1,680), D3 / v1.0 | cardiomegaly | Indiana | REFUTING | 1 / 85 | 948 / 1595 | 0.02 [0.00–0.06] | 0.02 | 0.00–0.11 | 0.00–0.11 | bootstrap lower bound 0 |
| NIH test, random + supplement (n = 1,680), D2 (Platt only) | pneumothorax | NIH | REFUTING | 2 / 68 | 252 / 1612 | 0.19 [0.00–0.49] | 0.19 | 0.05–0.65 | 0.02–0.74 | bootstrap lower bound 0 |
| NIH test, random + supplement (n = 1,680), D3 / v1.0 | pneumothorax | NIH | REFUTING | 2 / 68 | 252 / 1612 | 0.19 [0.00–0.48] | 0.19 | 0.05–0.65 | 0.02–0.74 | bootstrap lower bound 0 |
| NIH test, random + supplement (n = 1,680), D3 / v1.0 | pneumothorax | Indiana | REFUTING | 3 / 68 | 769 / 1612 | 0.09 [0.00–0.21] | 0.09 | 0.03–0.26 | 0.02–0.27 | bootstrap lower bound 0 |
| NIH test, random + supplement (n = 1,680), D2 (Platt only) | consolidation | NIH | REFUTING | 1 / 77 | 67 / 1603 | 0.31 [0.00–1.13] | 0.31 | 0.05–1.70 | 0.01–2.16 | bootstrap lower bound 0 |
| NIH test, random + supplement (n = 1,680), D2 (Platt only) | consolidation | Indiana | REFUTING | 1 / 77 | 326 / 1603 | 0.06 [0.00–0.21] | 0.06 | 0.01–0.34 | 0.00–0.38 | bootstrap lower bound 0 |
| NIH test, random + supplement (n = 1,680), D2 (Platt only) | pulmonary edema | NIH | REFUTING | 0 / 59 | 288 / 1621 | 0.00 [0.00–0.00] | 0.00 | 0.00–0.34 | 0.00–0.38 | no positives in state; zero-width interval |
| NIH test, random + supplement (n = 1,680), D3 / v1.0 | pulmonary edema | NIH | REFUTING | 0 / 59 | 288 / 1621 | 0.00 [0.00–0.00] | 0.00 | 0.00–0.34 | 0.00–0.38 | no positives in state; zero-width interval |
| NIH test, random + supplement (n = 1,680), D2 (Platt only) | pulmonary edema | Indiana | REFUTING | 0 / 59 | 560 / 1621 | 0.00 [0.00–0.00] | 0.00 | 0.00–0.18 | 0.00–0.19 | no positives in state; zero-width interval |
| NIH test, random + supplement (n = 1,680), D3 / v1.0 | pulmonary edema | Indiana | REFUTING | 0 / 59 | 560 / 1621 | 0.00 [0.00–0.00] | 0.00 | 0.00–0.18 | 0.00–0.19 | no positives in state; zero-width interval |
| NIH test, random + supplement (n = 1,680), D3 / v1.0 | atelectasis | NIH | REFUTING | 1 / 120 | 415 / 1560 | 0.03 [0.00–0.11] | 0.03 | 0.01–0.17 | 0.00–0.19 | bootstrap lower bound 0 |
| NIH test, random + supplement (n = 1,680), D2 (Platt only) | atelectasis | Indiana | SUPPORTING | 2 / 120 | 5 / 1560 | 5.20 [0.00–29.4] | 5.20 | 1.17–22.8 | 0.27–56.6 | bootstrap lower bound 0 |
| NIH test, random + supplement (n = 1,680), D3 / v1.0 | atelectasis | Indiana | REFUTING | 1 / 120 | 306 / 1560 | 0.04 [0.00–0.15] | 0.04 | 0.01–0.23 | 0.00–0.26 | bootstrap lower bound 0 |
| VinDr-CXR (n = 3,000), v1.0 | cardiomegaly | NIH | REFUTING | 0 / 358 | 1434 / 2642 | 0.00 [0.00–0.00] | 0.00 | 0.00–0.02 | 0.00–0.02 | no positives in state; zero-width interval |
| VinDr-CXR (n = 3,000), v1.0 | cardiomegaly | Indiana | REFUTING | 0 / 358 | 1515 / 2642 | 0.00 [0.00–0.00] | 0.00 | 0.00–0.02 | 0.00–0.02 | no positives in state; zero-width interval |
| VinDr-CXR (n = 3,000), v1.0 | pleural effusion | NIH | REFUTING | 0 / 120 | 2224 / 2880 | 0.00 [0.00–0.00] | 0.00 | 0.00–0.04 | 0.00–0.04 | no positives in state; zero-width interval |
| VinDr-CXR (n = 3,000), v1.0 | pleural effusion | Indiana | REFUTING | 0 / 120 | 1600 / 2880 | 0.00 [0.00–0.00] | 0.00 | 0.00–0.06 | 0.00–0.06 | no positives in state; zero-width interval |

Cells scanned: 73; listed: 38; recomputed point estimates differing from the reported value by more than rounding: 0.

