"""Rerun the study's 499-pair NIH analysis (experiments/edv_trained.py) with the LATEST fine-tuned MedGemma.

The study's own functions are reused unchanged (same pairs, prompt, placeholders, greedy decoding, reader prompts,
AUC and bootstrap); only the model folder and the input/output files are pointed elsewhere. The frozen study results
in experiments/results/ are never written: everything goes to experiments/results/edv_latest_<revision>/.

Steps (resumable; each skips pairs already done):
    .venv-medgemma/Scripts/python experiments/edv_latest.py generate   # reports with the latest model
    .venv/Scripts/python experiments/edv_latest.py read                # latest-model reports, CXR_READER_MODEL
    .venv/Scripts/python experiments/edv_latest.py read_base           # the base model's saved reports, same reader
    .venv/Scripts/python experiments/edv_latest.py analyze             # mean AUC, CheXagent combinations, comparison language

Model folder: CXR_MEDGEMMA_LATEST in .env (default <CXR_MODEL_ROOT>/medgemma_trained_c1639f9); revision in REVISION.
"""

import sys as _sys, pathlib as _pathlib  # noqa: E401
_root = str(_pathlib.Path(__file__).resolve().parents[1])  # repository root, for medrax.paths
_root in _sys.path or _sys.path.append(_root)
from medrax import paths as cxr_paths  # noqa: E402  machine-specific locations (see .env.example)
import json
import os
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import edv_trained as T  # noqa: E402

REVISION = "c1639f97cb7a532968fdb37b12e17eff349a4cd7"  # vaniinfoorg/medgemma_trained, uploaded 2026-12-20
MODEL = os.environ.get("CXR_MEDGEMMA_LATEST", f"{cxr_paths.MODELS}/medgemma_trained_c1639f9")
OUT = T.RESULTS / f"edv_latest_{REVISION[:7]}"
REPORTS, LABELS = OUT / "reports.jsonl", OUT / "labels.jsonl"
BASE_LABELS = OUT / f"base_labels_{cxr_paths.READER_MODEL.replace(':', '_')}.jsonl"
FROZEN = {T.REPORTS, T.LABELS, T.REPORT}

# Explicit change statements (stricter than the study's CHANGE word list, which also counts "prior" or "compared")
EXPLICIT = re.compile(r"interval|unchanged|stable|improv|worsen|resolv|no (significant )?change|\bnew\b", re.I)


def point(reports, labels, report_md=None):
    for p in (reports, labels, report_md):
        assert p is None or p not in FROZEN, f"refusing to write a frozen study file: {p}"
    T.MODEL, T.REPORTS, T.LABELS = MODEL, reports, labels
    if report_md:
        T.REPORT = report_md


def main(step):
    OUT.mkdir(parents=True, exist_ok=True)
    meta = OUT / "run_info.json"
    if not meta.exists():
        meta.write_text(json.dumps({"model_folder": MODEL, "revision": REVISION, "reader": cxr_paths.READER_MODEL,
                                    "started": time.strftime("%Y-%m-%d %H:%M:%S")}, indent=1), encoding="utf-8")
    if step == "generate":
        point(REPORTS, LABELS)
        T.generate()
    elif step == "read":
        point(REPORTS, LABELS)
        T.read()
    elif step == "read_base":
        import edv_longitudinal as L
        point(L.REPORTS, BASE_LABELS)  # the base model's saved reports (read only), labels to a new file
        T.read()
    elif step == "analyze":
        import edv_longitudinal as L
        md = OUT / f"edv_latest_{time.strftime('%Y%m%d-%H%M%S')}.md"
        point(REPORTS, LABELS, md)
        L.LABELS = BASE_LABELS  # base labels from the same reader as the latest model's
        T.analyze()
        files = [p["current"] for p in json.loads(T.PAIRS.read_text(encoding="utf-8"))]
        jl = lambda path: {json.loads(x)["current"]: json.loads(x)["report"]  # noqa: E731
                           for x in path.read_text(encoding="utf-8").splitlines()}
        new, base = jl(REPORTS), jl(L.REPORTS)
        dup = max(sum(new[f].strip() == t for f in files) for t in {new[f].strip() for f in files})
        extra = ["", "## Added for the latest model", "",
                 f"- Model folder {MODEL}, Hugging Face revision {REVISION}; reader {cxr_paths.READER_MODEL} for both "
                 "the latest model's and the base model's reports.",
                 f"- Explicit change statements (interval, unchanged, stable, improved, worse, resolved, new, no change): "
                 f"latest {sum(bool(EXPLICIT.search(new[f])) for f in files)} of {len(files)}, "
                 f"base {sum(bool(EXPLICIT.search(base[f])) for f in files)} of {len(files)}.",
                 f"- Most frequent identical report: {dup} of {len(files)} reports are word for word the same."]
        with md.open("a", encoding="utf-8") as f:
            f.write("\n".join(extra) + "\n")
        print("\n".join(extra))
        print("->", md)
    else:
        raise SystemExit("step: generate | read | read_base | analyze")


if __name__ == "__main__":
    main(sys.argv[1])
