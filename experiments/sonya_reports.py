"""EXPLORATORY: four models' single-image reports on the 20-patient set from Dr. Franco's site (sent by Sonya),
compared with the site radiologist's report, in one PDF.

Data: <CXR_DATA_ROOT>/doctor_response/Sonya Dataset (46 JPEG viewer exports, 20 de-identified PDF reports). One
frontal image per patient (FRONTAL below; pt19 has only oblique views and pt20 only a decubitus view, used but
flagged). The viewer's burned-in corner text (exam date/time, sex, IDs, device, exposure) is blacked out on the
copies the models see and the PDF shows (CORNERS); the originals are not changed. No prior images were sent, so
every model reads the current image only (not longitudinal).

Models (current image only, greedy):
  - base MedGemma 1.5 (Ollama medgemma1.5:4b, medrax/docs/medgemma_report_prompt.txt; as edv_improvement.generate)
  - trained MedGemma (vaniinfoorg/medgemma_trained @ e346cb15); it was trained on prior + current pairs, here
    given the current image alone with "Describe the findings ... and provide an impression" (outside its training
    format)
  - CheXagent: six-area own-words report (as own_words_detection.chexagent), "Is there X?" score for 13 conditions
    (single-image query, Evidence Engine v1.0 cut-offs), boxes for the conditions it supports
  - NV-Reason-CXR-3B @ 056bd038 (as nvreason_examples20.run)
Reader: the local Qwen reader (CXR_READER_MODEL) (comparison_edv_pdf.ground_truth_locations) reads the site report and each
model's report for the 13 conditions.

    .venv/Scripts/python -I experiments/sonya_reports.py prepare      # masked inputs + report text
    .venv/Scripts/python -I experiments/sonya_reports.py base         # base MedGemma via Ollama
    .venv-medgemma/Scripts/python -I experiments/sonya_reports.py trained
    .venv-medgemma/Scripts/python -I experiments/sonya_reports.py nvreason
    .venv/Scripts/python -I experiments/sonya_reports.py chexagent
    .venv/Scripts/python -I experiments/sonya_reports.py read
    .venv/Scripts/python -I experiments/sonya_reports.py pdf          # -> logs/sonya/sonya_reports_<time>.pdf

All outputs are in logs/sonya/ (git-ignored): site patient data, share only within the research team.
Each step is resumable and appends; nothing is overwritten except the derived inputs.json.
"""

import sys as _sys, pathlib as _pathlib  # noqa: E401
_root = str(_pathlib.Path(__file__).resolve().parents[1])  # repository root, for medrax.paths
_root in _sys.path or _sys.path.append(_root)
from medrax import paths as cxr_paths  # noqa: E402  machine-specific locations (see .env.example)
import base64
import io
import json
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = Path((cxr_paths.DATA + "/doctor_response/Sonya Dataset"))
IMAGES = DATA / "All_Patient_Images" / "All_Patient_Images"
REPORTS_DIR = DATA / "Anonymized_Reports"
MASKED = DATA / "model_inputs_masked_20261201"
OUT = ROOT / "logs" / "sonya"
INPUTS = OUT / "inputs.json"
FILES = {m: OUT / f"{m}_reports.jsonl" for m in ("base", "trained", "chexagent", "nvreason")}
LABELS = OUT / "labels.jsonl"
POPPLER = Path(cxr_paths.POPPLER_BIN)

# one frontal image per patient (duplicates and laterals checked 2026-12-01: pixel correlation and overlay view tag)
FRONTAL = {1: "pt1.2", 2: "pt2.2", 3: "pt3.1", 4: "pt4.1", 5: "pt5.1", 6: "pt6.4", 7: "pt7.1", 8: "pt8.3",
           9: "pt9.1", 10: "pt10.1", 11: "pt11.2", 12: "pt12.1", 13: "pt13.4", 14: "pt14.1", 15: "pt15.1",
           16: "pt16.1", 17: "pt17.2", 18: "pt18.1", 19: "pt19.1", 20: "pt20.1"}
FLAGS = {7: "infant", 8: "infant", 9: "infant", 15: "neonate", 19: "oblique view, no frontal image sent",
         20: "infant; left lateral decubitus view, no frontal image sent",
         10: "two reports in the file; the second concerns a necklace removal and a hand X-ray"}
# burned-in viewer text, 1024 x 1024 exports: (left, top, right, bottom)
CORNERS = [(730, 0, 1024, 95), (0, 0, 95, 32), (0, 925, 245, 1024), (730, 950, 1024, 1024)]
TRAINED = cxr_paths.MEDGEMMA_TRAINED  # vaniinfoorg/medgemma_trained @ e346cb15


def jl(path):
    return {json.loads(l)["pt"]: json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()} \
        if path.exists() else {}


def inputs():
    return json.loads(INPUTS.read_text(encoding="utf-8"))


def todo_for(m):
    have = jl(FILES[m])
    return [r for r in inputs() if r["pt"] not in have]


def append(m, rec):
    with FILES[m].open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")


# ------------------------------------------------------------------ prepare

def prepare():
    from PIL import Image, ImageDraw
    OUT.mkdir(parents=True, exist_ok=True)
    MASKED.mkdir(exist_ok=True)
    tool = POPPLER / "pdftotext.exe"
    recs = []
    for pt, stem in FRONTAL.items():
        src = IMAGES / f"{stem}.jpg"
        im = Image.open(src).convert("RGB")
        assert im.size == (1024, 1024), (stem, im.size)
        d = ImageDraw.Draw(im)
        for box in CORNERS:
            d.rectangle(box, fill="black")
        dst = MASKED / f"{stem}_masked.png"
        if not dst.exists():
            im.save(dst)
        text = subprocess.run([str(tool), "-layout", str(REPORTS_DIR / f"pt{pt}.pdf"), "-"], capture_output=True,
                              text=True, encoding="utf-8", check=True).stdout
        text = re.sub(r"^\s*Radiology Report\s*\n\s*Patient: pt\d+\s*\n", "", text).strip()
        recs.append({"pt": pt, "image": stem, "masked": str(dst), "flag": FLAGS.get(pt, ""), "reference": text})
    INPUTS.write_text(json.dumps(recs, indent=1), encoding="utf-8")
    print(f"{len(recs)} patients -> {INPUTS}; masked images in {MASKED}")


# ------------------------------------------------------------------ models

def base():
    from PIL import Image
    prompt = (ROOT / "medrax" / "docs" / "medgemma_report_prompt.txt").read_text(encoding="utf-8").strip()
    for r in todo_for("base"):
        image = Image.open(r["masked"]).convert("RGB")
        image.thumbnail((1024, 1024))
        buf = io.BytesIO()
        image.save(buf, format="PNG")
        body = {"model": "medgemma1.5:4b", "temperature": 0, "max_tokens": 450, "messages": [{"role": "user", "content": [
            {"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()}},
            {"type": "text", "text": prompt}]}]}
        req = urllib.request.Request("http://localhost:11434/v1/chat/completions", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
        text = json.load(urllib.request.urlopen(req, timeout=600))["choices"][0]["message"]["content"]
        append("base", {"pt": r["pt"], "image": r["image"], "model": "ollama medgemma1.5:4b", "temperature": 0,
                        "max_tokens": 450, "report": text.strip()})
        print(f"base pt{r['pt']}: {text[:100]!r}", flush=True)


def trained():
    import torch
    from PIL import Image
    from transformers import AutoProcessor, Gemma3ForConditionalGeneration
    todo = todo_for("trained")
    print(f"trained: {len(todo)} to go", flush=True)
    if not todo:
        return
    proc = AutoProcessor.from_pretrained(TRAINED)
    model = Gemma3ForConditionalGeneration.from_pretrained(TRAINED, dtype=torch.bfloat16, device_map="cuda").eval()
    instruction = ("Clinical indication for current study: Not provided.\n\n"
                   "Describe the findings in the current chest X-ray and provide an impression.")
    for r in todo:
        msgs = [{"role": "user", "content": [
            {"type": "text", "text": "Current chest X-ray:"},
            {"type": "image", "image": Image.open(r["masked"]).convert("RGB")},
            {"type": "text", "text": instruction}]}]
        inp = proc.apply_chat_template(msgs, add_generation_prompt=True, tokenize=True, return_dict=True,
                                       return_tensors="pt").to("cuda", dtype=torch.bfloat16)
        with torch.no_grad():
            ids = model.generate(**inp, max_new_tokens=512, do_sample=False)
        text = proc.decode(ids[0][inp["input_ids"].shape[-1]:], skip_special_tokens=True).strip()
        append("trained", {"pt": r["pt"], "image": r["image"], "model": "vaniinfoorg/medgemma_trained@e346cb15",
                           "prompt": "Current chest X-ray: <image> " + instruction, "max_new_tokens": 512,
                           "report": text})
        print(f"trained pt{r['pt']}: {text[:100]!r}", flush=True)


def nvreason():
    import torch
    from huggingface_hub import hf_hub_download
    from PIL import Image
    from transformers import AutoModelForImageTextToText, AutoTokenizer
    from transformers.models.qwen2_vl.image_processing_qwen2_vl import Qwen2VLImageProcessor
    sys.path.insert(0, str(HERE))
    import nvreason_examples20 as N  # same model, revision, prompt and preprocessing as the NIH examples
    todo = todo_for("nvreason")
    print(f"nvreason: {len(todo)} to go", flush=True)
    if not todo:
        return
    model = AutoModelForImageTextToText.from_pretrained(N.MODEL, revision=N.MODEL_REVISION, torch_dtype=torch.float16,
                                                        use_safetensors=True).eval().to("cuda")
    ip = Qwen2VLImageProcessor.from_pretrained(N.MODEL, revision=N.MODEL_REVISION)
    tok = AutoTokenizer.from_pretrained(N.MODEL, revision=N.MODEL_REVISION)
    template = Path(hf_hub_download(N.MODEL, "chat_template.jinja", revision=N.MODEL_REVISION)).read_text(encoding="utf-8")
    for r in todo:
        image = Image.open(r["masked"]).convert("RGB")
        msgs = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": N.PROMPT}]}]
        text = tok.apply_chat_template(msgs, chat_template=template, tokenize=False, add_generation_prompt=True)
        vis = ip(images=[image], return_tensors="pt")
        n_img = int(vis["image_grid_thw"][0].prod()) // ip.merge_size ** 2
        text = text.replace("<|image_pad|>", "<|image_pad|>" * n_img)
        enc = tok(text, return_tensors="pt")
        with torch.no_grad():
            ids = model.generate(input_ids=enc.input_ids.to("cuda"), attention_mask=enc.attention_mask.to("cuda"),
                                 pixel_values=vis["pixel_values"].to("cuda", torch.float16),
                                 image_grid_thw=vis["image_grid_thw"].to("cuda"), max_new_tokens=N.MAX_NEW,
                                 do_sample=False)
        new = ids[0][enc.input_ids.shape[1]:]
        raw = tok.decode(new, skip_special_tokens=True, clean_up_tokenization_spaces=False)
        append("nvreason", {"pt": r["pt"], "image": r["image"], "model": f"{N.MODEL}@{N.MODEL_REVISION}",
                            "prompt": N.PROMPT, "new_tokens": int(len(new)), "hit_max_tokens": len(new) >= N.MAX_NEW,
                            "raw": raw, "answer": N.answer_part(raw), "summary": N.summary_paragraph(raw),
                            "report": N.full_text(raw)})
        print(f"nvreason pt{r['pt']}: {len(new)} tokens | {N.answer_part(raw)!r}", flush=True)


def chexagent():
    sys.path[:0] = [str(ROOT), str(HERE)]
    import edv_improvement as E
    import own_words_detection as O
    from chexagent_reliability import decide
    from medrax.evidence import EvidenceEngine
    from medrax.tools.xray_vqa import XRayVQATool
    todo = todo_for("chexagent")
    print(f"chexagent: {len(todo)} to go", flush=True)
    if not todo:
        return
    tool = XRayVQATool(cache_dir=cxr_paths.MODELS, device="cuda", temp_dir="temp")
    engine = EvidenceEngine()
    for r in todo:
        path = r["masked"]
        parts = [tool._generate_response([path], f'Please provide a detailed description of "{a}" in the chest X-ray',
                                         200)[0].strip() for a in O.AREAS]
        p = {}
        for c in E.CONDITIONS:
            _, yn = tool._generate_response([path], f"Is there {c}?", 8)
            p[c] = yn["p_yes"] if yn else None
        found = [c for c in E.CONDITIONS if p[c] is not None and decide(engine, c, p[c]) == "FOUND"]
        proof, annotated = tool.locate_findings(path, found) if found else ([], None)
        boxes = {q["finding"]: [b["box_normalized"] for b in q["boxes"]] for q in proof if q["localized"]}
        append("chexagent", {"pt": r["pt"], "image": r["image"], "areas": parts, "report": " ".join(parts),
                             "p_present": p, "found": found, "boxes": boxes, "annotated": annotated})
        print(f"chexagent pt{r['pt']}: found {found}", flush=True)


# ------------------------------------------------------------------ reader

SOURCES = ["reference", "base", "trained", "chexagent", "nvreason"]


def read():
    sys.path[:0] = [str(ROOT), str(HERE)]
    import edv_improvement as E
    from comparison_edv_pdf import NOT_IN_GT, ground_truth_locations, make_extractor
    texts = {(s, r["pt"]): r["reference"] for r in inputs() for s in ["reference"]}
    for m in FILES:
        for pt, r in jl(FILES[m]).items():
            texts[(m, pt)] = r["report"]
    have = set()
    if LABELS.exists():
        have = {(json.loads(l)["source"], json.loads(l)["pt"]) for l in LABELS.read_text(encoding="utf-8").splitlines()}
    todo = [k for k in sorted(texts, key=lambda k: (k[1], SOURCES.index(k[0]))) if k not in have]
    print(f"read: {len(todo)} to go", flush=True)
    extractor = make_extractor(cxr_paths.READER_MODEL)
    with LABELS.open("a", encoding="utf-8") as out:
        for s, pt in todo:
            ans = ground_truth_locations(extractor, texts[(s, pt)], E.CONDITIONS, with_evidence=True,
                                         extra_rules=E.EXTRA_RULES)
            out.write(json.dumps({"source": s, "pt": pt, "labels": {
                c: {"answer": a[0], "evidence": a[1],
                    "score": 0.0 if a[0] == NOT_IN_GT else 0.5 if "(possible)" in a[0] else 1.0}
                for c, a in ans.items()}}) + "\n")
            out.flush()
            print(f"read {s} pt{pt}: {[c for c, a in ans.items() if a[0] != NOT_IN_GT]}", flush=True)


# ------------------------------------------------------------------ PDF

NAMES = {"reference": "Site report", "base": "Base MedGemma 1.5", "trained": "Trained MedGemma",
         "chexagent": "CheXagent report", "nvreason": "NV-Reason-CXR"}


def pdf():
    import tempfile
    from collections import Counter

    sys.path[:0] = [str(ROOT), str(HERE)]
    import comparison_edv_pdf as C
    import edv_improvement as E
    import edv_longitudinal_pdf as LP
    from chexagent_reliability import decide
    from medrax.evidence import EvidenceEngine
    from preview_onepage_report import GREY, OnePage

    recs = inputs()
    rep = {m: jl(FILES[m]) for m in FILES}
    lab = {}
    for l in LABELS.read_text(encoding="utf-8").splitlines():
        d = json.loads(l)
        lab[(d["source"], d["pt"])] = d["labels"]
    missing = [(s, r["pt"]) for r in recs for s in SOURCES if (s, r["pt"]) not in lab]
    if missing:
        raise SystemExit(f"not read yet: {missing[:10]} ...")
    engine = EvidenceEngine()
    out = OUT / f"sonya_reports_{time.strftime('%Y%m%d-%H%M%S')}.pdf"
    work = Path(tempfile.mkdtemp(prefix="sonya_pdf_", dir=ROOT / "temp"))

    def cell(labels, c):
        a = labels[c]
        if a["score"] == 0:
            return "-"
        loc = a["answer"].replace(" (possible)", "").strip()
        word = "Possible" if a["score"] < 1 else "Yes"
        return word + ("" if not loc or loc.startswith("Present") else f": {loc[0].lower() + loc[1:]}")

    # ---- summary counts (reference = the site report; 'stated' = present, 'possible' not counted)
    stats = {m: Counter() for m in SOURCES[1:] + ["chex_yesno"]}
    for r in recs:
        pt = r["pt"]
        for c in E.CONDITIONS:
            ref = lab[("reference", pt)][c]["score"] >= 1
            for m in SOURCES[1:]:
                said = lab[(m, pt)][c]["score"] >= 1
                stats[m][(said, ref)] += 1
            p = rep["chexagent"][pt]["p_present"][c]
            stats["chex_yesno"][(p is not None and decide(engine, c, p) == "FOUND", ref)] += 1
    n_ref = sum(lab[("reference", r["pt"])][c]["score"] >= 1 for r in recs for c in E.CONDITIONS)

    doc = OnePage()
    W = doc.w - doc.l_margin - doc.r_margin

    def para(y, head, text, size=9):
        y = doc.title_bar(doc.l_margin, y, W, head)
        doc.set_xy(doc.l_margin, y)
        doc.font(size)
        doc.multi_cell(W, size * 0.5, text, align="L")
        return doc.get_y() + 4

    def footer():
        doc.set_xy(doc.l_margin, doc.h - 12)
        doc.font(6.8, color=GREY)
        doc.cell(W, 3.2, "Site patient data (de-identified; burned-in text masked): research team only. "
                         f"Page {doc.page_no()} of {{nb}}", align="R")

    # ---- intro page
    doc.add_page()
    doc.set_xy(doc.l_margin, 14)
    doc.font(15, True)
    doc.multi_cell(W, 7, "Four AI models on 20 patients from the clinical site: single-image reports vs the site "
                         "report", align="C")
    y = doc.get_y() + 5
    y = para(y, "What each patient's pages show", "Page 1: the frontal X-ray (corner text blacked out), CheXagent's "
             "boxes for the conditions it supports, the site radiologist's report, and a table of the 13 study "
             "conditions: what the site report and each model state. Page 2: the four models' reports in full "
             "(NV-Reason-CXR: its answer labels and the closing summary of its reasoning).")
    y = para(y, "Models (current image only; no prior images were available)",
             "Base MedGemma 1.5 (Google; the report prompt used for our NIH runs). Trained MedGemma (the team's "
             "model, vaniinfoorg/medgemma_trained e346cb15): it was trained on prior + current pairs and here sees "
             "the current image alone, which is outside its training format. CheXagent: its own six-area report, and "
             "separately its yes/no score for each condition ('Is there X?'; 'Supported' = at or above the Evidence "
             "Engine v1.0 cut-off). NV-Reason-CXR-3B (NVIDIA). All greedy (deterministic) decoding. Each report, and "
             "the site report, was read for the 13 conditions by the same local reader used in the NIH studies.")
    rows = [(NAMES[m] if m != "chex_yesno" else "CheXagent yes/no score (Supported)",
             stats[m][(True, True)], stats[m][(True, False)]) for m in SOURCES[1:] + ["chex_yesno"]]
    text = (f"The site reports state {n_ref} of the 20 x 13 = 260 patient-conditions present. For each model: how "
            f"many of those it also states ('possible' not counted), and how many conditions it states that the site "
            f"report does not. " + "; ".join(f"{n}: {a} of {n_ref} agreed, {b} extra" for n, a, b in rows) + ".")
    y = para(y, "Over the 20 patients (counts, not accuracy)", text)
    y = para(y, "Limits: what this cannot show",
             "Twenty patients, chosen by the site, not a random sample; no statistics are meaningful at this size. The "
             "site report is one radiologist's reading: a condition it does not mention is not proven absent, and an "
             "'extra' condition is not proven wrong. Five patients are infants or neonates and two have no frontal "
             "view; none of the models was built for these, and the trained MedGemma reads without the prior image "
             "it expects. The reader can misread a report. Not pre-registered; not reviewed by a radiologist. "
             "Patient pages are flagged where a case is outside the models' design.")
    footer()

    # ---- patient pages
    for r in recs:
        pt = r["pt"]
        ch = rep["chexagent"][pt]
        conds = [c for c in E.CONDITIONS if any(lab[(s, pt)][c]["score"] > 0 for s in SOURCES)
                 or c in ch["found"]]
        doc.add_page()
        doc.set_xy(doc.l_margin, 9)
        doc.font(15, True)
        doc.cell(W, 7, f"Patient {pt}", align="C", new_x="LMARGIN", new_y="NEXT")
        doc.font(8, color=GREY)
        doc.cell(W, 4, f"Image {r['image']} (frontal used)" + (f"  ·  CAUTION: {r['flag']}" if r["flag"] else ""),
                 align="C")
        top, box_h, gap = 22, 78, 4
        imgs = [("X-ray (corner text masked)", r["masked"])]
        if ch.get("annotated"):
            imgs.append(("CheXagent boxes (supported conditions)", C.shrink(ch["annotated"], work)))
        bw = (W - gap) / 2
        for i, (cap, path) in enumerate(imgs):
            doc.image_box(path, doc.l_margin + i * (bw + gap), top, bw, box_h, cap)
        y = top + box_h + 7
        y = doc.title_bar(doc.l_margin, y, W, "Site radiologist's report (reference)")
        secs = [("", line) for line in re.sub(r"[ \t]+", " ", r["reference"]).splitlines() if line.strip()]
        y = C.draw_sections(doc, doc.l_margin, y, W, 62, secs, sizes=(7.5, 7, 6.5, 6, 5.5, 5)) + 3
        y = doc.title_bar(doc.l_margin, y, W, "What each source states (13 study conditions)")
        cols = [("Condition", 0.16), ("Site report", 0.15), ("Base MedGemma", 0.14), ("Trained MedGemma", 0.14),
                ("CheXagent report", 0.14), ("CheXagent score", 0.12), ("NV-Reason-CXR", 0.15)]
        table = []
        for c in conds:
            p = ch["p_present"][c]
            st = LP.STATUS[decide(engine, c, p)] if p is not None else "not scored"
            table.append([c.capitalize(), cell(lab[("reference", pt)], c), cell(lab[("base", pt)], c),
                          cell(lab[("trained", pt)], c), cell(lab[("chexagent", pt)], c),
                          f"{st} ({p:.2f})" if p is not None else st, cell(lab[("nvreason", pt)], c)])
        if not table:
            table = [["No study condition stated by any source", "", "", "", "", "", ""]]
        size, lh, pad = 7, 3.1, 1.1
        widths = [W * f for _, f in cols]

        def height(cells, bold=False):
            doc.font(size, bold)
            return pad * 2 + lh * max(len(doc.multi_cell(w - 2 * pad, lh, t or " ", dry_run=True, output="LINES"))
                                      for t, w in zip(cells, widths))
        doc.set_draw_color(200, 204, 212)
        for n, cells in enumerate([[h for h, _ in cols]] + table):
            h, cx = height(cells, n == 0), doc.l_margin
            if y + h > doc.h - 22:
                doc.set_xy(doc.l_margin, y)
                doc.font(7, color=GREY)
                doc.cell(W, 4, "(table continues on the next page)")
                footer()
                doc.add_page()
                y = 14
            for k, (t, w) in enumerate(zip(cells, widths)):
                if n == 0:
                    doc.set_fill_color(236, 239, 244)
                doc.rect(cx, y, w, h, style="DF" if n == 0 else "D")
                if n == 0:
                    doc.font(size, True)
                elif k == 1:
                    doc.font(size, t != "-", GREY if t == "-" else (20, 20, 20))
                elif k == 5 and t.split(" (")[0] in C.STATUS_STYLE:
                    doc.font(size, True, C.STATUS_STYLE[t.split(" (")[0]])
                else:
                    doc.font(size, t.startswith("Yes"), GREY if t == "-" else (20, 20, 20))
                doc.set_xy(cx + pad, y + pad)
                doc.multi_cell(w - 2 * pad, lh, t, align="L")
                cx += w
            y += h
        doc.set_xy(doc.l_margin, y + 1.5)
        doc.font(6.5, color=GREY)
        doc.multi_cell(W, 2.9, "Yes = the source states the condition (location as written); Possible = hedged; "
                               "- = not stated as present (absent or not mentioned). CheXagent score = its yes/no "
                               "answer on this image: Supported / Indeterminate / Requires confirmation by the Evidence "
                               "Engine v1.0 cut-offs (provisional for seven conditions).", align="L")
        footer()

        # page 2: the reports
        doc.add_page()
        doc.set_xy(doc.l_margin, 9)
        doc.font(13, True)
        doc.cell(W, 6, f"Patient {pt}: the four models' reports (current image only)", align="C")
        y = 18
        nv = rep["nvreason"][pt]
        blocks = [("Base MedGemma 1.5", C.sections(rep["base"][pt]["report"].splitlines())),
                  ("Trained MedGemma (without its prior image)", C.sections(rep["trained"][pt]["report"].splitlines())),
                  ("CheXagent (six-area report)", [("", t) for t in ch["areas"]]),
                  ("NV-Reason-CXR-3B", [("Answer labels:", nv["answer"] or "(none)"),
                                        ("Closing summary of its reasoning:", nv["summary"])])]
        room = (doc.h - 22 - y) / len(blocks) - 8
        for head, secs in blocks:
            y = doc.title_bar(doc.l_margin, y, W, head)
            y = C.draw_sections(doc, doc.l_margin, y, W, room, secs, sizes=(8, 7.5, 7, 6.5, 6, 5.5, 5)) + 3
        footer()
        print(f"pt{pt}: {len(conds)} condition rows", flush=True)
    out.parent.mkdir(parents=True, exist_ok=True)
    doc.output(str(out))
    print(f"-> {out}")
    for n, a, b in rows:
        print(f"  {n}: agreed {a}/{n_ref}, extra {b}")


if __name__ == "__main__":
    {"prepare": prepare, "base": base, "trained": trained, "nvreason": nvreason, "chexagent": chexagent,
     "read": read, "pdf": pdf}[sys.argv[1]]()
