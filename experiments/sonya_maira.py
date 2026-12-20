"""MAIRA-2 single-image reports on the 20 Sonya patients (same masked frontal image as the other models), with
exactly the settings of the NIH own-words study (own_words_detection.maira): microsoft/maira-2 at the pinned
MAIRA_REVISION, current frontal only, no indication/technique/comparison/prior, no grounding, greedy, 300 new tokens.

    .venv/Scripts/python -I experiments/sonya_maira.py run    -> logs/sonya/maira_reports.jsonl (resumable)
    READER_URL=... .venv/Scripts/python -I experiments/sonya_maira.py read   -> logs/sonya/maira_labels.jsonl

Site patient data: outputs stay in git-ignored logs/sonya/.
"""
import sys as _sys, pathlib as _pathlib  # noqa: E401
_root = str(_pathlib.Path(__file__).resolve().parents[1])  # repository root, for medrax.paths
_root in _sys.path or _sys.path.append(_root)
from medrax import paths as cxr_paths  # noqa: E402  machine-specific locations (see .env.example)
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import sonya_reports as S  # noqa: E402

REPORTS = S.OUT / "maira_reports.jsonl"
LABELS = S.OUT / "maira_labels.jsonl"
MAX_NEW = 300


def run():
    import torch
    from PIL import Image
    from transformers import AutoModelForCausalLM, AutoProcessor
    from vindr_grounding_amendment import MAIRA_REVISION

    have = set()
    if REPORTS.exists():
        have = {json.loads(l)["pt"] for l in REPORTS.read_text(encoding="utf-8").splitlines() if l.strip()}
    todo = [r for r in S.inputs() if r["pt"] not in have]
    print(f"MAIRA-2: {len(todo)} to go", flush=True)
    if not todo:
        return
    kw = dict(cache_dir=cxr_paths.MODELS, trust_remote_code=True, revision=MAIRA_REVISION)
    model = AutoModelForCausalLM.from_pretrained("microsoft/maira-2", device_map="cuda", torch_dtype=torch.bfloat16,
                                                 **kw).eval()
    proc = AutoProcessor.from_pretrained("microsoft/maira-2", **kw)
    for r in todo:
        inputs = proc.format_and_preprocess_reporting_input(
            current_frontal=Image.open(r["masked"]).convert("RGB"), current_lateral=None, prior_frontal=None,
            indication=None, technique=None, comparison=None, prior_report=None, get_grounding=False,
            return_tensors="pt")
        inputs = {k: v.to("cuda") for k, v in inputs.items()}
        with torch.no_grad():
            ids = model.generate(**inputs, max_new_tokens=MAX_NEW, use_cache=True, do_sample=False)
        new = ids[0][inputs["input_ids"].shape[-1]:]
        report = proc.decode(new, skip_special_tokens=True).strip()
        with REPORTS.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"pt": r["pt"], "image": r["image"], "model": "microsoft/maira-2",
                                "revision": MAIRA_REVISION, "max_new_tokens": MAX_NEW, "do_sample": False,
                                "n_tokens": int(len(new)), "report": report}) + "\n")
        print(f"maira pt{r['pt']} ({len(new)} tok): {report[:90]!r}", flush=True)


def read():
    import sonya_qwen4 as Q
    Q.read(REPORTS, LABELS, source="maira")


if __name__ == "__main__":
    {"run": run, "read": read}[sys.argv[1]]()
