"""EXPLORATORY: NV-Reason-CXR-3B (NVIDIA) on the 20 NIH examples of the longitudinal example PDF
(logs/edv_longitudinal_examples_20261020-065035.pdf), added as a fourth column of each page's Finding Comparison.

Not pre-registered; examples, not a test. Cautions recorded on the PDF:
  - the 20 examples were selected *because* CheXagent found a condition MedGemma missed (favours CheXagent);
  - NV-Reason-CXR's model card lists ChestX-ray14 (NIH), MIMIC-CXR and CheXpert among its training data, so
    these NIH images may have been seen in training;
  - NV-Reason-CXR reads one image only (the current one); MedGemma's report used prior + current.

Steps (each resumable, nothing existing is overwritten):
    .venv-medgemma/Scripts/python -I experiments/nvreason_examples20.py run   # reports (transformers >= 4.56)
    .venv/Scripts/python -I experiments/nvreason_examples20.py read           # same reader as own_words_*
    .venv/Scripts/python -I experiments/nvreason_examples20.py pdf            # -> logs/edv_longitudinal_examples_nvreason_<time>.pdf

Model: nvidia/NV-Reason-CXR-3B @ MODEL_REVISION (safetensors, no remote code), fp16, the model card's prompt
"Find abnormalities and support devices.", greedy decoding, max 2048 new tokens. The output is a <think> section
(a region-by-region read with explicit negatives, ending in a summary) and an <answer> section (a list of category
labels such as "Lung Lesion, Lung Opacity, Support Devices"). The reader reads the whole output (both sections, tags
removed), because the label list alone cannot be mapped to the 13 conditions (e.g. "Lung Lesion" = mass or nodule);
the PDF shows the answer labels and the closing summary paragraph of the <think> section.
"""

import sys as _sys, pathlib as _pathlib  # noqa: E401
_root = str(_pathlib.Path(__file__).resolve().parents[1])  # repository root, for medrax.paths
_root in _sys.path or _sys.path.append(_root)
from medrax import paths as cxr_paths  # noqa: E402  machine-specific locations (see .env.example)
import json
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RESULTS = HERE / "results"
EXAMPLES_PDF = ROOT / "logs" / "edv_longitudinal_examples_20261020-065035.pdf"
EXAMPLES_JSON = EXAMPLES_PDF.with_suffix(".json")
NIH = Path((cxr_paths.DATA + "/chestxray14/images"))
MODEL = "nvidia/NV-Reason-CXR-3B"
MODEL_REVISION = "056bd0383b35226554da9dc5866e095df174ae19"
PROMPT = "Find abnormalities and support devices."
MAX_NEW = 2048
REPORTS = RESULTS / "nvreason_ex20_reports.jsonl"
LABELS = RESULTS / "nvreason_ex20_labels.jsonl"
NAME = "NV-Reason-CXR"


def examples():
    return json.loads(EXAMPLES_JSON.read_text(encoding="utf-8"))


def done(path, key):
    if not path.exists():
        return set()
    return {json.loads(l)[key] for l in path.read_text(encoding="utf-8").splitlines() if l.strip()}


def answer_part(text):
    """The <answer> section (category labels); '' if the tag is missing."""
    m = re.search(r"<answer>(.*?)(?:</answer>|$)", text, re.S)
    return m.group(1).strip() if m else ""


def think_part(text):
    """The <think> section (the reasoning read); the text before <answer> if the closing tag is missing."""
    m = re.search(r"<think(?:ing)?>(.*?)(?:</think(?:ing)?>|<answer>|$)", text, re.S)
    return m.group(1).strip() if m else ""


def full_text(text):
    """What the reader reads: the whole output with the tags removed."""
    return re.sub(r"</?(think|thinking|answer)>", " ", text).strip()


def summary_paragraph(text):
    """The last paragraph of the <think> section (the model's own summary)."""
    paras = [q.strip() for q in think_part(text).split("\n") if q.strip()]
    return paras[-1] if paras else ""


def run():
    import torch
    import transformers
    from PIL import Image
    from transformers import AutoModelForImageTextToText

    todo = [e["current"] for e in examples() if e["current"] not in done(REPORTS, "file")]
    print(f"run: {len(todo)} to go", flush=True)
    if not todo:
        return
    from huggingface_hub import hf_hub_download
    from transformers import AutoTokenizer
    from transformers.models.qwen2_vl.image_processing_qwen2_vl import Qwen2VLImageProcessor

    model = AutoModelForImageTextToText.from_pretrained(MODEL, revision=MODEL_REVISION, torch_dtype=torch.float16,
                                                        use_safetensors=True).eval().to("cuda")
    # AutoProcessor would also load a video processor that needs torchvision, which is deliberately not installed in
    # this environment (it would switch MedGemma's image preprocessing). The processor's two steps are done here
    # instead, with the model's own image-processor config and chat template: image -> patches, and the single
    # <|image_pad|> expanded to one token per merged patch (as Qwen2_5_VLProcessor does).
    ip = Qwen2VLImageProcessor.from_pretrained(MODEL, revision=MODEL_REVISION)
    tok = AutoTokenizer.from_pretrained(MODEL, revision=MODEL_REVISION)
    template = Path(hf_hub_download(MODEL, "chat_template.jinja", revision=MODEL_REVISION)).read_text(encoding="utf-8")
    with REPORTS.open("a", encoding="utf-8") as out:
        for f in todo:
            t0 = time.time()
            image = Image.open(NIH / f).convert("RGB")
            messages = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": PROMPT}]}]
            text = tok.apply_chat_template(messages, chat_template=template, tokenize=False, add_generation_prompt=True)
            vis = ip(images=[image], return_tensors="pt")
            n_img = int(vis["image_grid_thw"][0].prod()) // ip.merge_size ** 2
            assert text.count("<|image_pad|>") == 1
            text = text.replace("<|image_pad|>", "<|image_pad|>" * n_img)
            enc = tok(text, return_tensors="pt")
            inputs = {"input_ids": enc.input_ids.to("cuda"), "attention_mask": enc.attention_mask.to("cuda"),
                      "pixel_values": vis["pixel_values"].to("cuda", torch.float16),
                      "image_grid_thw": vis["image_grid_thw"].to("cuda")}
            with torch.no_grad():
                ids = model.generate(**inputs, max_new_tokens=MAX_NEW, do_sample=False)
            new = ids[0][enc.input_ids.shape[1]:]
            raw = tok.decode(new, skip_special_tokens=True, clean_up_tokenization_spaces=False)
            rec = {"file": f, "model": MODEL, "revision": MODEL_REVISION, "prompt": PROMPT, "dtype": "float16",
                   "decoding": "greedy", "max_new_tokens": MAX_NEW, "image_grid_thw": vis["image_grid_thw"][0].tolist(), "new_tokens": int(len(new)),
                   "hit_max_tokens": bool(len(new) >= MAX_NEW), "transformers": transformers.__version__,
                   "report": answer_part(raw), "raw": raw, "seconds": round(time.time() - t0, 1)}
            out.write(json.dumps(rec) + "\n")
            out.flush()
            print(f"{f}: {rec['new_tokens']} tokens, {rec['seconds']} s | {rec['report'][:160]!r}", flush=True)


READ_INPUT = RESULTS / "nvreason_ex20_read_input.jsonl"


def read():
    """Same reader as own_words_* on the whole output (think + answer, tags removed)."""
    sys.path[:0] = [str(ROOT), str(HERE)]
    import own_words_detection as O
    recs = [json.loads(l) for l in REPORTS.read_text(encoding="utf-8").splitlines() if l.strip()]
    if len(recs) < len(examples()):
        raise SystemExit(f"only {len(recs)} of {len(examples())} reports written; run first")
    READ_INPUT.write_text("".join(json.dumps({"file": r["file"], "report": full_text(r["raw"])}) + "\n"
                                  for r in recs), encoding="utf-8")  # derived from REPORTS, safe to rebuild
    O.read({NAME: READ_INPUT}, LABELS)


# ------------------------------------------------------------------ PDF

def pdf():
    import argparse
    import shutil
    import subprocess
    import tempfile
    from collections import Counter

    sys.path[:0] = [str(ROOT), str(HERE)]
    import comparison_edv_pdf as C
    import edv_improvement as E
    import edv_longitudinal as L
    import edv_longitudinal_pdf as LP
    from chexagent_reliability import decide
    from medrax.evidence import EvidenceEngine
    from preview_onepage_report import GREY, OnePage

    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    out = Path(args.out) if args.out else ROOT / "logs" / f"edv_longitudinal_examples_nvreason_{time.strftime('%Y%m%d-%H%M%S')}.pdf"
    if out.exists():
        raise SystemExit(f"{out} already exists; not overwriting")

    ex = examples()
    jl = lambda path, key: {json.loads(l)[key]: json.loads(l) for l in path.read_text(encoding="utf-8").splitlines()}  # noqa: E731
    nv_rep, nv_lab = jl(REPORTS, "file"), jl(LABELS, "file")
    missing = [e["current"] for e in ex if e["current"] not in nv_rep or e["current"] not in nv_lab]
    if missing:
        raise SystemExit(f"not run/read yet: {missing}")
    reports, chex = jl(L.REPORTS, "current"), jl(L.CHEX_A, "current")
    truth, *_ = E.load()
    engine = EvidenceEngine()
    meta = LP.nih_labels()

    # CheXagent's Visual Proof images exactly as in the original PDF (third image on each example page)
    work = Path(tempfile.mkdtemp(prefix="nvreason_pdf_", dir=ROOT / "temp"))
    tool = shutil.which("pdfimages") or (cxr_paths.POPPLER_BIN + "/pdfimages.exe")
    subprocess.run([tool, "-png", "-p", str(EXAMPLES_PDF), str(work / "im")], check=True)
    by_page = Counter()
    proof = {}
    for p in sorted(work.glob("im-*.png")):
        page = int(p.name.split("-")[1])
        by_page[page] += 1
        if by_page[page] == 3:
            proof[page] = p

    def nv_cell(lab):
        """'Stated' / 'Possible' with the location the reader found in NV-Reason's report, or 'Not mentioned'."""
        if lab["score"] == 0:
            return "Not mentioned"
        loc = lab["answer"].replace(" (possible)", "").strip()
        word = "Possible" if lab["score"] < 1 else "Stated"
        return word + ("" if not loc or loc.startswith("Present") else f": {loc[0].lower() + loc[1:]}")

    # --- four-column table (MedGemma | CheXagent | NV-Reason-CXR | NIH label), used by C._draw_page
    cols = [("MedGemma finding", 0.29), ("CheXagent evidence", 0.21), ("NV-Reason-CXR (current image only)", 0.20),
            ("Ground truth (NIH label)", 0.30)]

    def draw_table(pdf, x, y, w, items, dry_run=False):
        size, lh, pad = 8, 3.6, 1.3
        rows = [(i["name"], i["status"] + (f" ({i['p_present']:.2f})" if i.get("p_present") is not None else ""),
                 i["nvreason"], i["ground_truth"]) for i in items] or [("No abnormal findings stated", "", "", "")]
        widths = [w * f for _, f in cols]

        def height(cells, bold=False):
            pdf.font(size, bold)
            return pad * 2 + lh * max(len(pdf.multi_cell(cw - 2 * pad, lh, c or " ", dry_run=True, output="LINES"))
                                      for c, cw in zip(cells, widths))
        total = height([c for c, _ in cols], True) + sum(height(r) for r in rows)
        if dry_run:
            return total
        pdf.set_draw_color(200, 204, 212)
        for n, cells in enumerate([[c for c, _ in cols]] + rows):
            h, cx = height(cells, n == 0), x
            for k, (text, cw) in enumerate(zip(cells, widths)):
                if n == 0:
                    pdf.set_fill_color(236, 239, 244)
                pdf.rect(cx, y, cw, h, style="DF" if n == 0 else "D")
                if n == 0:
                    pdf.font(size, True)
                elif k == 1 and text.split(" (")[0] in C.STATUS_STYLE:
                    pdf.font(size, True, C.STATUS_STYLE[text.split(" (")[0]])
                elif k == 2:
                    if text.startswith("Stated"):
                        pdf.font(size, True)
                    else:
                        pdf.font(size, text.startswith("Possible"), GREY)
                elif k == 3 and text == C.NOT_IN_GT:
                    pdf.font(size, True, GREY)
                else:
                    pdf.font(size)
                pdf.set_xy(cx + pad, y + pad)
                pdf.multi_cell(cw - 2 * pad, lh, text, align="L")
                cx += cw
            y += h
        return total

    C.draw_table = draw_table
    # "Generated Report" bar names both reports on these pages
    orig_bar = OnePage.title_bar

    def title_bar(self, x, y, w, text, size=10):
        if text == "Generated Report":
            text = "Generated Reports: MedGemma (prior + current images) and NV-Reason-CXR (current image only)"
        return orig_bar(self, x, y, w, text, size)
    OnePage.title_bar = title_bar
    legend = LP.LEGEND[:4] + [
        ("NV-Reason-CXR", "whether NV-Reason-CXR-3B's own report (current image only, prompt \"Find abnormalities "
                          "and support devices.\") states the condition, read by the same local reader as MedGemma's "
                          "report. Rows marked 'NV-Reason only' are conditions neither MedGemma's report nor "
                          "CheXagent's Consider list contains; their CheXagent column is CheXagent's status for that "
                          "condition."),
        LP.LEGEND[4]]

    doc = OnePage()
    intro_page(doc, OnePage, GREY, ex, nv_rep, nv_lab, truth, E.CONDITIONS)
    stats = Counter()
    for k, e in enumerate(ex, 1):
        f, prior = e["current"], e["prior"]
        lab = nv_lab[f]["labels"]
        items = []
        for r in e["rows"]:
            items.append({**r, "nvreason": nv_cell(lab[r["finding"]])})
        listed = {r["finding"] for r in e["rows"]}
        for c in L.CONDITIONS:
            if c in listed or lab.get(c, {}).get("score", 0) == 0:
                continue
            p = chex[f]["p_present"][c]
            st = LP.STATUS[decide(engine, c, p)] if p is not None else "Not scored"
            items.append({"finding": c, "name": f"{c.capitalize()} (NV-Reason only)", "status": st, "p_present": p,
                          "nvreason": nv_cell(lab[c]), "ground_truth": LP.IN_GT if truth[(f, c)] else C.NOT_IN_GT})
        for it in items:
            stats[(it["nvreason"] != "Not mentioned", it["ground_truth"] == LP.IN_GT)] += 1
        labs = lambda im: meta[im]["Finding Labels"].replace("_", " ").replace("|", ", ")  # noqa: E731
        raw = nv_rep[f]["raw"]
        nv_secs = [("NV-Reason-CXR-3B, current image only: answer labels", answer_part(raw) or "(no <answer> tag)"),
                   ("NV-Reason-CXR-3B: closing summary of its reasoning", summary_paragraph(raw))]
        page = {
            "title": f"Example {k}",
            "row": f"NIH patient {meta[f]['Patient ID']}  ·  prior {prior} (follow-up {meta[prior]['Follow-up #']}, "
                   f"{meta[prior]['View Position']})  ·  current {f} (follow-up {meta[f]['Follow-up #']}, "
                   f"{meta[f]['View Position']})",
            "generated": [("MedGemma 1.5 (base), prior + current:", "")] + C.sections(reports[f]["report"].splitlines())
                         + nv_secs,
            "truth": [("", f"Current image: {labs(f)}."), ("", f"Prior image: {labs(prior)}.")],
        }
        C.draw_page(doc, page, str(NIH / prior), str(NIH / f), str(proof[k + 1]), items,
                    truth_title="Ground Truth (NIH labels)", legend=legend)
        print(f"Example {k}: {f}  " + "; ".join(f"{i['finding']}: {i['nvreason']}" for i in items), flush=True)
    out.parent.mkdir(parents=True, exist_ok=True)
    doc.output(str(out))
    shutil.rmtree(work, ignore_errors=True)
    print(f"-> {out}\nrows: NV-Reason states & NIH present {stats[(True, True)]}, states & not labelled "
          f"{stats[(True, False)]}, silent & NIH present {stats[(False, True)]}, silent & not labelled {stats[(False, False)]}")


def intro_page(pdf, OnePage, GREY, ex, nv_rep, nv_lab, truth, conditions):
    files = [e["current"] for e in ex]
    pos = sum(truth[(f, c)] for f in files for c in conditions)
    neg = len(files) * len(conditions) - pos
    said = lambda f, c: nv_lab[f]["labels"][c]["score"] >= 1.0  # noqa: E731
    caught = sum(said(f, c) for f in files for c in conditions if truth[(f, c)])
    fa = sum(said(f, c) for f in files for c in conditions if not truth[(f, c)])
    capped = sum(nv_rep[f]["hit_max_tokens"] for f in files)
    no_tag = sum(not answer_part(nv_rep[f]["raw"]) for f in files)
    pdf.add_page()
    W = pdf.w - pdf.l_margin - pdf.r_margin
    pdf.set_xy(pdf.l_margin, 14)
    pdf.font(15, True)
    pdf.multi_cell(W, 7, "MedGemma longitudinal reports with a CheXagent image check: examples, with NV-Reason-CXR "
                         "added", align="C")
    pdf.font(8.5, color=GREY)
    pdf.cell(W, 5, "The 20 examples of edv_longitudinal_examples_20261020-065035.pdf, unchanged, plus one column",
             align="C", new_x="LMARGIN", new_y="NEXT")
    paras = [
        ("What is new on these pages", "Each page is the original example page (same images, MedGemma report, "
         "CheXagent boxes and statuses, NIH labels) with NV-Reason-CXR-3B added: its report under MedGemma's, and a "
         "column in the Finding Comparison saying whether its report states each condition. Conditions only "
         "NV-Reason-CXR states are added as extra rows marked 'NV-Reason only'."),
        ("NV-Reason-CXR-3B", f"NVIDIA's chest X-ray reasoning model (Qwen2.5-VL-3B fine-tuned; {MODEL} revision "
         f"{MODEL_REVISION[:8]}; non-commercial research licence). Run locally on the current image only with the "
         f"model card's prompt \"{PROMPT}\", greedy decoding, up to {MAX_NEW} new tokens. Its output is a reasoning "
         f"section (a region-by-region read with explicit negatives, ending in a summary) and an answer that is only a "
         f"list of category labels (e.g. 'Lung Lesion, Lung Opacity, Support Devices'). The whole output was read for "
         f"the 13 conditions by the same local reader ({cxr_paths.READER_MODEL}) used for the MAIRA-2 and CheXagent own-word "
         f"reports, because the labels alone do not map to the conditions (e.g. 'Lung Lesion' = mass or nodule). Each "
         f"page shows the answer labels and the closing summary of the reasoning. {capped} of 20 outputs reached the "
         f"token limit; {no_tag} had no answer section."),
        ("Over these 20 images (13 conditions each)", f"NIH labels {pos} conditions present and {neg} absent. "
         f"NV-Reason-CXR's report states {caught} of the {pos} labelled present and {fa} of the {neg} labelled absent "
         f"('possible' not counted). For comparison on the same 20 images, see "
         f"experiments/results/own_words_examples20.md (CheXagent and MAIRA-2 own reports)."),
        ("Why these numbers cannot rank the models", "The 20 pages were selected because CheXagent found a "
         "condition MedGemma's report missed and NIH labels it, so they favour CheXagent. NV-Reason-CXR's model card "
         "lists ChestX-ray14 (NIH), MIMIC-CXR and CheXpert among its training data, so it may have seen these very "
         "images. It reads one image, while MedGemma read the prior and current. NIH labels are text-mined and give "
         "no location; NV-Reason-CXR's sides are not checked. Twenty images is far too few for a comparison. Not "
         "pre-registered; an AI research output, not reviewed by a radiologist."),
    ]
    y = pdf.get_y() + 6
    for head, text in paras:
        y = pdf.title_bar(pdf.l_margin, y, W, head)
        pdf.set_xy(pdf.l_margin, y)
        pdf.font(9)
        pdf.multi_cell(W, 4.6, text, align="L")
        y = pdf.get_y() + 5
    pdf.set_xy(pdf.l_margin, pdf.h - 12)
    pdf.font(6.8, color=GREY)
    pdf.cell(W, 3.2, f"Page {pdf.page_no()} of {{nb}}", align="R")


if __name__ == "__main__":
    {"run": run, "read": read, "pdf": pdf}[sys.argv[1]]()
