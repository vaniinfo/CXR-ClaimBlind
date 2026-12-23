# Running the CXR-ClaimBlind pipeline

This guide explains how to set up a computer and run each stage of the study. Each stage reads the outputs of the
stages before it, so run them in order. Every script also lists its own commands in its docstring at the top of the
file.

Two warnings before you start:

- **Several stages need a GPU and take hours.** The study ran on one NVIDIA RTX 3090 (24 GB). Most model stages are
  *resumable*: if a run stops, starting it again continues where it left off.
- **Some stages produce frozen files.** Protocol, threshold and parameter files (for example
  `frozen_dev_params.json` and the Evidence Engine bundle) were fixed before later data were read. Do not regenerate or
  edit them when the goal is to reproduce the published analysis; ask for the original copies instead (see
  "Results from the original run" below).

## 1. Environments

| Environment | Python | Key packages | Used for |
|---|---|---|---|
| `.venv` | 3.11 | transformers 4.46.0.dev0, torch 2.6.0 (CUDA 12.4) | CheXagent, MAIRA-2, base MedGemma helpers, all analysis and manuscript scripts |
| `.venv-medgemma` | 3.11 | transformers 4.57.3, torch 2.6.0 (CUDA 12.4) | Report generation with the team's fine-tuned MedGemma only (`edv_trained.py generate`) |
| Ollama | — | `medgemma1.5:4b` (Q4_K_M) and the latest Qwen (`qwen4:latest`, set by `CXR_READER_MODEL` in `.env`) | Base MedGemma reports and the report reader |

```bash
python -m venv .venv
.venv/Scripts/pip install -e .            # Linux/macOS: .venv/bin/pip
python -m venv .venv-medgemma
.venv-medgemma/Scripts/pip install "transformers==4.57.3" "accelerate==1.15.0" pillow safetensors
.venv-medgemma/Scripts/pip install "torch==2.6.0" --index-url https://download.pytorch.org/whl/cu124
```

Exact package versions used in the study are listed in the manuscript's Appendix S2. Model revisions are pinned in
the protocols (CheXagent-2-3b snapshot `8f19b53a`, MAIRA-2 revision `795a2b1c`, fine-tuned MedGemma revision
`e346cb1`).

## 2. Locations: the `.env` file

No script contains a path to a particular computer. All locations come from `medrax/paths.py`, which reads
environment variables or a `.env` file at the repository root:

```bash
cp .env.example .env      # then edit the paths
```

| Variable | Expected contents |
|---|---|
| `CXR_DATA_ROOT` | `chestxray14/` (NIH images, `Data_Entry_2017_v2020.csv`, `BBox_List_2017.csv`); `vindr-cxr-kaggle-derived/`; `doctor_response/` (radiologist forms and workbook); `held_out_eval_images/` (MIMIC-CXR review pairs); `chexpert_plus/` (optional) |
| `CXR_MODEL_ROOT` | Hugging Face cache for CheXagent-2-3b, MAIRA-2 and other downloaded models |
| `CXR_MEDGEMMA_TRAINED` | The fine-tuned MedGemma weights (credentialed users only) |
| `CXR_INDIANA_ROOT` | `indiana_eval/` (544 Open-i images and `GROUND_TRUTH.csv`) and `indiana_kaggle/indiana_reports.csv` |
| `CXR_EDV_REPO` | A checkout of the cxr-edv repository at commit `cdb3a773` (Indiana ground-truth helpers) |
| `POPPLER_BIN` | Folder with poppler's `pdfimages` (only if it is not on PATH; used for reading returned PDF forms) |
| `CXR_FONT_DIR` | Folder with `arial.ttf`, `arialbd.ttf`, `ariali.ttf` (PDF forms) |

Check that the data match the study's copies with the SHA-256 hashes in
[`REPRODUCE_ppresent_validation.md`](REPRODUCE_ppresent_validation.md).

## 3. Data you need

See the README's "Data" section for access rules. Restricted inputs are shared only with authorized team members:
MIMIC-CXR review pairs (PhysioNet credentialed users), the fine-tuned MedGemma, and the radiologist workbook
(`doctor_response/doctor_responses.xlsx`). Never commit them; `logs/` and `experiments/results/` are git-ignored for
this reason.

## 4. Stages, in order

Run commands from the repository root. "GPU" marks stages that load a model.

### Stage 1. CheXagent presence scores and calibration (p_present validation; tag `ppresent-validation-v1`)

| Step | Command | GPU | Main output (in `experiments/results/`) |
|---|---|---|---|
| Indiana readings and analysis | `python experiments/ppresent_indiana.py run`, then `analyze` | yes / no | `ppresent_indiana.jsonl`, `.md` |
| Indiana 70/30 split and frozen parameters | `python experiments/ppresent_split.py` | no | `frozen_dev_params.json` (+ `.sha256`) |
| NIH sample, supplement, readings, analysis | `python experiments/ppresent_nih.py sample`, `supplement`, `run`, `analyze` | `run` only | `nih_sample_5000.json`, `ppresent_nih.jsonl`, `nih_frozen_dev_params.json`, `ppresent_nih.md` |

Full detail: [`REPRODUCE_ppresent_validation.md`](REPRODUCE_ppresent_validation.md).

### Stage 2. Evidence Engine (RQ3)

| Step | Command | GPU |
|---|---|---|
| Prevalence shift and original rules (D1/D2) | `python experiments/evidence_engine_d1_d2.py` | no |
| Refuting amendment (D3) | `python experiments/evidence_engine_d3.py` | no |
| Verify the frozen bundle | `python experiments/verify_evidence_engine_v1.py` | no |
| Provisional cut-offs, seven further conditions | `python experiments/provisional_findings.py score`, then `analyze` | `score` only |

The published engine is the committed `medrax/evidence/evidence_engine_v1.0.json` (tag `evidence-engine-v1.0`).
`build_evidence_engine_v1.py` is the script that created it; it refuses to run while the frozen bundle exists, so
the bundle cannot be overwritten by accident. `verify_evidence_engine_v1.py` checks the bundle against the recorded
results.

### Stage 3. External data: VinDr-CXR (RQ2b, RQ3)

| Step | Command | GPU |
|---|---|---|
| Sample, download, derive labels | `python experiments/vindr_kaggle_derive.py sample`, `download`, `derive` | no |
| Engine external evaluation | `python experiments/vindr_external_validation.py prepare`, `run`, `analyze` | `run` only |
| Laterality experiment | `python experiments/vindr_grounding_amendment.py prepare`, `run chexagent`, `run maira`, `analyze` | `run` only |

### Stage 4. Presence and grounding comparisons (RQ2a, RQ2b)

| Step | Command | GPU |
|---|---|---|
| MAIRA-2 presence scores, NIH | `python experiments/maira_score_nih.py score`, then `analyze` | `score` only |
| CheXagent vs MAIRA-2, all datasets | `python experiments/maira_score_all_conditions.py score`, then `analyze` | `score` only |
| Grounding against NIH boxes | `python experiments/grounding_recall.py chexagent`, `maira`, `analyze` | first two |

### Stage 5. Use with generated reports (RQ1, RQ2a, RQ4)

| Step | Command | GPU |
|---|---|---|
| Base MedGemma, single image (setting a) | `python experiments/edv_improvement.py maira_dev`, `generate`, `read`, then the analysis steps in its docstring | yes |
| Base MedGemma, prior + current (setting b) | `python experiments/edv_longitudinal.py pairs`, `chexagent`, `maira`, `generate`, then read and analyze | yes |
| Fine-tuned MedGemma (setting c) | `.venv-medgemma/Scripts/python experiments/edv_trained.py generate`, then `.venv/Scripts/python experiments/edv_trained.py read` and `analyze` | `generate` |
| Review analyses (checker-only baselines, multiplicity) | `python experiments/review_analyses.py` | no |

`read` steps call the report reader through Ollama, so Ollama must be running with the reader model set by
`CXR_READER_MODEL` in `.env` (default `qwen4:latest`).

### Stage 6. Radiologist evaluation (RQ4, exploratory)

| Step | Command |
|---|---|
| Collect returned forms into the workbook | `python experiments/doctor_scores_to_excel.py` |
| Agreement tables | `python experiments/disorder_agreement_tab.py` |
| Recalculated agreement used in the manuscript | `python -I experiments/radiologist_agreement_recalc.py` |

Ratings of 3 to 5 count as correct and 1 to 2 as incorrect (see the manuscript's Appendix S11).

### Stage 7. Audit, manuscript and checks

| Step | Command |
|---|---|
| Likelihood-ratio score intervals | `python -I experiments/engine_lr_intervals.py` |
| NIH official split check | `python -I experiments/nih_official_split_check.py <folder with the two NIH lists>` |
| Methodological audit | `python -I experiments/evidence_engine_audit.py` |
| Build the manuscript | `python experiments/build_manuscript_journal_v3.py` (writes `logs/manuscript_journal_ryai_v3_<time>.docx`) |
| Numerical traceability | `python -I experiments/manuscript_journal_traceability.py logs/<manuscript>.docx build_manuscript_journal_v3.py` |
| Reference check | `python -I experiments/manuscript_journal_reference_check.py logs/<manuscript>.docx` |

The traceability check should report 172 of 172 entries passing.

### Stage 8. Rerun the NIH analysis with the latest fine-tuned MedGemma

This repeats the study's 499-pair NIH analysis (Stage 5, `edv_trained.py`) with the latest fine-tuned MedGemma, using
the study's own code unchanged. It answers: how often does the model use comparison language, how well do its
reports detect findings (mean AUC), and how much does adding CheXagent's claim-blinded evidence help? Outputs go to a
new folder; the saved study results are never changed.

**How the AUC is worked out, in simple terms.**

1. The reader model reads each MedGemma report and notes, for each of 13 conditions (effusion, nodule and so on),
   whether the report says it is there. Each answer becomes a score: 1 = stated, 0.5 = stated as "possible",
   0 = not stated.
2. Each NIH image has a label for each condition (present or absent). These labels serve as the answer key.
3. For one condition, take every possible pairing of an image that has the condition with an image that does not.
   Count how often the image with the condition got the higher score. A tie counts as half. That share is the AUC.
   1.0 means the report always ranks sick images above healthy ones. 0.5 means it does no better than a coin flip.
4. The mean AUC is the average over the 9 conditions with at least 10 images that have them. The other 4 have too
   few cases to give a stable number.
5. For "report + CheXagent," each image's score is half the report score plus half of CheXagent's score. CheXagent's
   score is first turned into a rank from 0 to 1, so that the two scores are on the same scale. Then the same AUC
   is worked out.
6. The range in brackets is a 95% confidence interval. We draw the 499 pairs at random, with repeats allowed,
   2,000 times and work out the AUC each time. The bracket holds the middle 95% of those values. To compare two
   models, both are scored on the same random draws.

Keep in mind the limits of this ground truth. NIH made the labels by running a computer program over the original
radiology reports; no radiologist assigned them by looking at the images. Some labels are wrong, and a missing
label does not prove a finding is absent. The labels also describe only the current image, so they cannot check
statements like "stable" or "worse." A higher AUC means closer agreement with these labels. It does not mean the
reports are clinically accurate.

**Quick path: no GPU and no Ollama.** If you only want the results tables, you do not need a GPU, Ollama or the
model weights. Ask the project lead for `edv_latest_outputs_<date>.zip`, which holds our saved reports and reader
outputs for all three MedGemma versions. Unzip it into `experiments/results/edv_latest_c1639f9/`, unzip the inputs zip
(item 4 below) into `experiments/results/`, set up the main environment (`.venv`, Section 1), and run:

```bash
.venv/Scripts/python experiments/edv_latest.py analyze              # latest vs base MedGemma
.venv/Scripts/python experiments/edv_latest.py compare              # base vs old fine-tuned vs latest fine-tuned
```

These two steps only read saved files. Your numbers should match ours exactly. The full path below is needed only to
regenerate the reports or to check the reading step.

**What you need for the full path**

1. Both environments (Section 1), a CUDA GPU with about 10 GB free, and Ollama running with the reader model
   (`CXR_READER_MODEL`, default `qwen4:latest`).
2. NIH ChestX-ray14 images in `<CXR_DATA_ROOT>/chestxray14/images` (the 499 pairs use about 1,000 of them).
3. The latest fine-tuned MedGemma (private Hugging Face repository; ask for access):

   ```bash
   hf auth login
   hf download vaniinfoorg/medgemma_trained --revision c1639f97cb7a532968fdb37b12e17eff349a4cd7 --local-dir <folder> \
     --include "model-0000*-of-00002.safetensors" "model.safetensors.index.json" "config.json" \
       "generation_config.json" "preprocessor_config.json" "processor_config.json" "chat_template.jinja" \
       "tokenizer.json" "tokenizer.model" "tokenizer_config.json" "special_tokens_map.json" "added_tokens.json"
   ```

   This downloads only the 13 files of the merged model (about 8.6 GB). The repository also holds training leftovers
   (an adapter, optimizer state, a zip) that are not needed; keep them out of the folder, because an
   `adapter_config.json` there could make the loader treat the folder as an adapter. Then set
   `CXR_MEDGEMMA_LATEST=<folder>` in `.env`.
4. The saved study inputs (15 files, about 3 MB, all derived from the public NIH data): ask the project lead for
   `edv_latest_inputs_<date>_v2.zip` and unzip it into `experiments/results/`. `MANIFEST_sha256.txt` inside lists a
   checksum for each file. The files are: the 499 pairs, the base model's reports, the old fine-tuned model's reports
   (`edv_trained_reports.jsonl`, October model e346cb1), CheXagent and MAIRA-2 scores, the NIH labels and the
   development/test split.

**Run** (each step can be stopped and restarted; it skips pairs already done)

```bash
.venv-medgemma/Scripts/python experiments/edv_latest.py generate    # ~30 min GPU: 499 reports
.venv/Scripts/python experiments/edv_latest.py read                 # ~55 min: read the new reports (Ollama)
.venv/Scripts/python experiments/edv_latest.py read_base            # ~55 min: read the base model's reports, same reader
.venv/Scripts/python experiments/edv_latest.py analyze              # a few minutes: AUCs with 2,000 bootstrap samples
```

**Optional: compare all three MedGemma versions.** These two steps put the base Google MedGemma, the old fine-tuned
model and the latest fine-tuned model side by side on the same 499 pairs. All three sets of reports are read by the
same reader, so differences come from the reports and not from the reader. They need the `generate`, `read` and
`read_base` steps above first. The old model's reports come from the inputs zip; it is not rerun.

```bash
.venv/Scripts/python experiments/edv_latest.py read_old             # ~55 min: read the old fine-tuned reports (Ollama)
.venv/Scripts/python experiments/edv_latest.py compare              # a few minutes: three-way table
```

On Linux or macOS use `.venv-medgemma/bin/python` and `.venv/bin/python`.

**Output** in `experiments/results/edv_latest_c1639f9/`: `reports.jsonl`, `labels.jsonl`,
`base_labels_<reader>.jsonl`, `run_info.json` (model folder, revision, reader) and a time-stamped
`edv_latest_<time>.md` with all results. The optional steps add `old_finetuned_labels_<reader>.jsonl` and a
time-stamped `compare_base_old_new_<time>.md`. It covers report style (comparison language, explicit change words,
repeated identical reports, length), mean AUC with and without CheXagent, paired differences with 95% confidence
intervals, and AUC for each condition.

**Check your run.** Report generation uses greedy decoding, so the 499 reports should match ours word for word on
the same GPU type (small differences are possible on other hardware). Our run (2026-12-21, RTX 3090, reader
`qwen4:latest`) gave:

| Measure | Latest MedGemma | Base MedGemma |
|---|---|---|
| Reports with comparison language | 366 of 499 (73.3%) | 3 of 499 (0.6%) |
| Mean AUC, report alone | 0.568 | 0.551 |
| Mean AUC, report + CheXagent (A) | 0.831 | 0.835 |
| Identical "no acute disease" report | 102 of 499 | |

If you use a different reader model, the AUCs can differ slightly; the reader is recorded in `run_info.json`.

## 5. Results from the original run

Regenerating everything takes many GPU hours, and frozen files must not be re-fitted. To check or extend the analysis,
ask the project lead for a copy of the original `experiments/results/` folder and place it in your checkout. It is
shared privately because some outputs derive from MIMIC-CXR. With that folder in place, the analysis, audit and
manuscript steps (Stages 6 and 7) run without a GPU.
