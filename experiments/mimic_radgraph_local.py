"""Base vs latest fine-tuned MedGemma on the 60 held-out MIMIC-CXR pairs we have images for, scored the way Jay
scored his test set (RadGraph F1 against the radiologist's report for the current study).

Question: does the fine-tuned model's advantage on MIMIC depend on seeing the real prior report?
- Condition A: real prior report and clinical indication from held_out_val_set (subset.csv).
- Condition B: "Not available." / "Not provided." placeholders, as in the NIH rerun.
Both models get the identical prompt and decoding of edv_trained.generate (bf16, greedy, 512 new tokens); only the
weights and the two text fields change.

This is a setup check, not a powered test: 60 pairs / 47 patients cannot resolve a 0.013 F1 difference.
Stopping rule: if base under A is far from Jay's 0.222, match his setup before comparing models.

MIMIC-CXR text and images: PhysioNet DUA. All outputs go to logs/mimic_radgraph_local/ (git-ignored).

    .venv-medgemma/Scripts/python.exe experiments/mimic_radgraph_local.py generate base A   (base|new x A|B)
    .venv-radgraph/Scripts/python.exe experiments/mimic_radgraph_local.py score
"""

import sys as _sys, pathlib as _pathlib  # noqa: E401
_root = str(_pathlib.Path(__file__).resolve().parents[1])  # repository root, for medrax.paths
_root in _sys.path or _sys.path.append(_root)
from medrax import paths as cxr_paths  # noqa: E402  machine-specific locations (see .env.example)
import csv
import json
import os
import re
import time
from pathlib import Path

BASE_DIR = Path(cxr_paths.DATA + "/held_out_eval_images")
CSV = BASE_DIR / "subset.csv"  # the 60 pairs Jay sent; images/images/row_NNNN = 0-based data row NNNN
IMAGES = BASE_DIR / "images" / "images"
OUT = Path(__file__).resolve().parents[1] / "logs" / "mimic_radgraph_local"
MODELS = {
    "base": os.environ.get("CXR_MEDGEMMA_BASE", f"{cxr_paths.MODELS}/medgemma_1.5_4b_it_9185054"),  # google 91850547
    "new": f"{cxr_paths.MODELS}/medgemma_trained_c1639f9",  # c1639f97, SFT + GRPO
}
SEED, N_BOOT = 20261025, 2000
CHANGE = re.compile(r"compar|interval|prior|previous|unchanged|stable|\bnew\b|improv|worsen|increas|decreas|resolv", re.I)


def pairs():
    rows = list(csv.DictReader(CSV.open(encoding="utf-8")))
    return [{"row": k, "patient": r["subject_id"], "current": r["dicom_id_after"],
             "prior_img": IMAGES / f"row_{k:04d}" / "before.jpg", "current_img": IMAGES / f"row_{k:04d}" / "after.jpg",
             "prior_report": r["report_before"].strip() or "Not available.",
             "indication": r["context_indication"].strip() or "Not provided.", "reference": r["report_after"].strip()}
            for k, r in enumerate(rows)]


def reports_path(model, cond):
    return OUT / f"{model}_{cond}_reports.jsonl"


def generate(model, cond):
    import torch
    from PIL import Image
    from transformers import AutoProcessor, Gemma3ForConditionalGeneration
    OUT.mkdir(parents=True, exist_ok=True)
    path = reports_path(model, cond)
    done = {json.loads(x)["row"] for x in path.read_text(encoding="utf-8").splitlines()} if path.exists() else set()
    todo = [p for p in pairs() if p["row"] not in done]
    print(f"{model} {cond}: {len(todo)} to go", flush=True)
    if not todo:
        return
    info = OUT / f"{model}_{cond}_run_info.json"
    if not info.exists():
        info.write_text(json.dumps({"model_folder": MODELS[model], "condition": cond, "csv": str(CSV),
                                    "decoding": "bf16, greedy, max_new_tokens=512",
                                    "started": time.strftime("%Y-%m-%d %H:%M:%S")}, indent=1), encoding="utf-8")
    proc = AutoProcessor.from_pretrained(MODELS[model])
    net = Gemma3ForConditionalGeneration.from_pretrained(MODELS[model], dtype=torch.bfloat16, device_map="cuda").eval()
    start = time.time()
    with path.open("a", encoding="utf-8") as out:
        for n, p in enumerate(todo, 1):
            prior_report = p["prior_report"] if cond == "A" else "Not available."
            indication = p["indication"] if cond == "A" else "Not provided."
            msgs = [{"role": "user", "content": [  # identical structure and wording to edv_trained.generate
                {"type": "text", "text": "Prior chest X-ray:"},
                {"type": "image", "image": Image.open(p["prior_img"]).convert("RGB")},
                {"type": "text", "text": f"Prior report:\n{prior_report}"},
                {"type": "text", "text": "Current chest X-ray:"},
                {"type": "image", "image": Image.open(p["current_img"]).convert("RGB")},
                {"type": "text", "text": f"Clinical indication for current study: {indication}\n\n"
                                         "Compare the current chest X-ray to the prior chest X-ray. "
                                         "Describe any interval change in findings and provide an impression."}]}]
            inp = proc.apply_chat_template(msgs, add_generation_prompt=True, tokenize=True, return_dict=True,
                                           return_tensors="pt").to("cuda", dtype=torch.bfloat16)
            with torch.no_grad():
                ids = net.generate(**inp, max_new_tokens=512, do_sample=False)
            text = proc.decode(ids[0][inp["input_ids"].shape[-1]:], skip_special_tokens=True).strip()
            out.write(json.dumps({"row": p["row"], "current": p["current"], "report": text}) + "\n")
            out.flush()
            if n % 10 == 0 or n == len(todo):
                print(f"{model} {cond} {n}/{len(todo)}  {(time.time() - start) / n:.1f} s/pair", flush=True)


def score():
    import numpy as np
    from radgraph import F1RadGraph
    P = pairs()
    ref = [p["reference"] for p in P]
    runs = {(m, c): {json.loads(x)["row"]: json.loads(x)["report"]
                     for x in reports_path(m, c).read_text(encoding="utf-8").splitlines()}
            for m in MODELS for c in "AB" if reports_path(m, c).exists()}
    runs = {k: v for k, v in runs.items() if len(v) == len(P)}
    levels = ("simple", "partial", "complete")
    f1 = {}
    for lvl in levels:
        scorer = F1RadGraph(reward_level=lvl, model_type="radgraph-xl")
        for k, rep in runs.items():
            hyp = [rep[p["row"]] for p in P]
            _, per_case, _, _ = scorer(hyps=hyp, refs=ref)
            f1[(lvl,) + k] = np.array(per_case, float)
    patients = sorted({p["patient"] for p in P})
    idx_of = {q: [i for i, p in enumerate(P) if p["patient"] == q] for q in patients}
    rng = np.random.default_rng(SEED)
    boots = [np.concatenate([idx_of[patients[j]] for j in rng.integers(0, len(patients), len(patients))])
             for _ in range(N_BOOT)]

    def est(fn):
        vals = [fn(b) for b in boots]
        lo, hi = np.percentile(vals, [2.5, 97.5])
        return f"{fn(np.arange(len(P))):+.3f} [{lo:+.3f} to {hi:+.3f}]"

    def mean_ci(v):
        lo, hi = np.percentile([v[b].mean() for b in boots], [2.5, 97.5])
        return f"{v.mean():.3f} [{lo:.3f}-{hi:.3f}]"
    name = {("base", "A"): "Base, real prior report", ("new", "A"): "Fine-tuned c1639f9, real prior report",
            ("base", "B"): "Base, no prior report", ("new", "B"): "Fine-tuned c1639f9, no prior report"}
    L = [f"# Base vs fine-tuned MedGemma on {len(P)} held-out MIMIC-CXR pairs ({len(patients)} patients): RadGraph F1",
         "", f"Generated {time.strftime('%Y-%m-%d %H:%M:%S')} by experiments/mimic_radgraph_local.py score. "
         f"Reference = radiologist report for the current study (report_after). RadGraph-XL; per-case F1 averaged; "
         f"95% CIs from {N_BOOT} patient-level bootstrap resamples (seed {SEED}). Setup check only: too few pairs to "
         "resolve differences near 0.01. MIMIC-CXR: PhysioNet DUA; do not share.", "",
         "## Mean RadGraph F1", "", "| run | " + " | ".join(levels) + " | median words | change language |",
         "|---|" + "---|" * (len(levels) + 2)]
    for k in runs:
        words = int(np.median([len(runs[k][p["row"]].split()) for p in P]))
        chg = sum(bool(CHANGE.search(runs[k][p["row"]])) for p in P)
        L.append(f"| {name[k]} | " + " | ".join(mean_ci(f1[(lvl,) + k]) for lvl in levels)
                 + f" | {words} | {chg} of {len(P)} |")
    L.append(f"| Reference (radiologist) | | | | {int(np.median([len(r.split()) for r in ref]))} | "
             f"{sum(bool(CHANGE.search(r)) for r in ref)} of {len(P)} |")
    L += ["", "## Paired differences (mean F1)", "", "| comparison | " + " | ".join(levels) + " |",
          "|---|" + "---|" * len(levels)]
    comps = [("Fine-tuned minus base, real prior report", ("new", "A"), ("base", "A")),
             ("Fine-tuned minus base, no prior report", ("new", "B"), ("base", "B")),
             ("Real minus no prior report, base", ("base", "A"), ("base", "B")),
             ("Real minus no prior report, fine-tuned", ("new", "A"), ("new", "B"))]
    for title, a, b in comps:
        if a in runs and b in runs:
            L.append(f"| {title} | " + " | ".join(
                est(lambda i, lvl=lvl: f1[(lvl,) + a][i].mean() - f1[(lvl,) + b][i].mean()) for lvl in levels) + " |")
    if ("new", "A") in runs and ("new", "B") in runs and ("base", "A") in runs and ("base", "B") in runs:
        L.append("| Does the fine-tuned gain depend on the prior report? (A gap minus B gap) | " + " | ".join(
            est(lambda i, lvl=lvl: (f1[(lvl, "new", "A")][i].mean() - f1[(lvl, "base", "A")][i].mean())
                - (f1[(lvl, "new", "B")][i].mean() - f1[(lvl, "base", "B")][i].mean())) for lvl in levels) + " |")
    L += ["", "Notes: a CI that includes 0 is not enough evidence of a difference; it does not show equality. "
          "RadGraph F1 measures overlap of clinical entities and relations with one radiologist's wording; it is "
          "not a measure of diagnostic accuracy. Jay's test (1,730 cases, 199 patients) may use a different RadGraph "
          "version, reward level, report section or prompt."]
    md = OUT / f"radgraph_compare_{time.strftime('%Y%m%d-%H%M%S')}.md"
    md.write_text("\n".join(L) + "\n", encoding="utf-8")
    np.savez(OUT / (md.stem + "_per_case.npz"), **{"_".join(k): v for k, v in f1.items()})
    print("\n".join(L))
    print("->", md)


if __name__ == "__main__":
    a = _sys.argv[1:]
    if a[:1] == ["generate"] and len(a) == 3 and a[1] in MODELS and a[2] in ("A", "B"):
        generate(a[1], a[2])
    elif a == ["score"]:
        score()
    else:
        raise SystemExit("usage: generate base|new A|B  |  score")
