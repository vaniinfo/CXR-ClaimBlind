"""Write one longitudinal report with the team's fine-tuned MedGemma (step 1 of the pipeline demo notebook).

Runs in .venv-medgemma (transformers 4.57.3), which the fine-tuned model needs; the notebook calls it as a separate
process because CheXagent needs the other environment. The prompt and decoding are the ones used for the study's
499 NIH pairs (experiments/edv_trained.py, generate): prior image, prior report, current image, indication,
greedy decoding, at most 512 new tokens.

If no prior image is given, the prior-image block is left out and a note is printed: the model was trained and
evaluated only with a prior image, so single-image output is outside the tested setting.

    .venv-medgemma/Scripts/python experiments/demo_medgemma_report.py --current CUR.png [--prior PRIOR.png]
        [--prior-report TEXT] [--indication TEXT] --out report.json
"""
import sys as _sys, pathlib as _pathlib  # noqa: E401
_root = str(_pathlib.Path(__file__).resolve().parents[1])  # repository root, for medrax.paths
_root in _sys.path or _sys.path.append(_root)
from medrax import paths as cxr_paths  # noqa: E402  machine-specific locations (see .env.example)
import argparse
import json
import time
from pathlib import Path

# Same placeholders as experiments/edv_trained.py (NIH pairs have no prior report or indication)
PRIOR_REPORT, INDICATION = "Not available.", "Not provided."


def build_messages(current, prior, prior_report, indication):
    from PIL import Image
    content = []
    if prior:
        content += [{"type": "text", "text": "Prior chest X-ray:"},
                    {"type": "image", "image": Image.open(prior).convert("RGB")}]
    else:
        content += [{"type": "text", "text": "Prior chest X-ray: Not available."}]
    content += [{"type": "text", "text": f"Prior report:\n{prior_report}"},
                {"type": "text", "text": "Current chest X-ray:"},
                {"type": "image", "image": Image.open(current).convert("RGB")},
                {"type": "text", "text": f"Clinical indication for current study: {indication}\n\n"
                                         "Compare the current chest X-ray to the prior chest X-ray. "
                                         "Describe any interval change in findings and provide an impression."}]
    return [{"role": "user", "content": content}]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--current", required=True)
    ap.add_argument("--prior")
    ap.add_argument("--prior-report", default=PRIOR_REPORT)
    ap.add_argument("--indication", default=INDICATION)
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default=cxr_paths.MEDGEMMA_TRAINED)
    args = ap.parse_args()
    if not args.prior:
        print("NOTE: no prior image; the fine-tuned model was evaluated only with a prior image.", flush=True)

    import torch
    from transformers import AutoProcessor, Gemma3ForConditionalGeneration
    t0 = time.time()
    proc = AutoProcessor.from_pretrained(args.model)
    model = Gemma3ForConditionalGeneration.from_pretrained(args.model, dtype=torch.bfloat16, device_map="cuda").eval()
    msgs = build_messages(args.current, args.prior, args.prior_report, args.indication)
    inp = proc.apply_chat_template(msgs, add_generation_prompt=True, tokenize=True, return_dict=True,
                                   return_tensors="pt").to("cuda", dtype=torch.bfloat16)
    with torch.no_grad():
        ids = model.generate(**inp, max_new_tokens=512, do_sample=False)
    text = proc.decode(ids[0][inp["input_ids"].shape[-1]:], skip_special_tokens=True).strip()
    Path(args.out).write_text(json.dumps({
        "current": args.current, "prior": args.prior, "prior_report": args.prior_report,
        "indication": args.indication, "model": Path(args.model).name, "report": text,
        "seconds": round(time.time() - t0, 1)}, indent=1), encoding="utf-8")
    print(f"report written ({time.time() - t0:.0f} s)", flush=True)


if __name__ == "__main__":
    main()
