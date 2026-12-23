# CXR-ClaimBlind

**Longitudinal Chest X-ray Report Generation and Claim-Blinded Verification Using a Multi-Model Evidence Assessment Framework**

This repository contains the code, protocols and analysis scripts for a research study of AI-generated chest
radiograph reports. The study asks whether a second model can check the findings in a generated report using
evidence from the image, without being shown the claim it is checking.

<p align="center">
  <img src="docs/overview.png" alt="Overall flow: (A) MedGemma writes a longitudinal report from the prior and current chest X-rays and clinical notes; (B) CheXagent collects claim-blinded evidence, checking each reported condition (EDV) and screening the X-rays for all conditions (IXA); (C) the presence scores are compared with condition-specific support cut-offs to flag findings as Agree, Not agree or Consider; (D) a radiologist reviews the consolidated report." width="620">
</p>

<p align="center"><em>Overall flow of the framework: (A) longitudinal report generation, (B) claim-blinded evidence
collection, (C) calibrated evidence assessment, and (D) radiologist evaluation.</em></p>

## Quick start: run the pipeline on one radiograph

Most users will want to start here. A single notebook runs one chest radiograph through the whole framework and
prints an evidence-annotated report.

**1. Install**

```bash
git clone https://github.com/vaniinfo/CXR-ClaimBlind.git
cd CXR-ClaimBlind
python -m venv .venv
.venv/Scripts/pip install -e .   # Linux/macOS: .venv/bin/pip
cp .env.example .env             # then set the data and model locations for your computer
```

No script contains a path to a particular computer: all locations come from [`medrax/paths.py`](medrax/paths.py),
which reads the `.env` file. Python 3.10 or later is required.

**2. Run the demo notebook**

[`notebooks/pipeline_demo.ipynb`](notebooks/pipeline_demo.ipynb) runs a single chest radiograph (optionally with a
prior) through every step:

1. the fine-tuned MedGemma writes a longitudinal report;
2. a reader lists the findings the report states (a local language model through Ollama, or a rule-based reader);
3. CheXagent checks each stated finding claim-blinded (EDV) and screens 13 conditions (IXA);
4. the Evidence Engine assigns evidence states, and the notebook prints an evidence-annotated report with Agree /
   Not agree / Consider flags.

**Why a language model is the preferred reader.** Step 2 sounds simple, but radiology reports say the same thing
in many ways, and the reader decides which claims CheXagent is asked to check. A rule-based reader matches fixed
word lists and negation phrases ("no", "without", "resolved"). It works well on plain sentences, but it has known
gaps that we saw in our own reports:

- **Vague wording.** Reports often describe an "opacity" or "increased density" without naming a condition. A
  language model reads the context and can tell when an opacity is being described as consolidation or infiltrate.
  The rule reader cannot, so it misses these. In our comparison this was the main source of disagreement. On one
  test set, the language model's consolidation labels separated positive from negative images better (AUC 0.669 vs
  0.556, 17 positive images), but on a larger confirmation set the two readers did the same (0.510 vs 0.512). So
  the gap is real in the text, but its effect on results was small and not consistent.
- **Uncertainty that spills over.** In "the right lung appears partially collapsed (atelectatic) with a possible
  pleural effusion", the word "possible" refers to the effusion only. The rule reader also marked the atelectasis
  as possible, because it applies a hedge to the whole clause.
- **Report layout.** A rule that skipped the "Prior chest X-ray:" section of a report also skipped whole reports
  that began with a "Comparison ... to prior chest X-ray:" heading. We found and fixed this on the test set, but
  any new report style (for example, a new MedGemma version that writes FINDINGS / IMPRESSION sections) can break
  rules that were written for an older style.
- **Fixed vocabulary.** The rule reader only knows the 13 study conditions and the synonyms we listed. A language
  model can list any finding the report states, such as subcutaneous emphysema, hemothorax, or a misplaced line.

A language model has its own risks. It can misread a sentence or invent a finding. For that reason, the reader
used for the study's analyses (`ground_truth_locations` in
[`experiments/comparison_edv_pdf.py`](experiments/comparison_edv_pdf.py)) must quote the report sentence behind each
finding, and a finding whose quote is not in the report is rejected. The notebook's quicker language-model path
(`MedGemmaTool._extract_findings`) does not have this quote check. Use the rule-based reader when Ollama is not
available or for a quick check, and the quote-checked language-model reader for anything you plan to report.

**Before the first run**

- A CUDA GPU with about 10 GB free.
- `.env` filled in (see the install step above). The default demo images are read from `CXR_DATA_ROOT`, and
  `CXR_MEDGEMMA_TRAINED` must point to the fine-tuned MedGemma weights. The weights are in the team's Hugging Face
  repository, [vaniinfoorg/medgemma_trained](https://huggingface.co/vaniinfoorg/medgemma_trained/tree/main)
  (fine-tuned by team member Jay; access on request).
- Both environments installed: `.venv` runs the notebook, and `.venv-medgemma` writes the report. See
  [`docs/RUNNING.md`](docs/RUNNING.md).
- Jupyter in `.venv`:

```bash
.venv/Scripts/pip install jupyterlab ipykernel   # Linux/macOS: .venv/bin/pip
```

- **Optional:** Ollama with a reader model (`ollama pull qwen4`; set `READER_MODEL` in the notebook). Without
  Ollama, or with `READER_MODEL = "rules"`, the notebook uses a rule-based reader
  ([`experiments/rule_reader.py`](experiments/rule_reader.py)) that needs no language model. It covers the 13 study
  conditions only. In an exploratory comparison
  ([`experiments/rule_reader_eval.py`](experiments/rule_reader_eval.py)) it agreed with the study's LLM reader on
  99.2% to 99.9% of presence decisions, but read vague "opacity" descriptions as consolidation less often.
- **Optional, GPT reader:** an OpenAI GPT model can read the report instead of a local model. Set
  `READER_MODEL = "openai:<model name>"` in the notebook and put `OPENAI_API_KEY` in `.env`. It uses the same prompt
  as the local reader. The GPT reader was not used in the study, so its findings are not directly comparable with
  the study's results.

**Run it**

```bash
# Interactive: open notebooks/pipeline_demo.ipynb, choose the .venv kernel, and run all cells
.venv/Scripts/jupyter lab notebooks/pipeline_demo.ipynb

# Or headless: the executed copy is saved in logs/
.venv/Scripts/jupyter nbconvert --to notebook --execute --output-dir logs notebooks/pipeline_demo.ipynb
```

**Using your own image:** in the first code cell, set `CURRENT_IMAGE`, `PRIOR_IMAGE` (or `None` for a single
image), and, if available, `PRIOR_REPORT` and `INDICATION`. By default the notebook uses the first of the study's
public NIH ChestX-ray14 prior-current pairs.

**Output:** a run takes a few minutes. Each run creates `logs/pipeline_demo_<time>/` (git-ignored) with:

- the generated report;
- the extracted findings;
- CheXagent's scores and boxes;
- the screening table;
- `evidence_annotated_report.md`.

**Notes:**

- Different readers can extract slightly different findings from the same report.
- The EDV step scores the current image only.
- Interval-change statements are not checked.

This is a demonstration for research use only, not a validated clinical tool.

## The four-step framework

1. **Longitudinal report generation.** A fine-tuned MedGemma 1.5 4B model writes a chest radiograph report from the
   current and prior radiographs, describing current findings and change since the prior study.
2. **Claim-blinded evidence collection.** CheXagent collects evidence in two ways. Neither one ever gives it the
   report text or the report's stated presence, side or certainty. MAIRA-2 is used as a comparison model.

   - **2a. EDV (Evidence-Driven Validator): check the stated conditions.** First, the report reader lists the
     conditions the report states. For each one, CheXagent gets only the condition name, never the report's wording.
     It is asked "Please locate the following phrase: {condition}". If it draws a box, it is then asked "Is there
     {condition}?", which gives the presence score. If it draws no box, the finding is flagged for review.
   - **2b. IXA (Independent X-ray Analyzer): screen all 13 conditions.** CheXagent is asked "Is there
     {condition}?" for every one of the 13 conditions, whatever the report says. It does not depend on the reader,
     so it can run before, after or alongside 2a.

   | | 2a. EDV | 2b. IXA |
   |---|---|---|
   | Which conditions | Only those the report states (from the reader) | All 13 predefined conditions, on every image |
   | Purpose | Check what the report claims | Find what the report may have missed |
   | What CheXagent receives | The image and the condition name | The image and the condition name |
   | Questions asked | Locate, then "Is there {condition}?" | "Is there {condition}?" |
   | Flag it can lead to | Agree or Not agree | Consider (a possible omission) |

   Both use the same CheXagent model. IXA is independent of what the report says, but not of the checker, so the
   two are not statistically independent. In the review pairs and the notebook, both use the current image only.
   In the NIH analysis, IXA uses the prior and current images. The notebook numbers these steps 3a and 3b, because
   it counts the reader as its own Step 2.

   **The 13 predefined conditions.** They match 13 of the 14 NIH ChestX-ray14 labels (hernia is not used).

   | Group | Condition | In plain words |
   |---|---|---|
   | Principal six (calibrated cut-offs in the frozen Evidence Engine v1.0) | Cardiomegaly | Enlarged heart |
   | | Pleural effusion | Fluid between the lung and the chest wall |
   | | Pneumothorax | Air between the lung and the chest wall (collapsed lung) |
   | | Consolidation | An area of lung filled with fluid or other material instead of air |
   | | Pulmonary edema | Fluid in the lungs, often from heart failure |
   | | Atelectasis | Partial collapse of part of a lung |
   | Other seven (provisional cut-offs) | Pneumonia | Lung infection |
   | | Infiltration | A hazy area of the lung (a broad, less specific NIH label) |
   | | Emphysema | Damaged, overinflated air spaces, as in COPD (subcutaneous emphysema, air under the skin, does not count) |
   | | Nodule | A small round spot in the lung |
   | | Mass | A larger spot in the lung (usually over 3 cm) |
   | | Fibrosis | Scarring of the lung |
   | | Pleural thickening | Thickened lining around the lung |

   For the six principal conditions, the cut-offs were fitted on development data and frozen in Evidence Engine
   v1.0. The engine returns "insufficient data" for the other seven. In screening, they use provisional cut-offs
   instead, so their evidence states are less certain. The list is defined in
   [`experiments/edv_improvement.py`](experiments/edv_improvement.py) (`SIX` and `SEVEN`).
3. **Calibrated evidence assessment.** A frozen Evidence Engine turns each presence score into a condition-specific
   likelihood ratio and labels the evidence as supporting, uncertain (indeterminate), refuting, or insufficient data.
   The evidence is then compared with the report to produce review flags (Agree, Not agree, Consider). A Not agree
   flag asks for review; it does not mean the finding is wrong.

   **How CheXagent's yes probability is worked out.**
   1. CheXagent gets the image(s) and a yes/no question such as "Is there cardiomegaly?" It writes its answer one
      word piece (token) at a time, with no randomness.
   2. Before it picks the first word of the answer, the model gives every word in its vocabulary a raw score (a
      "logit"): how strongly it wants to say that word next.
   3. Only the spellings of yes ("Yes", " Yes", "yes", " yes", "YES") and of no ("No", " No", "no", " no", "NO") are
      kept.
   4. Those scores are converted so that the yes and no options add up to 1. The yes share is the presence score:
      P(yes) = yes / (yes + no).
   5. This one calculation is redone at full precision. At the model's normal reduced precision, the scores come out
      in coarse steps and the probabilities would bunch into a few values.
   6. If the answer does not start with yes or no (for example, "No significant findings" or a description), no
      score is recorded, and the case is left out of the analysis.

   The score says how the model splits its weight between "yes" and "no". It is not a calibrated chance that the
   patient has the condition. The Evidence Engine does that conversion (next part). Code:
   [`medrax/tools/xray_vqa.py`, `_yes_no_confidence`](medrax/tools/xray_vqa.py#L222).

   Real examples from NIH pair 00000116_013 (prior and current images, asked "Is there {condition} in the current
   chest X-ray?"):

   | Condition | Word CheXagent wrote | P(yes) | Evidence state (LR) | NIH label |
   |---|---|---|---|---|
   | Cardiomegaly | Yes | 0.885 | SUPPORTING (LR 8.7) | present |
   | Pleural effusion | Yes | 0.782 | SUPPORTING (LR 6.7) | absent |
   | Pneumothorax | Yes | 0.787 | SUPPORTING (LR 22.0) | absent |
   | Consolidation | Yes | 0.592 | UNCERTAIN | present |
   | Pneumonia | No | 0.481 | UNCERTAIN (provisional) | absent |
   | Emphysema | No | 0.034 | UNCERTAIN (provisional) | absent |

   What the examples show:
   - The written word follows the larger share. Consolidation at 0.592 was written "Yes", and pneumonia at 0.481
     was written "No", though both are close calls. The score keeps that closeness; the word hides it.
   - The same score means different things for different conditions. A pneumothorax score of 0.787 is far above
     its support cut-off (0.4285), so its LR is high. A pleural effusion score of 0.782 is only just above its
     cut-off (0.743).
   - SUPPORTING evidence can still disagree with the label. This patient has a chest tube, which may explain the
     pneumothorax "yes". The effusion may be real and missing from the NIH label. A SUPPORTING state is a review
     prompt for a radiologist, not a diagnosis.

   **How the cut-offs work.**
   - CheXagent's presence score is its probability of answering "yes" to "Is there {condition}?" (0 to 1).
   - The engine turns that score into a likelihood ratio (LR): how much the score changes the odds that the
     condition is present. An LR of 5 means the odds are 5 times higher than before the image was read. An LR of
     0.2 means they are 5 times lower.
   - The LR comes from a calibration fitted on NIH development images and frozen. Its 95% confidence interval comes
     from 1,000 bootstrap refits.

   | Evidence state | Rule |
   |---|---|
   | SUPPORTING | Even the low end of the LR's 95% CI is at least 5 |
   | REFUTING | Even the high end of the LR's 95% CI is at most 0.2, confirmed by the raw development counts |
   | UNCERTAIN | Neither rule is met |
   | INSUFFICIENT DATA | Too few development images near that score, or a condition outside the engine's scope |

   In terms of the CheXagent score, the frozen rule works out to these cut-offs (read from the engine at steps of
   0.0005):

   | Condition | SUPPORTING when the score is | REFUTING when the score is | INSUFFICIENT DATA above |
   |---|---|---|---|
   | Cardiomegaly | 0.801 or higher | 0.014 or lower | 0.991 |
   | Pleural effusion | 0.743 or higher | 0.0195 or lower | 0.991 |
   | Pneumothorax | 0.4285 or higher | 0.001 to 0.005 | 0.941 |
   | Consolidation | 0.8025 or higher | never (no confirmed low-score band) | 0.906 |
   | Pulmonary edema | 0.4905 or higher | 0.0005 or lower | 0.938 |
   | Atelectasis | 0.791 or higher | 0.001 to 0.0195 | 0.965 |

   Very high scores give INSUFFICIENT DATA because the development set had too few images that scored that high,
   so the LR is not trusted there. For the review flags and IXA screening, the code still treats a score above
   that range as support, and a score below the range as evidence against the finding.

   The other seven conditions use provisional cut-offs set the same way (5 / 0.2 rule, NIH development data). They
   are used only where they held up on NIH test images:

   | Condition | SUPPORTING when the score is | REFUTING used? |
   |---|---|---|
   | Emphysema | 0.784 or higher | No |
   | Nodule | 0.868 or higher | Yes, 0.060 or lower |
   | Mass | 0.871 or higher | No |
   | Fibrosis | 0.822 or higher | No |
   | Pleural thickening | 0.822 or higher | No |
   | Pneumonia | never (did not hold up on test images) | No |
   | Infiltration | never (did not hold up on test images) | No |

   **From evidence states to flags.**
   - **Agree (from 2a):** a finding the report states gets support (SUPPORTING, or a score above the development
     range). For the principal six, if the report gives a side, CheXagent's box must also be on that side. The
     provisional seven have no side check.
   - **Not agree (from 2a):** any other stated finding. That covers uncertain or refuting evidence, a score below
     the development range, a box on the other side, no box, and conditions with no cut-offs.
   - **Consider (from 2b):** IXA screening finds support for a condition the report does not state.

   The engine's cut-offs are frozen (checked by checksum) and are never refitted. Full specification:
   [`medrax/evidence/EVIDENCE_ENGINE_V1.md`](medrax/evidence/EVIDENCE_ENGINE_V1.md). Frozen parameters:
   [`medrax/evidence/evidence_engine_v1.0.json`](medrax/evidence/evidence_engine_v1.0.json). Provisional
   cut-offs: design in [`experiments/provisional_findings_design.md`](experiments/provisional_findings_design.md),
   code in [`experiments/provisional_findings.py`](experiments/provisional_findings.py). The exported values
   (`provisional_findings_v0.json`) are in the shared results folder.
   NIH is part of the engine's development data, so NIH results are not an external test of the engine.
4. **Radiologist evaluation.** Radiologists rated the generated findings, the review flags, the interval-change
   descriptions and the localization boxes in an exploratory, unblinded review.

A controlled experiment within Step 2 tests **claim-induced verification bias**: whether naming a side in a
localization prompt (for example, "left pleural effusion") changes where a model places its box.

## Models used

| Role | Model | Exact version | How it runs |
|---|---|---|---|
| Report generator (study results) | MedGemma 1.5 4B, fine-tuned by the team | [`vaniinfoorg/medgemma_trained`](https://huggingface.co/vaniinfoorg/medgemma_trained/tree/main), revision `e346cb15bd150731d92a91a8a73f7c8da24d350a` | Hugging Face transformers, bf16, greedy decoding, up to 512 new tokens |
| Report generator (latest) | MedGemma 1.5 4B, fine-tuned (supervised, then reinforcement learning with a RadGraph F1 reward; step 600 of 1,200) | Same repository, revision `c1639f97cb7a532968fdb37b12e17eff349a4cd7` | Same as above |
| Base comparator | Google MedGemma 1.5 4B | Ollama tag `medgemma1.5:4b` | Ollama, temperature 0, up to 450 tokens, its own prompt |
| Claim-blinded checker (EDV and IXA) | CheXagent-2-3b | `StanfordAIMI/CheXagent-2-3b`, snapshot `8f19b53a2eceda4c33b0acec6c81fbc293ad80d0` | Hugging Face transformers, bf16, greedy decoding |
| Localization comparator | MAIRA-2 | `microsoft/maira-2`, revision `795a2b1cd4a310624b4e3d14b5a23e41fd273deb` | Hugging Face transformers |
| Report reader | Qwen, local | Ollama `qwen4:latest` (56.4B parameters, Q4_K_M, digest `2590105c1e3f`) | Ollama, temperature 0, thinking off; set by `CXR_READER_MODEL` |
| Report reader (optional) | An OpenAI model | `CXR_READER_MODEL=openai:<model>` | OpenAI API; temperature 0 where the model allows it |

The Evidence Engine v1.0 is not a neural network. It is a fixed set of rules and calibration parameters,
checked by checksum (see step 3 above). MedGemma is the only model that sees the report-writing prompt. CheXagent
never sees the report. The reader sees only the report text, never the images.

The latest fine-tuned model's training details come from the team member who trained it. They are not yet
independently checked, and overlap between its training data and our MIMIC-CXR cases has not been ruled out.

## Repository layout

| Path | Contents |
|---|---|
| [`medrax/evidence/`](medrax/evidence/) | The frozen Evidence Engine v1.0: [`engine.py`](medrax/evidence/engine.py), the frozen parameter bundle [`evidence_engine_v1.0.json`](medrax/evidence/evidence_engine_v1.0.json) with its checksum, and [`EVIDENCE_ENGINE_V1.md`](medrax/evidence/EVIDENCE_ENGINE_V1.md) |
| [`medrax/tools/`](medrax/tools/) | Model wrappers inherited from MedRAX and extended here, including the CheXagent presence and localization tool ([`xray_vqa.py`](medrax/tools/xray_vqa.py)) |
| [`experiments/*_protocol.md`](experiments/), `*_design.md`, `vindr_amendment_*.md` | Written analysis protocols and dated amendments, committed before the outputs they analyze were generated or read |
| [`experiments/`](experiments/) `*.py` | Experiment, analysis, figure and manuscript-building scripts |
| [`docs/`](docs/) | The original MedRAX README and the commit-hash mapping note |
| `experiments/results/`, `logs/` | Generated outputs. Created locally when the scripts run; **not tracked in git** |

### Main components

| Step | Key files |
|---|---|
| Report generation | [`experiments/edv_trained.py`](experiments/edv_trained.py), [`experiments/edv_trained_protocol.md`](experiments/edv_trained_protocol.md) |
| Report reading (text to conditions) | [`experiments/reader_validation_protocol.md`](experiments/reader_validation_protocol.md) |
| Evidence Engine | [`experiments/build_evidence_engine_v1.py`](experiments/build_evidence_engine_v1.py), [`experiments/verify_evidence_engine_v1.py`](experiments/verify_evidence_engine_v1.py), [`experiments/evidence_engine_d1_d2.py`](experiments/evidence_engine_d1_d2.py), [`experiments/evidence_engine_d3.py`](experiments/evidence_engine_d3.py), [`experiments/evidence_engine_design.md`](experiments/evidence_engine_design.md) |
| Localization and laterality | [`experiments/condition_aware_grounding.py`](experiments/condition_aware_grounding.py), [`experiments/vindr_amendment_1_grounding.md`](experiments/vindr_amendment_1_grounding.md), [`experiments/vindr_external_validation_design.md`](experiments/vindr_external_validation_design.md) |
| Use with generated reports | [`experiments/edv_improvement.py`](experiments/edv_improvement.py), [`experiments/edv_longitudinal.py`](experiments/edv_longitudinal.py) |
| Radiologist evaluation | [`experiments/radiologist_evaluation_protocol.md`](experiments/radiologist_evaluation_protocol.md), [`experiments/doctor_scores_to_excel.py`](experiments/doctor_scores_to_excel.py), [`experiments/disorder_agreement_tab.py`](experiments/disorder_agreement_tab.py) |
| Audit and manuscript checks | [`experiments/evidence_engine_audit.py`](experiments/evidence_engine_audit.py), [`experiments/build_manuscript_journal_v3.py`](experiments/build_manuscript_journal_v3.py), [`experiments/manuscript_journal_traceability.py`](experiments/manuscript_journal_traceability.py), [`experiments/manuscript_journal_reference_check.py`](experiments/manuscript_journal_reference_check.py) |

## Data

No images, reports, labels or patient data are included in this repository. To rerun the experiments, obtain each
dataset from its provider under its own terms:

| Dataset | Access |
|---|---|
| NIH ChestX-ray14 | Public (NIH Clinical Center) |
| Indiana University chest X-ray collection (Open-i) | Public (National Library of Medicine) |
| VinDr-CXR | PhysioNet credentialed access; this study used the Kaggle VinBigData release of the training split |
| MIMIC-CXR | PhysioNet credentialed access and data use agreement |

MIMIC-CXR material, and the team's fine-tuned MedGemma model derived from it, are shared only with credentialed users
and are not distributed in this repository (the model is in a private Hugging Face repository; see below). Outputs
that could contain restricted material stay in the git-ignored `logs/` and `experiments/results/` folders.


## Full setup and reproducing the study

Step-by-step instructions for every stage of the study (environments, dataset layout, run order, GPU steps and
frozen files) are in [`docs/RUNNING.md`](docs/RUNNING.md).

The models (CheXagent-2-3b, MAIRA-2, MedGemma 1.5 4B) are downloaded from Hugging Face on first use and need a GPU.
The team's fine-tuned MedGemma is in
[vaniinfoorg/medgemma_trained](https://huggingface.co/vaniinfoorg/medgemma_trained/tree/main). The study's results
used revision `e346cb1`:

```bash
hf download vaniinfoorg/medgemma_trained --revision e346cb15bd150731d92a91a8a73f7c8da24d350a --local-dir <folder>
```

Exact model revisions, prompts and software versions are recorded in the protocol files and in the manuscript's
supplementary materials. The study ran on a single NVIDIA RTX 3090 (24 GB).


## Rerun the NIH analysis with the latest fine-tuned MedGemma

[`experiments/edv_latest.py`](experiments/edv_latest.py) repeats the study's 499-pair NIH analysis with the latest
fine-tuned MedGemma (revision `c1639f9`), using the study's own code unchanged. It answers three questions:

- How often does the model compare the current X-ray with the prior one?
- How well do its reports detect findings (mean AUC against the NIH labels)?
- How much does adding CheXagent's claim-blinded evidence help?

Outputs go to a new folder,
`experiments/results/edv_latest_c1639f9/`. The saved study results are never changed.

The CheXagent scores in this analysis come from IXA screening. For every pair, CheXagent is asked about all 13
conditions, using the prior and current images, whatever the report says. So "report + CheXagent" below means the
report combined with IXA. This analysis does not test EDV or the Agree / Not agree / Consider flags; the
radiologist review covers those.

**Prompts used.** All prompts live in the code:

| Model | What it is asked | Code |
|---|---|---|
| Fine-tuned MedGemma (old `e346cb1` and latest `c1639f9`, same prompt) | Prior image, prior report ("Not available."), current image, indication ("Not provided."), then "Compare the current chest X-ray to the prior chest X-ray. Describe any interval change in findings and provide an impression." | [`experiments/edv_trained.py`, lines 49-57](experiments/edv_trained.py#L49-L57) |
| Base Google MedGemma 1.5 4B | Both images, a line saying which is prior and which is current, then the general report prompt | [`experiments/edv_longitudinal.py`, lines 45-46 and 131](experiments/edv_longitudinal.py#L45-L46), with [`medrax/docs/medgemma_report_prompt.txt`](medrax/docs/medgemma_report_prompt.txt) |
| CheXagent (claim-blinded, does not see the report) | Both images, then "Is there {condition} in the current chest X-ray?" once per condition; the score is the probability it answers "yes" | [`experiments/edv_longitudinal.py`, lines 43-44 and 86-87](experiments/edv_longitudinal.py#L43-L44), calling [`medrax/tools/xray_vqa.py`](medrax/tools/xray_vqa.py#L130) |
| Report reader (turns each report into scores) | The report plus the 13 conditions; for each, present or not, with an exact quote | [`experiments/comparison_edv_pdf.py`, `GT_PROMPT`](experiments/comparison_edv_pdf.py#L324) |

<details>
<summary><b>One real example: NIH pair 00000116_013 (current) and 00000116_012 (prior)</b></summary>

NIH ground-truth labels for the current image: cardiomegaly and consolidation.

**Fine-tuned MedGemma** (old and latest get the same prompt). One message, exactly as sent:

```
Prior chest X-ray:
<prior image>
Prior report:
Not available.
Current chest X-ray:
<current image>
Clinical indication for current study: Not provided.

Compare the current chest X-ray to the prior chest X-ray. Describe any interval change in findings and provide an impression.
```

NIH has no reports or clinical notes, so "Not available." and "Not provided." are fixed placeholders. The latest
model answered (shortened): "FINDINGS: Comparison is made with prior study. There is no interval change in the
left-sided pacemaker… There is a left-sided chest tube with the tip at the apex. There is a right-sided pigtail
catheter. There is a moderate right pleural effusion. There is a small left pleural effusion. There is pulmonary
edema. There is cardiomegaly. There are no pneumothoraces."

**Base Google MedGemma.** Both images (prior first), then:

```
The first image is the PRIOR study and the second is the CURRENT study; report on the CURRENT study and note change from the prior.
You are a radiology assistant generating a short, concise draft chest X-ray report. Use exactly these sections:
FINDINGS:
Brief prose covering lungs, pleura, cardiomediastinal silhouette, support devices, and bones.
...
```

(The full text is in [`medrax/docs/medgemma_report_prompt.txt`](medrax/docs/medgemma_report_prompt.txt).) It
answered "FINDINGS: Bilateral pulmonary edema. Right pleural effusion. Left pleural effusion. Cardiomegaly. Median
sternotomy wires are intact. Right-sided pigtail catheter…" and then repeated the list of devices over and over. It
never mentioned the prior study.

**CheXagent** never sees a report. It gets both images and one question per condition, for example: "The first
image is the prior chest X-ray and the second is the current chest X-ray. Is there cardiomegaly in the current
chest X-ray?" The study uses its probability of answering "yes," not the Yes/No word:

| Condition | CheXagent's answer | Probability of "yes" | NIH label |
|---|---|---|---|
| cardiomegaly | Yes | 0.885 | present |
| pleural effusion | Yes | 0.782 | absent |
| pneumothorax | Yes | 0.787 | absent |
| consolidation | Yes | 0.592 | present |
| emphysema | No | 0.034 | absent |
| fibrosis | No | 0.027 | absent |

**Report reader.** A second language model (not MedGemma) reads the latest model's report and answers, for each
condition, whether the report states it:

| Condition | Reader's answer | Quote it found | Score |
|---|---|---|---|
| cardiomegaly | Present, location not stated | "There is cardiomegaly." | 1 |
| pleural effusion | Moderate right, small left | "There is a moderate right pleural effusion. There is a small left pleural effusion." | 1 |
| pulmonary edema | Present, location not stated | "There is pulmonary edema." | 1 |
| consolidation and the other 9 | Not stated | (none) | 0 |

Against the NIH ground truth, cardiomegaly is a hit and consolidation is a miss. Pleural effusion and pulmonary
edema count as false positives, even though a radiologist might agree with the report in a patient with a chest tube,
a pigtail catheter and pacemaker leads. This is one reason a missing NIH label is not proof that a finding is absent.

</details>

**How the AUC is worked out.** The ground truth is the NIH ChestX-ray14 label for each current image. For each of
the 13 conditions, that label says whether the condition is present or absent. The reader model turns each
MedGemma report into a score for each condition (1 = stated, 0.5 = possible, 0 = not stated). Each score is then
compared with the ground-truth label for the same image. The AUC is the share of pairings of a ground-truth-positive
image and a ground-truth-negative image in which the positive image scored higher (ties count as half). 1.0 is
perfect and 0.5 is a coin flip.

How a report sentence becomes a score, using pleural effusion as the example:

| Report says | Reader's answer | Score |
|---|---|---|
| "There is a small right pleural effusion." | `Right base` | 1 |
| "Possible small right pleural effusion." | `Right base (possible)` | 0.5 |
| "No pleural effusion." | Not stated | 0 |

The "Reader's answer" column is the reader's output, not MedGemma's; MedGemma only writes the report. In the
output files, "not stated" is stored as the code `NOT IN GROUND TRUTH`, a name left over from when the same
reader prompt was used to read reference reports. The reader is told to add "(possible)" when the wording is hedged (may, possible, could, suggest). It must also
quote the report's exact words for every finding it marks as present. If the quote is not in the report, the
answer is dropped and the score is 0, so the reader cannot invent findings. The 0.5 is a fixed rule from the study
protocol, not a number fitted to the data. For the report-alone AUC, only the order of the scores matters
(0 < 0.5 < 1), so any value between 0 and 1 would give the same result.

This ground truth has limits. NIH made the labels by running a computer program over the original radiology
reports; no radiologist assigned them by looking at the images. Some labels are wrong, and a missing label does not
prove a finding is absent. The labels also describe only the current image, so they cannot check change statements
such as "stable" or "worse." A higher AUC means closer agreement with these labels, not proof of clinical accuracy.

**Commands**

```bash
.venv-medgemma/Scripts/python experiments/edv_latest.py generate    # GPU: write the 499 reports
.venv/Scripts/python experiments/edv_latest.py read                 # reader (Ollama): score the new reports
.venv/Scripts/python experiments/edv_latest.py read_base            # reader (Ollama): score the base model's reports
.venv/Scripts/python experiments/edv_latest.py analyze              # AUC tables, no GPU needed
.venv/Scripts/python experiments/edv_latest.py read_old             # optional, reader (Ollama): old model's reports
.venv/Scripts/python experiments/edv_latest.py compare              # optional: base vs old vs latest, no GPU needed
```

Only the `generate` step runs MedGemma. The `read` steps need Ollama, which runs the reader model
(`CXR_READER_MODEL`, default `qwen4:latest`). If you have our saved reports and reader outputs, `analyze` and
`compare` run with no GPU and no Ollama.

**Our results** (2026-12-21, RTX 3090, reader `qwen4:latest`)

| Measure | Latest fine-tuned MedGemma | Base MedGemma |
|---|---|---|
| Reports that compare with the prior | 366 of 499 (73.3%) | 3 of 499 (0.6%) |
| Mean AUC, report alone | 0.568 [0.549-0.588] | 0.551 [0.534-0.567] |
| Mean AUC, report + CheXagent | 0.831 [0.804-0.856] | 0.835 [0.808-0.859] |

Adding CheXagent raised the latest model's mean AUC by 0.263 [0.236 to 0.289]. Setup, downloads, run
times and what each output file holds are in [`docs/RUNNING.md`](docs/RUNNING.md), Stage 8.


## Reproducibility and provenance

- **Protocols before results.** Each main analysis has a written protocol committed before its outputs were
  generated or read; later changes are dated amendments. The protocols were not publicly registered.
- **Frozen engine.** Evidence Engine v1.0 is fixed at the git tag `evidence-engine-v1.0`. Its parameters are checked
  against [`evidence_engine_v1.0.sha256`](medrax/evidence/evidence_engine_v1.0.sha256).
- **Disclosed departures.** The manuscript reports where analyses were informed by earlier results, including a
  test-informed amendment to the refuting rule and a post hoc change to the confidence-interval method.
- **Commit hashes.** On 2026-12-20, the author and committer names on the project's commits were normalized. Dates,
  messages and file contents did not change, but commit hashes did. Hashes cited in earlier drafts can be translated
  with [`docs/commit_hash_mapping_2026-12-20.md`](docs/commit_hash_mapping_2026-12-20.md).

## Built on MedRAX

This project started as a fork of [MedRAX](https://github.com/bowang-lab/MedRAX) (Fallahpour et al., *MedRAX: Medical
Reasoning Agent for Chest X-ray*, ICML 2025), which is licensed under the Apache License 2.0. It reuses and modifies
MedRAX's model tools and code structure. The MedRAX agent and Gradio interface (`main.py`, `interface.py`,
`medrax/agent/`) remain in the repository but are not used for this study's results. The original MedRAX README is
kept at [`docs/MedRAX_README.md`](docs/MedRAX_README.md). See [`NOTICE`](NOTICE) for attribution.

If you use the MedRAX components, please cite:

```bibtex
@inproceedings{fallahpour2025medrax,
  title     = {MedRAX: Medical Reasoning Agent for Chest X-ray},
  author    = {Fallahpour, Adibvafa and Ma, Jun and Munim, Alif and Lyu, Hongwei and Wang, Bo},
  booktitle = {Proceedings of the 42nd International Conference on Machine Learning},
  series    = {Proceedings of Machine Learning Research},
  volume    = {267},
  pages     = {15661--15676},
  year      = {2025}
}
```

## Citation

A citation for this study will be added when the manuscript is published. [TODO: author list and citation]

## License

Apache License 2.0. See [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE).
