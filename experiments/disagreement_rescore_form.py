"""Re-score forms for one condition: the 19-case comparisons where Dr. Franco and Dr. Siddharth gave different verdicts
(team rule: 3-5 = correct, 1-2 = incorrect) on 'MedGemma finding' or 'CheXagent evidence'.

One fillable PDF per radiologist. Each page shows what the original 19-case form showed (prior and current X-ray,
the CheXagent box where one was shown, the ground-truth and generated reports, the model outputs that were scored),
both radiologists' previous scores (19-case form, and the same finding on Form A / Form B if scored there), and a new
condition-specific panel:
  cardiomegaly  heart outline + CTR lines from PSPNet segmentation (automated, provisional), plus breath depth: the
                radiologist's posterior rib count and an unvalidated lung height / width ratio (NIH no-finding range)
  pneumothorax  contrast-enhanced (CLAHE) crops of BOTH lung apices of the current X-ray (image processing only, no
                model; both sides always shown, never chosen from the reported side)
  pleural effusion  Grad-CAM heat map of the torchxrayvision DenseNet 'Effusion' class on the current X-ray (side-free).
                It FAILED our pointing-game check (NIH effusion: 16% of peaks in the radiologist box vs 13% by chance,
                experiments/results/anatomical_measurements_nih_*.json), so every page carries a red warning; shown
                at the user's request to ask the radiologists whether it helps.
Report sentences about the condition are highlighted (keyword rule; yellow = indicates it, blue = mentioned as absent).

Nothing is modified: scores, comments, model outputs, boxes, reports, earlier PDFs. New time-stamped files in logs/
(MIMIC-CXR content, PhysioNet DUA).

    .venv/Scripts/python.exe experiments/disagreement_rescore_form.py cardiomegaly
    .venv/Scripts/python.exe experiments/disagreement_rescore_form.py pneumothorax
    .venv/Scripts/python.exe experiments/disagreement_rescore_form.py "pleural effusion"
"""

import copy
import json
import re
import sys
import textwrap
import time
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT), str(HERE)]
import anatomical_measurements as A  # noqa: E402
import condition_aware_grounding as G  # noqa: E402
import focused_conditions_report as FC  # noqa: E402

LOGS = ROOT / "logs"
FORM19_PDF = LOGS / "radiologist_requested_plus_edv_scoring_form_v26.pdf"  # the 19-case form the doctors scored
CORRECT_MIN = 3  # team rule: 3, 4, 5 = correct; 1, 2 = incorrect
DOCTORS = {"Dr Franco": "Dr. Franco", "Dr Siddarth": "Dr. Siddharth"}
FORM_NAME = {"A": "Form A", "B": "Form B", "C": "Form C", "MIMIC-19": "19-case form"}
COLS = [("medgemma", "MedGemma finding"), ("chexagent", "CheXagent evidence"),
        ("change", "MedGemma change (vs prior)"), ("grounding", "CheXagent grounding (box)")]
SCORE_OPTS = ["", "5 - completely correct", "4 - mostly correct", "3 - partially correct", "2 - mostly incorrect",
              "1 - completely incorrect", "N/A (not applicable / cannot assess)"]
CHANGED_OPTS = ["", "Yes - it changed my score", "No - same scores", "Not sure"]
RIB_Q = "Number of posterior ribs visible above the right hemidiaphragm (current X-ray)"
RIB_OPTS = ["", "7 or fewer", "8", "9", "10", "11 or more", "Cannot assess"]
HL = {"pos": "#ffe14d", "mention": "#cfe3ff"}

CONFIG = {
    "cardiomegaly": dict(
        title="Cardiomegaly",
        term=r"\b(heart|cardiac|cardiomediastinal|cardiomegaly|cardiopericardial)\b",
        positive=r"(cardiomegaly|enlarg|prominen|increased in size)",
        negated=r"\b(no|not|normal|without|top[- ]normal|upper limits of normal)\b",
        legend=("indicates cardiomegaly", "heart size mentioned, not enlarged"),
        wording="heart-size wording", no_wording="no sentence about heart size",
        panel="ctr", panel_title="NEW: Heart outline + CTR lines (PSPNet segmentation), current X-ray",
        section="About the new heart outline + CTR panel",
        questions=[("Is the automated heart outline and CTR measurement accurate on this image?",
                    ["", "Accurate", "Partly accurate", "Not accurate", "Cannot judge"], "outline"),
                   ("Did the heart outline + CTR panel change any of your scores?", CHANGED_OPTS, "panel_changed")],
        ribs=True,
        intro_panel=[
            "ONE NEW PANEL: the heart outline and cardiothoracic ratio (CTR) lines from automated segmentation "
            "(PSPNet) on the current X-ray.",
            "About the heart outline + CTR panel (please read):",
            "  - It is automated and was not checked by a radiologist. Each page asks whether it is accurate.",
            "  - Magenta = heart outline; yellow = heart width either side of the midline (dashed); cyan = widest "
            "inner thoracic width. CTR = (yellow right + yellow left) / cyan.",
            "  - On AP films the heart appears larger, so the conventional PA cut-off of 0.50 does not apply. The "
            "projection and any rotation are stated on each page.",
            "  - A rotated film shifts the midline and distorts the CTR.",
            "",
            "Breath depth: a shallow breath makes the heart look larger. Each page asks you to count the posterior "
            "ribs visible above the right hemidiaphragm (about 9-10 = adequate inspiration) and shows an automated "
            "lung height / width ratio from the lung outline. That ratio is NOT validated; a reference range from "
            "NIH X-rays with no findings is given for context only."],
        footer="Red = CheXagent box (model-generated candidate location); blue = lung outline, magenta = heart "
               "outline, yellow/cyan = CTR lines (automated segmentation)."),
    "pneumothorax": dict(
        title="Pneumothorax",
        term=r"(pneumothora\w*|pleural air|\bair or fluid collection|apical lucency|pleural line)",
        positive=r"(pneumothora\w*|pleural air|\bair or fluid collection|apical lucency|pleural line)",
        # negation must apply to the pneumothorax itself ("no ... pneumothorax", "pneumothorax ... resolved"), so
        # "could represent medial pneumothorax, not significantly changed" stays positive (hedged)
        negated=r"(\bno\b|\bwithout\b|\bnegative for\b)[^.]{0,45}(pneumothora|pleural air|air or fluid)"
                r"|(pneumothora\w*)[^.]{0,30}\b(resolved|no longer)",
        legend=("indicates pneumothorax (incl. possible)", "pneumothorax mentioned as absent"),
        wording="pneumothorax wording", no_wording="no sentence about pneumothorax",
        panel="apices", panel_title="NEW: Both lung apices, contrast-enhanced (CLAHE), current X-ray",
        section="About the new enhanced apex view",
        questions=[("Does the enhanced apex view help you decide whether a pneumothorax is present?",
                    ["", "Yes - helpful", "Somewhat", "No", "Cannot judge"], "panel_helpful"),
                   ("Did the enhanced apex view change any of your scores?", CHANGED_OPTS, "panel_changed")],
        ribs=False,
        intro_panel=[
            "ONE NEW PANEL: both lung apices of the current X-ray, magnified and contrast-enhanced (CLAHE), where a "
            "pleural line is usually looked for.",
            "About the enhanced apex view (please read):",
            "  - It is image processing only (no AI model, no measurement). Both apices are always shown; the view is "
            "not chosen from the side MedGemma reported.",
            "  - Contrast enhancement can exaggerate edges and skin folds; please judge on the original images too.",
            "  - The images in this PDF are embedded at full resolution: zoom in to see more detail."],
        footer="Red = CheXagent box (model-generated candidate location). Enhanced apex view = contrast enhancement "
               "only (CLAHE), no model."),
    "pleural effusion": dict(
        title="Pleural effusion",
        term=r"(effusion|pleural fluid|layering fluid|fluid collection|costophrenic|blunting)",
        positive=r"(effusion|pleural fluid|layering fluid|fluid collection|blunting)",
        # "no significant change in ... effusions" = effusions present (unchanged), not a negation;
        # "clear of ... effusion" / "free of" = negation
        negated=r"(\bno\b(?!\s+(significant\s+|interval\s+|appreciable\s+)?change)|\bwithout\b|\bnegative for\b"
                r"|\bclear of\b|\bfree of\b)[^.]{0,45}(effusion|fluid|blunting)"
                r"|(effusion\w*)[^.]{0,30}\b(resolved|no longer)",
        legend=("indicates pleural effusion", "effusion mentioned as absent"),
        wording="effusion wording", no_wording="no sentence about pleural effusion",
        panel="gradcam", panel_color="#b00020",
        panel_title="NEW: Grad-CAM heat map ('Effusion'), current X-ray - FAILED validation, exploratory",
        section="About the new Grad-CAM heat map",
        questions=[("Does the Grad-CAM heat map point to the pleural effusion?",
                    ["", "Yes - on the effusion", "Partly", "No - it points elsewhere",
                     "No effusion to point to", "Cannot judge"], "panel_points"),
                   ("Did the Grad-CAM heat map change any of your scores?", CHANGED_OPTS, "panel_changed")],
        ribs=False,
        intro_panel=[
            "ONE NEW PANEL: a Grad-CAM heat map from an image classifier (torchxrayvision DenseNet, its 'Effusion' "
            "output) on the current X-ray.",
            "About the Grad-CAM heat map (please read):",
            "  - WARNING: it FAILED our validation. On 150 NIH X-rays with radiologist-marked effusions, its hottest "
            "point fell inside the marked region 16% of the time, versus 13% for a random point in the lung: no "
            "better than chance.",
            "  - It shows which image regions most raised the classifier's 'Effusion' score, not where fluid is, and "
            "not whether an effusion is present. It is shown only to ask whether you find it useful.",
            "  - Brighter = stronger contribution; the cyan cross marks the hottest point. It is computed for the "
            "whole image, not steered by the side MedGemma reported."],
        footer="Red = CheXagent box (model-generated candidate location). Heat map = Grad-CAM of an image classifier "
               "('Effusion'); FAILED validation, exploratory only."),
}


def lung_height_reference():
    """Lung height / thoracic width on NIH X-rays with no findings (same segmentation): median and middle half, per
    view. Context only; the measure is not validated for breath depth."""
    import statistics as st
    d = json.loads(sorted((HERE / "results").glob("anatomical_measurements_nih_*.json"))[-1].read_text(encoding="utf-8"))
    out = {}
    for v in ("PA", "AP"):
        x = sorted(r["val"]["lung_height"] for r in d["rows"] if r["view"] == v and r["group"] == "No Finding"
                   and "lung_height" in r["val"] and r["qc"]["base_R"] and r["qc"]["base_L"])
        out[v] = (st.median(x), x[len(x) // 4], x[3 * len(x) // 4], len(x))
    return out


def selected_cases(entries, cond):
    """19-case titles where both radiologists scored the condition and their verdicts differ (3-5 correct)."""
    by = {}
    for e in entries:
        if e["condition"] == cond and e["form"] == "MIMIC-19":
            by.setdefault(e["title19"], {})[e["doctor"]] = e
    out = []
    for t, d in by.items():
        if len(d) < 2:
            continue
        f, s = d["Dr Franco"]["scores"], d["Dr Siddarth"]["scores"]
        diff = [k for k in ("medgemma", "chexagent") if f[k] is not None and s[k] is not None
                and (f[k] >= CORRECT_MIN) != (s[k] >= CORRECT_MIN)]
        if diff:
            out.append((t, diff))
    return sorted(out, key=lambda x: int(x[0].split()[1]))


def report_texts(v26, titles):
    """Ground-truth and generated report text exactly as printed on the 19-case form page the doctors scored."""
    from pypdf import PdfReader
    r = PdfReader(str(FORM19_PDF))
    out = {}
    for t in titles:
        x = r.pages[v26[t]["page"] - 1].extract_text()
        assert x.lstrip().startswith(t), (t, x[:40])
        g, gen, fc = x.index("Ground Truth Report"), x.index("Generated Report"), x.index("Finding Comparison")
        out[t] = {"truth_text": x[g + len("Ground Truth Report"):gen], "generated_text":
                  x[gen + len("Generated Report"):fc]}
    return out


def classify(sentence, cfg):
    """'pos' = the sentence indicates the condition; 'mention' = it mentions it as absent / normal; None = no wording
    about it. Keyword rule, checked by eye on the selected reports."""
    if not re.search(cfg["term"], sentence, re.I):
        return None
    if re.search(cfg["positive"], sentence, re.I) and not re.search(cfg["negated"], sentence, re.I):
        return "pos"
    return "mention"


def is_header(st, para):
    return st.isupper() and st.endswith(":") or st.endswith(":") and len(st) < 60 and not para


def flow_marked(text, width, cfg):
    """Report text re-flowed (original line breaks are PDF wrapping); every line is a list of (text, kind) pieces."""
    blocks, para = [], []
    for line in text.splitlines():
        st = line.strip()
        if not st:
            continue
        if is_header(st, para):
            if para:
                blocks.append(("para", " ".join(para)))
                para = []
            blocks.append(("head", st))
        else:
            para.append(st)
    if para:
        blocks.append(("para", " ".join(para)))
    out = []
    for kind, txt in blocks:
        if kind == "head":
            out.append([(txt, classify(txt, cfg))])
            continue
        spans = [(m.start(), m.end(), classify(m.group(), cfg)) for m in re.finditer(r"[^.]+\.?", txt)]
        lines, cur = [], None
        for m in re.finditer(r"\S+", txt):  # greedy wrap with character offsets
            if cur is None:
                cur = [m.start(), m.end()]
            elif m.end() - cur[0] > width:
                lines.append(cur)
                cur = [m.start(), m.end()]
            else:
                cur[1] = m.end()
        if cur:
            lines.append(cur)
        for a, b in lines:
            pieces = []
            for sa, sb, k in spans:
                lo, hi = max(a, sa), min(b, sb)
                if lo < hi:
                    seg = txt[lo:hi]
                    if pieces and pieces[-1][1] == k:
                        pieces[-1] = (pieces[-1][0] + seg, k)
                    else:
                        pieces.append((seg, k))
            for j in range(len(pieces) - 1):  # trailing space of a highlighted piece goes to the next piece
                txt_, k_ = pieces[j]
                tail = txt_[len(txt_.rstrip()):]
                if tail and k_:
                    pieces[j] = (txt_.rstrip(), k_)
                    pieces[j + 1] = (tail + pieces[j + 1][0], pieces[j + 1][1])
            for j in range(1, len(pieces)):  # leading space belongs to the previous piece (highlight starts at a letter)
                txt_, k_ = pieces[j]
                lead = txt_[:len(txt_) - len(txt_.lstrip())]
                if lead and k_:
                    pieces[j - 1] = (pieces[j - 1][0] + lead, pieces[j - 1][1])
                    pieces[j] = (txt_.lstrip(), k_)
            out.append(pieces)
    return out


def condition_sentences(text, cfg):
    flat = " ".join(x.strip() for x in text.splitlines() if x.strip())
    return [(m.group().strip(), classify(m.group(), cfg)) for m in re.finditer(r"[^.:]+\.", flat)
            if classify(m.group(), cfg)]


def draw_marked(fig, x, y, lines, fontsize, max_lines):
    """Draw marked lines from the top (figure coordinates); highlighted pieces get a coloured background. Each piece is
    anchored to the right edge of the previous one, so positions are resolved by the renderer that draws the PDF."""
    from matplotlib.text import Annotation
    lh = fontsize * 1.32 / 72 / fig.get_figheight()
    for i, pieces in enumerate(lines[:max_lines]):
        yy = y - (i + 1) * lh
        prev = None
        for txt, k in pieces:
            kw = dict(fontsize=fontsize, va="bottom", ha="left",
                      bbox=dict(boxstyle="square,pad=0.08", fc=HL[k], ec="none") if k in HL else None)
            if prev is None:
                prev = fig.text(x, yy, txt, **kw)
            else:
                prev = fig.add_artist(Annotation(txt, xy=(1, 0), xycoords=prev, **kw))
    return y - min(len(lines), max_lines) * lh


def apex_view(img, R):
    """CLAHE-enhanced crops of both lung apices from the full-resolution current image (both sides, always).
    Region: lung top to 45% of lung height, split at the spine midline; falls back to the upper half / image centre
    when segmentation is unavailable. Returns (array, split column, note)."""
    from skimage import exposure
    big = np.asarray(img, dtype=float) / 255.0
    h, w = big.shape
    sy, sx = h / R["geo"]["lungs"].shape[0], w / R["geo"]["lungs"].shape[1]
    lungs = R["geo"]["lungs"]
    if R["qc"]["lungs"] and lungs.any():
        rows, cols = np.where(lungs)
        y0, y1 = rows.min(), rows.min() + 0.45 * (rows.max() - rows.min())
        x0, x1 = cols.min(), cols.max()
        mid = R["geo"].get("mid", (x0 + x1) / 2)
        pad = 0.06 * (x1 - x0)
        y0, y1 = max(0, (y0 - pad) * sy), min(h, (y1 + pad) * sy)
        x0, x1, mid = max(0, (x0 - pad) * sx), min(w, (x1 + pad) * sx), mid * sx
        note = "Region: top of the lungs to 45% of lung height (from the lung outline), split at the spine midline."
    else:
        y0, y1, x0, x1, mid = 0, h / 2, 0, w, w / 2
        note = "Lung outline not available: upper half of the image, split at the image centre."
    y0, y1, x0, x1, mid = (int(v) for v in (y0, y1, x0, x1, mid))
    enh = exposure.equalize_adapthist(big[y0:y1, x0:x1], clip_limit=0.02)
    split = mid - x0
    right_apex, left_apex = enh[:, :split], enh[:, split:]  # image left = patient's right
    wmax = max(right_apex.shape[1], left_apex.shape[1])
    padw = lambda a: np.hstack([a, np.zeros((a.shape[0], wmax - a.shape[1]))])  # noqa: E731
    gaph = max(6, enh.shape[0] // 40)
    out = np.vstack([padw(right_apex), np.ones((gaph, wmax)), padw(left_apex)])
    return out, right_apex.shape[0], gaph, note


def add_fields(path, fields):
    """Fillable fields (choice lists with per-field options, multi-line text boxes)."""
    from pypdf import PdfWriter
    from pypdf.generic import (ArrayObject, BooleanObject, DictionaryObject, FloatObject, NameObject, NumberObject,
                               TextStringObject)
    w = PdfWriter(clone_from=str(path))
    mm = 72 / 25.4
    font = w._add_object(DictionaryObject({NameObject("/Type"): NameObject("/Font"),
                                           NameObject("/Subtype"): NameObject("/Type1"),
                                           NameObject("/BaseFont"): NameObject("/Helvetica"),
                                           NameObject("/Encoding"): NameObject("/WinAnsiEncoding")}))
    allf = ArrayObject()
    for f in fields:
        page = w.pages[f["page"] - 1]
        ph = float(page.mediabox.height)
        x, y, wd, ht = f["rect"]
        d = DictionaryObject({
            NameObject("/Type"): NameObject("/Annot"), NameObject("/Subtype"): NameObject("/Widget"),
            NameObject("/T"): TextStringObject(f["name"]), NameObject("/TU"): TextStringObject(f["tooltip"]),
            NameObject("/Rect"): ArrayObject([FloatObject(v) for v in (x * mm, ph - (y + ht) * mm, (x + wd) * mm,
                                                                        ph - y * mm)]),
            NameObject("/F"): NumberObject(4), NameObject("/P"): page.indirect_reference,
            NameObject("/V"): TextStringObject(""), NameObject("/DA"): TextStringObject("/Helv 8 Tf 0 g"),
            NameObject("/MK"): DictionaryObject({
                NameObject("/BG"): ArrayObject([FloatObject(v) for v in (0.93, 0.96, 1.0)]),
                NameObject("/BC"): ArrayObject([FloatObject(v) for v in (0.47, 0.55, 0.69)])})})
        if f["kind"] == "choice":
            d[NameObject("/FT")] = NameObject("/Ch")
            d[NameObject("/Ff")] = NumberObject(1 << 17)
            d[NameObject("/Opt")] = ArrayObject([TextStringObject(o) for o in f["options"]])
        else:
            d[NameObject("/FT")] = NameObject("/Tx")
            d[NameObject("/Ff")] = NumberObject(1 << 12)
        ref = w._add_object(d)
        if "/Annots" not in page:
            page[NameObject("/Annots")] = ArrayObject()
        page["/Annots"].append(ref)
        allf.append(ref)
    w._root_object[NameObject("/AcroForm")] = DictionaryObject({
        NameObject("/Fields"): allf, NameObject("/NeedAppearances"): BooleanObject(True),
        NameObject("/DA"): TextStringObject("/Helv 8 Tf 0 g"),
        NameObject("/DR"): DictionaryObject({NameObject("/Font"): DictionaryObject({NameObject("/Helv"): font})})})
    with open(path, "wb") as fh:
        w.write(fh)


def main(cond):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    from matplotlib.patches import Rectangle
    plt.rcParams["image.interpolation"] = "none"  # embed X-rays at full resolution so the PDF can be zoomed

    cfg = CONFIG[cond]
    title = cfg["title"]
    if cond not in FC.CONDS:
        FC.CONDS = FC.CONDS + (cond,)
    entries, _, v26, _, _ = FC.restore()
    cases = selected_cases(entries, cond)
    print("selected:", cases)
    texts = report_texts(v26, [t for t, _ in cases])
    N = json.loads(sorted((HERE / "results").glob("anatomical_measurements_nih_*.json"))[-1].read_text(encoding="utf-8"))
    rot_limit = N["rot_limit"]
    LH_REF = lung_height_reference() if cfg["ribs"] else None
    vis = {}
    for t, _ in cases:
        e0 = next(e for e in entries if e.get("title19") == t and e["condition"] == cond)
        ims, full = {}, {}
        for w in ("prior", "current"):
            im = Image.open(e0[w]).convert("L")
            full[w] = np.array(im)
            im.thumbnail((1024, 1024))
            ims[w] = np.array(im)
        R = A.measure(A.segment_all(ims["current"]), rot_limit)
        vis[t] = (e0, ims, R, full)

    stamp = time.strftime("%Y%m%d-%H%M%S")
    W_IN, H_IN = 11.7, 8.3
    mm = lambda fx, fy, fw, fh: (fx * W_IN * 25.4, (1 - fy - fh) * H_IN * 25.4, fw * W_IN * 25.4, fh * H_IN * 25.4)  # noqa: E731
    wrap = lambda s, n: "\n".join(textwrap.wrap(" ".join(str(s).split()), n))  # noqa: E731
    hl_log = {}
    for doc, dname in DOCTORS.items():
        other = next(d for d in DOCTORS if d != doc)
        other_name = DOCTORS[other]
        out = LOGS / f"{cond.replace(' ', '_')}_rescore_both_scores_{dname.replace('Dr. ', 'Dr')}_{stamp}.pdf"
        fields, fmap, pno = [], [], 0
        with PdfPages(out) as pdf:
            # ---------------- instructions
            fig = plt.figure(figsize=(W_IN, H_IN))
            pno += 1
            fig.text(0.05, 0.93, f"{title} re-review - {dname}", fontsize=17, weight="bold", va="top")
            intro = [
                f"Thank you for scoring the 19-case form. We would like you to look again at {len(cases)} "
                f"{title.lower()} finding{'s' if len(cases) != 1 else ''} from that form.",
                "",
                "Each page shows the same material as the original form (prior and current X-ray, the CheXagent box "
                "where one was shown, the ground-truth and generated reports, and the MedGemma / CheXagent outputs "
                "you scored), plus " + cfg["intro_panel"][0],
                "",
                f"On these findings you and {other_name} gave different verdicts earlier (one scored 3-5, the other "
                "1-2). Both radiologists' previous scores are shown on each page. Please look again and give your own "
                "score using the same 1-5 scale; you may keep your earlier score or change it.",
                "",
                "Scale: 5 completely correct, 4 mostly correct, 3 partially correct, 2 mostly incorrect, 1 completely "
                "incorrect; N/A = not applicable or cannot be assessed.",
                "",
                *cfg["intro_panel"][1:],
                "",
                f"Report highlighting (automatic): yellow = {cfg['legend'][0]}; blue = {cfg['legend'][1]}.",
                "",
                "Agree: the automated image check supports the finding (score at or above the support cut-off, a "
                "likelihood ratio of at least 5, and it locates the finding on the reported side).",
                "Not agree: the evidence is too weak (below the support cut-off), leans against it, places it on the "
                "opposite side, or could not locate it.",
                "",
                "Fill in the blue boxes and save the PDF (Adobe Acrobat Reader or a browser).",
                "",
                "Contains MIMIC-CXR images and reports (PhysioNet credentialed data use agreement): do not distribute.",
            ]
            fig.text(0.05, 0.86, "\n".join(sum((textwrap.wrap(s, 138) or [""] for s in intro), [])), fontsize=10,
                     va="top", linespacing=1.5)
            pdf.savefig(fig)
            plt.close(fig)
            # ---------------- one page per case
            for t, _ in cases:
                e0, ims, R, full = vis[t]
                pick = lambda d_: sorted([e for e in entries if e["doctor"] == d_ and e["condition"] == cond  # noqa: E731
                                          and e.get("title19") == t], key=lambda e: e["form"] != "MIMIC-19")
                mine, theirs = pick(doc), pick(other)
                e19 = mine[0]
                assert e19["form"] == "MIMIC-19"
                rec = v26[t]
                fig = plt.figure(figsize=(W_IN, H_IN))
                pno += 1
                fig.text(0.015, 0.985, f"{t}  -  {title}", fontsize=14, weight="bold", va="top")
                proj = e0["projection"] or "not recorded"
                fig.text(0.015, 0.952, f"MIMIC-CXR; projection: {proj}", fontsize=7.5, va="top")
                # images: prior, current, [CheXagent box], new panel (left 60% of the page)
                vp = next((p for p in rec["visual_proof"] if p["finding"] == cond and p.get("boxes")), None)
                show_box = e19["row_type"] == "MedGemma stated" and vp is not None
                panels = [("prior", "Prior"), ("current", "Current")] + ([("box", "")] if show_box else []) + \
                    [("new", "")]
                gap = 0.008
                pw = (0.585 - gap * (len(panels) - 1)) / len(panels)
                for j, (kind, lab) in enumerate(panels):
                    xa = 0.015 + j * (pw + gap)
                    ax = fig.add_axes([xa, 0.5, pw, 0.4])
                    ax.axis("off")
                    if kind in ("prior", "current"):
                        ax.imshow(ims[kind], cmap="gray")
                        ax.set_title(lab, fontsize=8, loc="left")
                    elif kind == "box":
                        ax.imshow(ims["current"], cmap="gray")
                        for b in vp["boxes"]:
                            x1, y1, x2, y2 = G.box_px(b["box_normalized"], ims["current"].shape)
                            ax.add_patch(Rectangle((x1, y1), x2 - x1, y2 - y1, fill=False, ec="red", lw=1.5))
                        ax.set_title(wrap("Visual proof: CheXagent box (as on the original form)", 34), fontsize=7,
                                     loc="left")
                    else:
                        x_new = xa
                        if cfg["panel"] == "ctr":
                            Rd = copy.deepcopy(R)
                            Rd["qc"]["midline"] = True  # draw even when rotation is flagged (warning printed below)
                            A.draw_anatomy(ax, ims["current"], Rd, ("ctr",))
                        elif cfg["panel"] == "gradcam":
                            cam = A.gradcam(ims["current"], ("Effusion",))["Effusion"]
                            ax.imshow(ims["current"], cmap="gray")
                            ax.imshow(np.ma.masked_where(cam < 0.2, cam), cmap="inferno", alpha=0.5, vmin=0, vmax=1)
                            py, px = np.unravel_index(int(np.argmax(cam)), cam.shape)
                            ax.plot(px, py, marker="+", ms=12, mew=2, color="cyan")
                            ax.axis("off")
                            cam_peak = (int(px), int(py))
                        else:
                            av, split, gapw, region_note = apex_view(full["current"], R)
                            ax.imshow(av, cmap="gray", vmin=0, vmax=1)
                            ax.axis("off")
                            ax.text(4, 4, "patient's RIGHT apex (image left)", fontsize=5.8, va="top",
                                    color="yellow", weight="bold")
                            ax.text(4, split + gapw + 4, "patient's LEFT apex (image right)", fontsize=5.8,
                                    va="top", color="yellow", weight="bold")
                        ax.set_title(wrap(cfg["panel_title"], 34 if show_box else 40), fontsize=7, loc="left",
                                     color=cfg.get("panel_color", "#1f4e9c"), weight="bold")
                # note under the new panel
                if cfg["panel"] == "ctr":
                    ctr = R["val"].get("ctr")
                    rot = R["why"].get("midline") or "no rotation flagged"
                    note = [f"CTR {ctr:.2f} (automated, provisional; outline not reviewed by a radiologist)." if ctr
                            else "CTR could not be measured.",
                            "AP film: the heart appears larger; the 0.50 PA cut-off does not apply." if proj == "AP"
                            else "Projection not recorded: judge whether PA or AP before using the 0.50 PA cut-off."
                            if proj == "not recorded" else "PA film: conventional reference 0.50.",
                            f"Rotation check: {rot}" + (" - CTR less reliable." if "rotated" in rot else ".")]
                elif cfg["panel"] == "gradcam":
                    note = ["FAILED VALIDATION - exploratory: on NIH effusions its hottest point was in the marked "
                            "region 16% of the time vs 13% by chance.",
                            "Shows what raised the classifier's 'Effusion' score, not where fluid is. Cyan cross = "
                            "hottest point."]
                else:
                    note = ["Contrast enhancement only (CLAHE); no model, no measurement. Both apices always shown, "
                            "stacked: patient's right on top, left below.", region_note, "Zoom in: full resolution."]
                fig.text(x_new, 0.49, "\n".join(sum((textwrap.wrap(n_, int(pw * 235)) for n_ in note), [])),
                         fontsize=6.6, va="top", color=cfg.get("panel_color", "#1f4e9c"))
                # reports, bottom-left
                tx = texts[t]
                fig.text(0.015, 0.405, "GROUND TRUTH REPORT", fontsize=6.6, weight="bold", va="top")
                from matplotlib.text import Annotation
                k1 = fig.text(0.13, 0.405, f"  yellow = {cfg['legend'][0]}  ", fontsize=6, va="top",
                              bbox=dict(boxstyle="square,pad=0.15", fc=HL["pos"], ec="none"))
                fig.add_artist(Annotation(f"  blue = {cfg['legend'][1]}  ", xy=(1, 1), xycoords=k1, xytext=(6, 0),
                                          textcoords="offset points", fontsize=6, va="top",
                                          bbox=dict(boxstyle="square,pad=0.15", fc=HL["mention"], ec="none")))
                fig.text(0.015, 0.385, "(automatic highlighting; please read the full report)", fontsize=5.8,
                         va="top", style="italic", color="#555555")
                gt_lines = flow_marked(tx["truth_text"], 135, cfg)
                yb = draw_marked(fig, 0.015, 0.37, gt_lines, 6.2, 18)
                gen_lines = flow_marked(tx["generated_text"], 135, cfg)
                fig.text(0.015, yb - 0.012, "GENERATED REPORT (MedGemma)", fontsize=6.6, weight="bold", va="top")
                draw_marked(fig, 0.015, yb - 0.03, gen_lines, 6.2, 16)
                hl_log[t] = {"truth": [(x_, k) for ln in gt_lines for x_, k in ln if k],
                             "generated": [(x_, k) for ln in gen_lines for x_, k in ln if k]}
                # right column: what was scored, both doctors' previous scores, the new score
                x0, xp, xo, xf, fw = 0.615, 0.735, 0.81, 0.875, 0.115
                own_c, oth_c = "#000000", "#7a3b00"
                stated = e19["row_type"] == "MedGemma stated"
                pp = e19.get("p_present")
                rv = next((r_ for r_ in rec.get("review", []) if r_["finding"] == cond), {})
                loc = e19["name"].split("CheXagent: ")[1].rstrip(")") if "CheXagent: " in e19["name"] else ""
                mg_q = " ".join(f'"{q_}"' for q_, _ in condition_sentences(tx["generated_text"], cfg)) or \
                    cfg["no_wording"]
                low = title.lower()
                what = {
                    "medgemma": (f"MedGemma reported: \"{e19['name'].split(' (')[0]}\". Its {cfg['wording']}: {mg_q}")
                    if stated else (f"MedGemma did not report {low} (shown as 'Not detected'). Its "
                                    f"{cfg['wording']}: {mg_q}"),
                    "chexagent": (f"CheXagent's check of MedGemma's {low}: {e19['chexagent_shown']} "
                                  f"(probability {pp:.2f}" + (f"; support cut-off {rv['support_from']:.2f}"
                                                               if rv.get("support_from") else "")
                                  + (f"; CheXagent located it: {rv['image_location']}; side in MedGemma's report: "
                                     f"{rv['report_side']}" if rv.get("report_side") and rv.get("image_location")
                                     else "") + ").")
                    if stated else
                    (f"CheXagent found {low} on its own, shown as '{title}' in the CheXagent column "
                     f"(probability {pp:.2f}" + (f"; location: {loc}" if loc else "") + ")."),
                    "change": f"MedGemma's change vs prior: {e19['change'] or 'not stated'}.",
                    "grounding": f"CheXagent's box for {low}: the red box in the 'Visual proof' image.",
                }
                fig.text(x0, 0.955, "What was scored, and the scores", fontsize=9.5, weight="bold", va="top")
                fig.text(x0, 0.93, wrap("Each score (1-5) rated how correct the model output below was. The model "
                                        "outputs are exactly as shown on the original form.", 82), fontsize=6.4,
                         va="top", style="italic", color="#555555")
                y = 0.895
                fig.text(xp, y, f"{dname}\nprevious", fontsize=7, weight="bold", va="top", color=own_c)
                fig.text(xo, y, f"{other_name}\nprevious", fontsize=7, weight="bold", va="top", color=oth_c)
                fig.text(xf, y, f"{dname}\nNEW score", fontsize=7, weight="bold", va="top", color="#1f4e9c")
                y -= 0.045
                fmt = lambda es, k: "\n".join(  # noqa: E731
                    f"{e['scores'][k] if e['scores'][k] is not None else 'blank'}"
                    + ("" if e["form"] == "MIMIC-19" else f" ({FORM_NAME[e['form']]})") for e in es)
                nmax = max(len(mine), len(theirs))
                qn = 0
                for k, lab in COLS:
                    if k not in e19["asked"]:
                        continue
                    qn += 1
                    lab_w = wrap(f"{qn}. {lab}", 20)
                    fig.text(x0, y, lab_w, fontsize=7.4, va="top", weight="bold")
                    fig.text(xp, y, fmt(mine, k), fontsize=7.8, va="top", weight="bold", color=own_c)
                    fig.text(xo, y, fmt(theirs, k), fontsize=7.8, va="top", weight="bold", color=oth_c)
                    name = f"p{pno:02d}_{k}"
                    fields.append({"page": pno, "kind": "choice", "options": SCORE_OPTS, "name": name,
                                   "tooltip": f"{t} {low} - {dname} new score: {lab}",
                                   "rect": mm(xf, y - 0.026, fw, 0.028)})
                    fmap.append({"field": name, "title": t, "item": k, "doctor": dname, "shown": what[k],
                                 "previous": {e["form"]: e["scores"][k] for e in mine},
                                 "other_previous": {e["form"]: e["scores"][k] for e in theirs}})
                    y -= max(0.03 + (0.016 if nmax > 1 else 0), 0.017 * (lab_w.count("\n") + 1) + 0.008)
                    d_ = wrap(what[k], 84)
                    fig.text(x0 + 0.008, y, d_, fontsize=6.5, va="top", color="#333333")
                    y -= 0.0145 * (d_.count("\n") + 1) + 0.016
                extra = [(DOCTORS[e["doctor"]], e) for e in mine[1:] + theirs[1:]]
                if extra:
                    x_ = wrap("First value = 19-case form; a value in brackets = the same finding (same model output) "
                              "scored again on another form: " + "; ".join(
                                  f"{n} {FORM_NAME[e['form']]} ({e['form_case']})" for n, e in extra) + ".", 92)
                    fig.text(x0, y, x_, fontsize=6.2, va="top", style="italic", color="#555555")
                    y -= 0.0135 * (x_.count("\n") + 1) + 0.012
                coms = [f'{DOCTORS[e["doctor"]]} ({FORM_NAME[e["form"]]}): "{e["comment"]}"' for e in mine + theirs
                        if e["comment"]]
                if coms:
                    c_ = wrap("Previous comments: " + "; ".join(coms), 92)
                    fig.text(x0, y, c_, fontsize=6.4, va="top")
                    y -= 0.0145 * (c_.count("\n") + 1) + 0.016
                y -= 0.015
                fig.text(x0, y, cfg["section"], fontsize=9, weight="bold", va="top")
                y -= 0.032
                for q, opts, key in cfg["questions"]:
                    q_w = wrap(q, 40)
                    fig.text(x0, y, q_w, fontsize=7.2, va="top")
                    name = f"p{pno:02d}_{key}"
                    fields.append({"page": pno, "kind": "choice", "options": opts, "name": name,
                                   "tooltip": f"{t} {low} - {q}", "rect": mm(xf, y - 0.026, fw, 0.028)})
                    fmap.append({"field": name, "title": t, "item": key, "doctor": dname})
                    y -= max(0.045, 0.016 * (q_w.count("\n") + 1) + 0.014)
                if cfg["ribs"]:
                    # breath depth: doctor's rib count + automated lung height (unvalidated, NIH no-finding reference)
                    y -= 0.008
                    fig.text(x0, y, "Breath depth (inspiration)", fontsize=9, weight="bold", va="top")
                    y -= 0.03
                    fig.text(x0, y, wrap(RIB_Q, 40), fontsize=7.2, va="top")
                    name = f"p{pno:02d}_ribs"
                    fields.append({"page": pno, "kind": "choice", "options": RIB_OPTS, "name": name,
                                   "tooltip": f"{t} - {RIB_Q}", "rect": mm(xf, y - 0.026, fw, 0.028)})
                    fmap.append({"field": name, "title": t, "item": "ribs", "doctor": dname})
                    y -= 0.05
                    lh = R["val"].get("lung_height") if R["qc"]["base_R"] and R["qc"]["base_L"] else None
                    ref = " ".join(f"{v_} median {m:.2f} (middle half {a:.2f}-{b:.2f});" for v_, (m, a, b, _) in
                                   LH_REF.items() if proj in (v_, "not recorded"))
                    auto = (f"Automated (not validated): lung height / thoracic width = {lh:.2f}. NIH X-rays with no "
                            f"findings: {ref.rstrip(';')}. Higher = deeper breath." if lh is not None else
                            "Automated lung height not available (diaphragm not identified on segmentation).")
                    a_ = wrap(auto, 84)
                    fig.text(x0 + 0.008, y, a_, fontsize=6.5, va="top", color="#1f4e9c")
                    y -= 0.0145 * (a_.count("\n") + 1) + 0.02
                fig.text(x0, y, "Comment (optional)", fontsize=7.2, va="top")
                name = f"p{pno:02d}_comment"
                fields.append({"page": pno, "kind": "text", "name": name, "tooltip": f"{t} {low} - comment",
                               "rect": mm(x0, 0.035, 0.37, y - 0.06)})
                fmap.append({"field": name, "title": t, "item": "comment", "doctor": dname,
                             "previous": {e["form"]: e["comment"] for e in mine}})
                fig.text(0.015, 0.008, cfg["footer"], fontsize=6.3)
                pdf.savefig(fig)
                plt.close(fig)
        add_fields(out, fields)
        fj = out.with_suffix(".fields.json")
        meta = {t: {"projection": vis[t][0]["projection"], "rotation": vis[t][2]["why"].get("midline"),
                    "ctr": vis[t][2]["val"].get("ctr"), "lung_height": vis[t][2]["val"].get("lung_height")}
                for t, _ in cases}
        fj.write_text(json.dumps({"condition": cond, "doctor": dname, "cases": [c for c, _ in cases],
                                  "fields": fmap, "measurements": meta}, indent=1, default=str), encoding="utf-8")
        print(f"-> {out} ({pno} pages, {len(fields)} fields)\n-> {fj}")
    print("highlighted:", json.dumps(hl_log, indent=1))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "cardiomegaly")
