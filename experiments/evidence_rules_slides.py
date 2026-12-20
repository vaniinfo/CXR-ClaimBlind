"""Editable PowerPoint slides (2 + 4 figure versions: calibration, labelled bars, flag rules, combined): (1) evidence calibration, classification and radiologist-facing flags;
(2) condition-specific presence-score cut-offs for the six Evidence Engine v1.0 conditions.

Cut-offs are read from the frozen engine at run time (preview_agreement_report.cutoffs: engine probed on a 0.0005
grid), so the slide cannot drift from the engine. Rules follow medrax/evidence/engine.py and
comparison_edv_pdf.review_items (side check; out-of-range fallback p >= 0.5 supporting / < 0.5 against, not part
of the frozen engine). No patient data. Writes a new time-stamped file; never overwrites.

    .venv/Scripts/python -I experiments/evidence_rules_slides.py --cutoffs-json OUT.json   (engine -> json)
    <python with python-pptx> -I experiments/evidence_rules_slides.py OUT.json               (json -> pptx)
"""
import sys as _sys, pathlib as _pathlib  # noqa: E401
_root = str(_pathlib.Path(__file__).resolve().parents[1])  # repository root, for medrax.paths
_root in _sys.path or _sys.path.append(_root)
from medrax import paths as cxr_paths  # noqa: E402  machine-specific locations (see .env.example)
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIX = ["cardiomegaly", "pleural effusion", "pneumothorax", "consolidation", "pulmonary edema", "atelectasis"]

if "--cutoffs-json" in sys.argv:           # step 1, in the project venv (needs the engine)
    sys.path[:0] = [str(HERE.parent), str(HERE)]
    from medrax.evidence import EvidenceEngine
    from preview_agreement_report import cutoffs
    eng = EvidenceEngine()
    out = {f: [None if v is None else float(v) for v in cutoffs(eng, f)] for f in SIX}
    Path(sys.argv[sys.argv.index("--cutoffs-json") + 1]).write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(out)
    raise SystemExit

from pptx import Presentation  # noqa: E402
from pptx.dml.color import RGBColor  # noqa: E402
from pptx.enum.dml import MSO_LINE_DASH_STYLE  # noqa: E402
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE  # noqa: E402
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN  # noqa: E402
from pptx.util import Inches, Pt  # noqa: E402

CUTS = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
OUT = HERE / "results" / "figures" / f"evidence_rules_slides_{time.strftime('%Y%m%d-%H%M%S')}.pptx"

NAVY = RGBColor(0x1F, 0x3A, 0x56)
HEADER = RGBColor(0x24, 0x45, 0x63)
GREY = RGBColor(0x40, 0x48, 0x52)
BORDER = RGBColor(0x8A, 0x9B, 0xB0)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BLUE = RGBColor(0xE3, 0xEB, 0xF4)
LIGHT = RGBColor(0xF1, 0xF3, 0xF6)
# fill, border, text
REF = (RGBColor(0xF6, 0xE0, 0xDE), RGBColor(0xC2, 0x6B, 0x63), RGBColor(0x9A, 0x33, 0x2B))
IND = (RGBColor(0xF6, 0xEE, 0xDC), RGBColor(0xC9, 0xA9, 0x6A), RGBColor(0x7A, 0x5A, 0x1E))
SUP = (RGBColor(0xDF, 0xF0, 0xE4), RGBColor(0x6F, 0xA5, 0x8A), RGBColor(0x1E, 0x5C, 0x40))
NEU = (LIGHT, BORDER, GREY)
BAR = {"ref": RGBColor(0xC9, 0x7B, 0x74), "ind": RGBColor(0xE6, 0xD7, 0xB0), "sup": RGBColor(0x6A, 0x9F, 0x85)}

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)


class S:
    slide = None


def rect(x, y, w, h, fill=WHITE, border=BORDER, rounded=True, width=1.0, dash=False):
    s = S.slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE,
                                 Inches(x), Inches(y), Inches(w), Inches(h))
    if rounded:
        s.adjustments[0] = 0.08
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if border is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = border
        s.line.width = Pt(width)
        if dash:
            s.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    s.shadow.inherit = False
    return s


def text(x, y, w, h, paras, size=12, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, shape=None):
    """paras: list of paragraphs; each a list of (text, style dict: bold, color, size, italic)."""
    tb = shape if shape is not None else S.slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.06)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        for t, st in para:
            r = p.add_run()
            r.text = t
            r.font.size = Pt(st.get("size", size))
            r.font.bold = st.get("bold", False)
            r.font.italic = st.get("italic", False)
            r.font.name = "Calibri"
            r.font.color.rgb = st.get("color", GREY)
    return tb


def card(x, y, w, h, style, title, lines, tsize=15, lsize=11.5, dash=False):
    fill, border, tcol = style
    s = rect(x, y, w, h, fill=fill, border=border, dash=dash)
    text(0, 0, 0, 0, [[(title, {"bold": True, "color": tcol, "size": tsize})]] +
         [[(ln, {"color": tcol, "size": lsize})] for ln in lines], shape=s)
    return s


def line(x1, y1, x2, y2, color=BORDER, width=1.25, dash=False, arrow=False):
    c = S.slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color
    c.line.width = Pt(width)
    if dash:
        c.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    if arrow:
        ln = c.line._get_or_add_ln()
        ln.append(ln.makeelement("{http://schemas.openxmlformats.org/drawingml/2006/main}tailEnd",
                                 {"type": "triangle", "w": "med", "len": "med"}))
    return c


def header(x, y, w, title):
    h = rect(x, y, w, 0.4, fill=HEADER, border=None, rounded=False)
    text(0, 0, 0, 0, [[(title, {"bold": True, "color": WHITE, "size": 15})]], align=PP_ALIGN.LEFT, shape=h)
    h.text_frame.margin_left = Inches(0.15)


def fmt(v):
    return f"{v:g}"


# ======================= slide 1: calibration, classification, flags
S.slide = prs.slides.add_slide(prs.slide_layouts[6])
text(0.3, 0.1, 12, 0.5, [[("3.6 Evidence classification and verification flags",
                           {"bold": True, "color": NAVY, "size": 22})]], align=PP_ALIGN.LEFT)

# A. calibration
L, W = 0.35, 12.63
header(L, 0.68, W, "A. Condition-specific evidence calibration")
bw, gap = 2.6, 0.55
xs = [L + 0.2 + i * (bw + gap) for i in range(4)]
steps = [("CheXagent", "Presence score (p)"), ("Platt calibration", "Calibrated probability (q)"),
         ("Likelihood ratio", "Adjusted for prevalence"), ("Evidence cut-offs", "Condition-specific")]
for x, (t, s_) in zip(xs, steps):
    card(x, 1.2, bw, 0.62, (BLUE, BORDER, NAVY), t, [s_], tsize=14, lsize=11)
for i in range(3):
    line(xs[i] + bw, 1.51, xs[i + 1], 1.51, color=NAVY, width=1.5, arrow=True)
dev = card(xs[1] + 0.4, 2.02, xs[2] + bw - xs[1] - 0.8, 0.52, NEU, "NIH development set · 3,500 patients",
           ["Calibration, prevalence, and 95% confidence bounds"], tsize=12.5, lsize=10.5)
for x in (xs[1] + bw / 2, xs[2] + bw / 2):
    line(x, 1.82, x, 2.02, dash=True)
line(xs[3] + bw / 2, 1.82, xs[3] + bw / 2, 2.28, dash=True)
line(xs[2] + bw - 0.4, 2.28, xs[3] + bw / 2, 2.28, dash=True)
text(L, 2.56, W, 0.3, [[("Fitted separately for each condition · 6 validated conditions (frozen 2026-09-27) · "
                         "7 more conditions use provisional cut-offs fitted the same way", {"size": 11})]])

# B. classification
BL, BW = 0.35, 6.2
header(BL, 3.0, BW, "B. Evidence classification")
text(BL, 3.44, BW, 0.3, [[("Likelihood ratio (LR) and its 95% confidence interval", {"size": 11.5})]])
cw = (BW - 2 * 0.12) / 3
card(BL, 3.78, cw, 1.22, REF, "Refuting", ["Upper 95% bound ≤ 0.2", "and empirical check met"],
     tsize=15, lsize=11)
card(BL + cw + 0.12, 3.78, cw, 1.22, IND, "Indeterminate", ["Neither criterion met", "not enough evidence"],
     tsize=15, lsize=11)
card(BL + 2 * (cw + 0.12), 3.78, cw, 1.22, SUP, "Supporting", ["Lower 95% bound ≥ 5", "evidence favors presence"],
     tsize=15, lsize=11)
hw = (BW - 0.12) / 2
card(BL, 5.15, hw, 1.0, NEU, "Insufficient data",
     ["Under 20 development positives,", "or too few development scores near p"], tsize=13, lsize=10.5)
card(BL + hw + 0.12, 5.15, hw, 1.0, NEU, "Out-of-range fallback",
     ["Score outside calibrated range:", "p ≥ 0.5 supporting, p < 0.5 against", "Not part of the frozen engine"],
     tsize=13, lsize=10.5, dash=True)
text(BL, 6.25, BW, 0.55, [[("Refuting is possible for 5 of the 6 validated conditions (not consolidation). "
                            "Of the 7 provisional conditions, only nodule can be refuted; pneumonia and "
                            "infiltration are always indeterminate.", {"size": 10.5})]], align=PP_ALIGN.LEFT)

# C. flags
CL, CW = 6.78, 6.2
header(CL, 3.0, CW, "C. Radiologist-facing flags")
col = (CW - 0.2) / 2
for i, (title, q1, q2, yes, yes_s, no, no_s, no_style) in enumerate([
        ("Claim-blinded verification", "Supporting evidence?", "Box on the reported side (if stated)?",
         "Agree", "Supported", "Not agree", "Review required", IND),
        ("Report-independent screening", "Supporting evidence?", "Condition not stated in report?",
         "Consider", "Possible additional finding", "Not shown", "No additional finding", NEU)]):
    x = CL + i * (col + 0.2)
    card(x, 3.52, col, 0.45, (BLUE, BORDER, NAVY), title, [], tsize=13.5)
    line(x + col / 2, 3.97, x + col / 2, 4.12)
    q = rect(x, 4.12, col, 0.72, fill=LIGHT)
    text(0, 0, 0, 0, [[(q1, {"size": 11.5, "color": NAVY})], [(q2, {"size": 11.5, "color": NAVY})]], shape=q)
    half = (col - 0.12) / 2
    line(x + col / 2, 4.84, x + col / 2, 4.98)
    line(x + half / 2, 4.98, x + half + 0.12 + half / 2, 4.98)
    for j, lab in enumerate(["Both yes", "Otherwise"]):
        cx = x + j * (half + 0.12) + half / 2
        line(cx, 4.98, cx, 5.25)
        text(cx + 0.04, 5.0, 1.2, 0.24, [[(lab, {"size": 9.5})]], align=PP_ALIGN.LEFT)
    card(x, 5.25, half, 0.68, SUP, yes, [yes_s], tsize=14, lsize=10)
    card(x + half + 0.12, 5.25, half, 0.68, no_style, no, [no_s], tsize=14, lsize=10)
banner = rect(CL, 6.05, CW, 0.38, fill=BLUE, border=None)
text(0, 0, 0, 0, [[("Shown to the radiologist for review · The report is never changed automatically",
                    {"bold": True, "color": NAVY, "size": 11.5})]], shape=banner)
text(CL, 6.47, CW, 0.5, [[("“Not agree” covers indeterminate or refuting evidence, evidence leaning against "
                           "(LR below 1), a box on the opposite side, or no box. Devices are not checked.",
                           {"size": 10})]], align=PP_ALIGN.LEFT)

# ======================= slide 2: cut-offs
S.slide = prs.slides.add_slide(prs.slide_layouts[6])
text(0.3, 0.1, 12.5, 0.5, [[("Condition-specific presence-score cut-offs (Evidence Engine v1.0)",
                             {"bold": True, "color": NAVY, "size": 22})]], align=PP_ALIGN.LEFT)
lx = 0.6
for key, lab in [("ref", "Refuting"), ("ind", "Indeterminate"), ("sup", "Supporting")]:
    sw = rect(lx, 0.78, 0.22, 0.2, fill=BAR[key], border=None, rounded=False)
    text(lx + 0.25, 0.7, 1.6, 0.35, [[(lab, {"size": 12, "color": NAVY})]], align=PP_ALIGN.LEFT)
    lx += 1.75

X0, XW = 0.6, 12.1
y = 1.18
for f in SIX:
    sup, ref = CUTS[f]
    text(X0 - 0.06, y, 5, 0.32, [[(f[0].upper() + f[1:], {"bold": True, "color": NAVY, "size": 13})]],
         align=PP_ALIGN.LEFT)
    lab = (f"≤ {fmt(ref)}" if ref is not None else "No refuting cut-off") + f"  ·  ≥ {fmt(sup)}"
    text(X0 + XW - 5, y, 5, 0.32, [[(lab, {"size": 11.5})]], align=PP_ALIGN.RIGHT)
    by, bh = y + 0.36, 0.3
    segs = []
    if ref is not None:
        segs.append(("ref", 0.0, ref))
    segs += [("ind", ref or 0.0, sup), ("sup", sup, 1.0)]
    for key, a, b in segs:
        w = max((b - a) * XW, 0.02)       # minimum visible width for very small refuting ranges
        rect(X0 + a * XW, by, w, bh, fill=BAR[key], border=None, rounded=False)
    line(X0 + 0.5 * XW, by - 0.04, X0 + 0.5 * XW, by + bh + 0.04, color=RGBColor(0x55, 0x55, 0x55), width=1,
         dash=True)
    y += 0.8

ay = y + 0.05
line(X0, ay, X0 + XW, ay, color=BORDER, width=1)
for t in (0, 0.25, 0.5, 0.75, 1.0):
    line(X0 + t * XW, ay, X0 + t * XW, ay + 0.08, color=BORDER, width=1)
    text(X0 + t * XW - 0.4, ay + 0.08, 0.8, 0.28, [[(f"{t:.2f}", {"size": 11})]])
text(X0, ay + 0.38, XW, 0.3, [[("CheXagent presence score (p)", {"size": 12.5, "color": NAVY})]])
text(X0, ay + 0.72, XW, 0.6, [[(
    "Cut-offs to the nearest 0.0005. Dashed line: p = 0.5. Refuting also requires the empirical check. Scores "
    "outside a condition's calibrated range use the fallback rule (p ≥ 0.5 supporting, p < 0.5 against). "
    "Very small refuting ranges are drawn at a minimum visible width.", {"size": 10.5})]], align=PP_ALIGN.LEFT)



def tree(px, py, cxs, cy, color=BORDER):
    """Elbow lines from a parent bottom (px, py) to child tops (cxs, cy)."""
    mid = (py + cy) / 2
    line(px, py, px, mid, color=color)
    line(min(cxs + [px]), mid, max(cxs + [px]), mid, color=color)
    for cx in cxs:
        line(cx, mid, cx, cy, color=color)


def lab(x, y, t, size=10.5, w=0.6):
    text(x, y, w, 0.24, [[(t, {"size": size})]], align=PP_ALIGN.LEFT)


def segments(f):
    sup, ref = CUTS[f]
    segs = [("ref", 0.0, ref)] if ref is not None else []
    return segs + [("ind", ref or 0.0, sup), ("sup", sup, 1.0)], sup, ref


# ======================= slide 3: calibration and classification (larger, figure version)
S.slide = prs.slides.add_slide(prs.slide_layouts[6])
text(0.3, 0.1, 12, 0.5, [[("Evidence calibration and classification", {"bold": True, "color": NAVY, "size": 22})]],
     align=PP_ALIGN.LEFT)
header(L, 0.7, W, "A. Condition-specific evidence calibration")
for x, (t, s_) in zip(xs, steps):
    card(x, 1.25, bw, 0.75, (BLUE, BORDER, NAVY), t, [s_], tsize=15, lsize=12)
for i in range(3):
    line(xs[i] + bw, 1.625, xs[i + 1], 1.625, color=NAVY, width=1.5, arrow=True)
card(xs[1] + 0.4, 2.3, xs[2] + bw - xs[1] - 0.8, 0.6, NEU, "NIH development set · 3,500 patients",
     ["Calibration, prevalence, and 95% confidence bounds"], tsize=13.5, lsize=11.5)
for x in (xs[1] + bw / 2, xs[2] + bw / 2):
    line(x, 2.0, x, 2.3, dash=True)
line(xs[3] + bw / 2, 2.0, xs[3] + bw / 2, 2.6, dash=True)
line(xs[2] + bw - 0.4, 2.6, xs[3] + bw / 2, 2.6, dash=True)
text(L, 2.95, W, 0.32, [[("Fitted separately for each condition · 6 validated conditions (frozen 2026-09-27) · "
                          "7 more conditions use provisional cut-offs fitted the same way", {"size": 12})]])
header(L, 3.4, W, "B. Evidence classification")
text(L, 3.85, W, 0.32, [[("Likelihood ratio (LR) and its 95% confidence interval", {"size": 12.5})]])
cw3 = (W - 2 * 0.25) / 3
for i, (st, t, a, b) in enumerate([(REF, "Refuting", "Upper 95% bound ≤ 0.2", "and empirical check met"),
                                    (IND, "Indeterminate", "Neither criterion met", "not enough evidence"),
                                    (SUP, "Supporting", "Lower 95% bound ≥ 5", "evidence favors presence")]):
    card(L + i * (cw3 + 0.25), 4.22, cw3, 1.15, st, t, [a, b], tsize=17, lsize=12.5)
hw3 = 4.6
card(L + W / 2 - hw3 - 0.125, 5.55, hw3, 0.95, NEU, "Insufficient data",
     ["Under 20 development positives,", "or too few development scores near p"], tsize=14, lsize=11.5)
card(L + W / 2 + 0.125, 5.55, hw3, 0.95, NEU, "Out-of-range fallback",
     ["Score outside calibrated range: p ≥ 0.5 supporting, p < 0.5 against", "Not part of the frozen engine"],
     tsize=14, lsize=11.5, dash=True)
text(L, 6.65, W, 0.5, [[("Refuting is possible for 5 of the 6 validated conditions (not consolidation). Of the 7 "
                         "provisional conditions, only nodule can be refuted; pneumonia and infiltration are always "
                         "indeterminate.", {"size": 11})]])

# ======================= slide 4: cut-offs, figure version (value labels on the bars)
S.slide = prs.slides.add_slide(prs.slide_layouts[6])
text(0.3, 0.1, 12.5, 0.5, [[("Condition-specific evidence cut-offs", {"bold": True, "color": NAVY, "size": 22})]],
     align=PP_ALIGN.LEFT)
lx = 0.6
for key, nm in [("ref", "Refuting"), ("ind", "Indeterminate"), ("sup", "Supporting")]:
    rect(lx, 0.78, 0.22, 0.2, fill=BAR[key], border=None, rounded=False)
    text(lx + 0.25, 0.7, 1.6, 0.35, [[(nm, {"size": 12, "color": NAVY})]], align=PP_ALIGN.LEFT)
    lx += 1.75
X0, XW, y = 2.6, 10.2, 1.25
for f in SIX:
    segs, sup, ref = segments(f)
    text(0.3, y, X0 - 0.45, 0.42, [[(f[0].upper() + f[1:], {"color": NAVY, "size": 13})]], align=PP_ALIGN.RIGHT)
    for key, a, b in segs:
        rect(X0 + a * XW, y, max((b - a) * XW, 0.02), 0.42, fill=BAR[key], border=None, rounded=False)
    text(X0 + sup * XW + 0.05, y, 1.2, 0.42, [[(fmt(sup), {"bold": True, "color": WHITE, "size": 12})]],
         align=PP_ALIGN.LEFT)
    if ref is None:
        text(X0 + 0.1, y, 3, 0.42, [[("No refuting cut-off", {"color": IND[2], "size": 11})]], align=PP_ALIGN.LEFT)
    y += 0.72
line(X0 + 0.5 * XW, 1.1, X0 + 0.5 * XW, y, color=RGBColor(0x55, 0x55, 0x55), width=1, dash=True)
ay = y + 0.05
line(X0, ay, X0 + XW, ay, color=BORDER, width=1)
for t in (0, 0.25, 0.5, 0.75, 1.0):
    line(X0 + t * XW, ay, X0 + t * XW, ay + 0.08, color=BORDER, width=1)
    text(X0 + t * XW - 0.4, ay + 0.08, 0.8, 0.28, [[(f"{t:.2f}", {"size": 11})]])
text(X0, ay + 0.38, XW, 0.3, [[("CheXagent presence score (p)", {"bold": True, "size": 12.5, "color": NAVY})]])
text(0.5, ay + 0.75, 12.3, 0.8, [[
    ("Condition-specific supporting and refuting cut-offs. ", {"bold": True, "size": 11.5}),
    ("Colored regions show the score ranges for each evidence category, within each condition's calibrated range. "
     "Refuting also requires the empirical check. The dashed line marks p = 0.5. Consolidation has no refuting "
     "cut-off. Cut-offs to the nearest 0.0005; very small refuting ranges are drawn at a minimum visible width.",
     {"size": 11.5})]], align=PP_ALIGN.LEFT)

# ======================= slide 5: decision rules for the two flags
S.slide = prs.slides.add_slide(prs.slide_layouts[6])
text(0.3, 0.1, 12.5, 0.5, [[("Decision rules for claim-blinded verification and report-independent screening",
                             {"bold": True, "color": NAVY, "size": 20})]], align=PP_ALIGN.LEFT)
top = rect(4.17, 0.68, 5.0, 0.72, fill=HEADER, border=None)
text(0, 0, 0, 0, [[("Presence evidence and decision rules", {"bold": True, "color": WHITE, "size": 15})],
                  [("Calibrated evidence · Provisional cut-offs · Fallback rule", {"color": WHITE, "size": 11.5})]],
     shape=top)
CW5 = 5.9
cols = [0.6, 6.83]
tree(6.667, 1.4, [c + CW5 / 2 for c in cols], 1.7)
specs = [("Claim-blinded verification", "Conditions stated in the generated report",
          "Box on the reported side?", ["Checked when the report states a side", "No box counts as No"],
          ("Agree", "Supported", SUP), ("Not agree", "Review required", IND)),
         ("Report-independent screening", "All 13 predefined conditions",
          "Condition not in the report?", ["Compared with the generated report", "No side check"],
          ("Consider", "Possible additional finding", SUP), ("Not shown", "No additional finding", NEU))]
outs = []
for c, (t, sub, q2, q2s, yes, no) in zip(cols, specs):
    card(c, 1.7, CW5, 0.68, (BLUE, BORDER, NAVY), t, [sub], tsize=15, lsize=11.5)
    qw = CW5 - 0.6
    line(c + CW5 / 2, 2.38, c + CW5 / 2, 2.53)
    line(c + qw / 2, 2.53, c + CW5 / 2, 2.53)
    line(c + qw / 2, 2.53, c + qw / 2, 2.68)
    card(c, 2.68, qw, 0.7, NEU, "Supporting evidence?",
         ["Engine supporting, provisional cut-off, or fallback p ≥ 0.5"], tsize=13.5, lsize=11)
    card(c, 3.7, qw, 0.85, NEU, q2, q2s, tsize=13.5, lsize=11)
    line(c + qw / 2, 3.38, c + qw / 2, 3.7)
    lab(c + qw / 2 + 0.06, 3.42, "Yes")
    ow = (CW5 - 0.2) / 2
    ycx, ncx = c + ow / 2, c + ow + 0.2 + ow / 2
    tree(c + qw / 2, 4.55, [ycx, ncx], 5.15)
    lab(ycx + 0.06, 4.86, "Yes")
    lab(ncx + 0.06, 4.86, "No")
    # "No" at the first question joins the No outcome
    line(c + qw, 3.03, c + CW5 - 0.15, 3.03)
    line(c + CW5 - 0.15, 3.03, c + CW5 - 0.15, 4.85)
    line(ncx, 4.85, c + CW5 - 0.15, 4.85)
    lab(c + CW5 - 0.12, 3.1, "No")
    card(c, 5.15, ow, 0.75, yes[2], yes[0], [yes[1]], tsize=16, lsize=11)
    card(c + ow + 0.2, 5.15, ow, 0.75, no[2], no[0], [no[1]], tsize=16, lsize=11)
    outs += [ycx, ncx]
mid = 6.05
for cx in outs:
    line(cx, 5.9, cx, mid)
line(min(outs), mid, max(outs), mid)
line(6.667, mid, 6.667, 6.2)
ban = rect(1.6, 6.2, 10.13, 0.45, fill=BLUE, border=BORDER)
text(0, 0, 0, 0, [[("Radiologist review · The generated report is never changed automatically",
                    {"bold": True, "color": NAVY, "size": 13})]], shape=ban)
text(0.6, 6.75, 12.13, 0.55, [[("“Not agree” covers indeterminate or refuting evidence, evidence leaning against "
                                "(LR below 1), a box on the opposite side, or no box. Devices are not checked. "
                                "Both flags are shown to the radiologist; neither edits the report.",
                                {"size": 10.5})]], align=PP_ALIGN.LEFT)

# ======================= slide 6: proposed combined figure (A, B, C in one)
S.slide = prs.slides.add_slide(prs.slide_layouts[6])
text(0.3, 0.1, 12.5, 0.5, [[("Proposed combined figure: evidence calibration, cut-offs, and radiologist-facing flags",
                             {"bold": True, "color": NAVY, "size": 19})]], align=PP_ALIGN.LEFT)
PANEL = RGBColor(0xF4, 0xF7, 0xFA)


def panel(x, y, w, h, title):
    rect(x, y, w, h, fill=PANEL, border=BORDER)
    text(x + 0.15, y + 0.08, w - 0.3, 0.4, [[(title, {"bold": True, "color": NAVY, "size": 16})]],
         align=PP_ALIGN.LEFT)


panel(0.35, 0.7, 12.63, 1.85, "A. Evidence calibration and classification")
bw6, g6 = 2.55, 0.6
xs6 = [0.35 + (12.63 - 4 * bw6 - 3 * g6) / 2 + i * (bw6 + g6) for i in range(4)]
for i, t in enumerate(["CheXagent presence score", "Platt calibration", "Likelihood ratio", "Evidence category"]):
    card(xs6[i], 1.28, bw6, 0.62, (BLUE, BORDER, NAVY), t, [], tsize=13.5)
    if i < 3:
        line(xs6[i] + bw6, 1.59, xs6[i + 1], 1.59, color=NAVY, width=1.5, arrow=True)
text(0.35, 2.02, 12.63, 0.35, [[("NIH development set · Fitted separately for each condition · "
                                 "Supporting: lower 95% bound ≥ 5 · Refuting: upper 95% bound ≤ 0.2", {"size": 11.5})]])

panel(0.35, 2.75, 6.2, 4.4, "B. Condition-specific cut-offs")
BX0, BXW, by = 2.25, 4.05, 3.35
for f in SIX:
    segs, sup, ref = segments(f)
    text(0.45, by - 0.04, BX0 - 0.6, 0.36, [[(f[0].upper() + f[1:], {"color": NAVY, "size": 12})]],
         align=PP_ALIGN.RIGHT)
    for key, a, b in segs:
        rect(BX0 + a * BXW, by, max((b - a) * BXW, 0.02), 0.28, fill=BAR[key], border=None, rounded=False)
    by += 0.47
line(BX0 + 0.5 * BXW, 3.27, BX0 + 0.5 * BXW, by - 0.14, color=RGBColor(0x55, 0x55, 0x55), width=1, dash=True)
ay = by - 0.1
line(BX0, ay, BX0 + BXW, ay, color=BORDER, width=1)
for t in (0, 0.5, 1.0):
    line(BX0 + t * BXW, ay, BX0 + t * BXW, ay + 0.07, color=BORDER, width=1)
    text(BX0 + t * BXW - 0.3, ay + 0.06, 0.6, 0.25, [[(f"{t:g}", {"size": 10})]])
text(BX0, ay + 0.3, BXW, 0.28, [[("CheXagent presence score (p)", {"size": 11, "color": NAVY})]])
lx = 0.75
for key, nm in [("ref", "Refuting"), ("ind", "Indeterminate"), ("sup", "Supporting")]:
    rect(lx, 6.85, 0.2, 0.17, fill=BAR[key], border=None, rounded=False)
    text(lx + 0.22, 6.77, 1.5, 0.32, [[(nm, {"size": 10.5, "color": NAVY})]], align=PP_ALIGN.LEFT)
    lx += 1.75

panel(6.78, 2.75, 6.2, 4.4, "C. Radiologist-facing flags")
cw6 = 2.75
for i, (t, q, yes, no, nst) in enumerate([
        ("Claim-blinded verification", "Supporting evidence + box on the reported side", "Agree", "Not agree", IND),
        ("Report-independent screening", "Supporting evidence + not in the report", "Consider", "Not shown", NEU)]):
    x = 6.78 + 0.25 + i * (cw6 + 0.2)
    card(x, 3.35, cw6, 0.62, (BLUE, BORDER, NAVY), t, [], tsize=13)
    line(x + cw6 / 2, 3.97, x + cw6 / 2, 4.22)
    card(x, 4.22, cw6, 0.8, (WHITE, BORDER, NAVY), q, [], tsize=12)
    ow = (cw6 - 0.15) / 2
    tree(x + cw6 / 2, 5.02, [x + ow / 2, x + ow + 0.15 + ow / 2], 5.42)
    card(x, 5.42, ow, 0.5, SUP, yes, [], tsize=13)
    card(x + ow + 0.15, 5.42, ow, 0.5, nst, no, [], tsize=13)
ban = rect(7.03, 6.15, 5.7, 0.42, fill=BLUE, border=None)
text(0, 0, 0, 0, [[("Radiologist review · The report is never changed automatically",
                    {"bold": True, "color": NAVY, "size": 11.5})]], shape=ban)
text(7.03, 6.62, 5.7, 0.45, [[("“Not agree” also covers a box on the opposite side or no box.", {"size": 10})]],
     align=PP_ALIGN.LEFT)

# ======================= slide 7: dataset selection and experimental allocation (user's layout, RQ labels as given)
S.slide = prs.slides.add_slide(prs.slide_layouts[6])
text(0.3, 0.1, 12.73, 0.5, [[("Dataset selection and experimental allocation",
                              {"bold": True, "color": NAVY, "size": 22})]])
NIHB = RGBColor(0x3F, 0x6E, 0x96)
RQB = RGBColor(0x1F, 0x6F, 0xB0)
GRN = (RGBColor(0x2E, 0x7D, 0x4F), RGBColor(0xE3, 0xF1, 0xE7))   # header fill, body fill
PUR = (RGBColor(0x7A, 0x52, 0xA8), RGBColor(0xEE, 0xE7, 0xF6))
SLA = (RGBColor(0x60, 0x70, 0x88), RGBColor(0xEC, 0xEF, 0xF3))

nih = rect(4.17, 0.68, 5.0, 0.78, fill=NIHB, border=None)
text(0, 0, 0, 0, [[("NIH ChestX-ray14", {"bold": True, "color": WHITE, "size": 17})],
                  [("5,000 radiographs · 5,000 patients", {"color": WHITE, "size": 13})]], shape=nih)
LX7, RX7, CW7 = 0.6, 7.13, 5.6
tree(6.667, 1.46, [LX7 + CW7 / 2, RX7 + CW7 / 2], 1.75)
card(LX7, 1.75, CW7, 0.68, NEU, "Development set", ["3,500 radiographs"], tsize=15, lsize=13)
card(RX7, 1.75, CW7, 0.68, NEU, "Test set", ["1,500 radiographs"], tsize=15, lsize=13)
for x, t, sub in [(LX7, "Evidence threshold development", "RQ3"), (RX7, "Held-out threshold evaluation*", "RQ3")]:
    line(x + CW7 / 2, 2.43, x + CW7 / 2, 2.68)
    b = rect(x, 2.68, CW7, 0.72, fill=BLUE, border=RQB, width=1.25)
    text(0, 0, 0, 0, [[(t, {"bold": True, "color": NAVY, "size": 15})], [(sub, {"color": RQB, "size": 13})]], shape=b)
text(LX7, 3.62, CW7, 0.6, [[("No patient overlap between", {"size": 13})],
                           [("development and test sets", {"size": 13})]])
# test set -> 499 pairs (around the right side of the threshold box)
ex = RX7 + CW7 + 0.2
line(RX7 + CW7, 2.09, ex, 2.09)
line(ex, 2.09, ex, 3.55)
line(RX7 + CW7 / 2, 3.55, ex, 3.55)
line(RX7 + CW7 / 2, 3.55, RX7 + CW7 / 2, 3.7)
p = rect(RX7, 3.7, CW7, 0.92, fill=GRN[1], border=GRN[0], width=1.25)
text(0, 0, 0, 0, [[("499 prior–current pairs", {"bold": True, "color": NAVY, "size": 15})],
                  [("Longitudinal reporting and finding presence", {"size": 12.5})],
                  [("RQ1 · RQ2a", {"color": GRN[0], "size": 13})]], shape=p)

line(LX7, 4.82, RX7 + CW7, 4.82, color=RGBColor(0xC8, 0xD0, 0xD9), width=1)
bw7, g7 = (RX7 + CW7 - LX7 - 2 * 0.3) / 3, 0.3
for i, (hdr, (hc, bc), lines_, rq) in enumerate([
        ("VinDr-CXR", GRN, ["3,000 radiographs", "**153 unilateral findings", "Laterality experiment"], "RQ2b"),
        ("Radiologist review set", PUR, ["NIH (20) + MIMIC-CXR (46)", "**66 prior–current pairs",
                                         "19 pairs reviewed by both"], "RQ1 · RQ4"),
        ("Montefiore", SLA, ["20 patients", "**20 current radiographs", "External finding detection"],
         "Exploratory")]):
    x = LX7 + i * (bw7 + g7)
    h = rect(x, 5.0, bw7, 0.45, fill=hc, border=None)
    text(0, 0, 0, 0, [[(hdr, {"bold": True, "color": WHITE, "size": 15})]], shape=h)
    b = rect(x, 5.55, bw7, 1.3, fill=bc, border=hc, width=1.25)
    paras = [[(ln.lstrip("*"), {"bold": ln.startswith("**"), "color": NAVY if ln.startswith("**") else GREY,
                                "size": 14 if ln.startswith("**") else 12.5})] for ln in lines_]
    text(0, 0, 0, 0, paras + [[(rq, {"color": hc, "size": 13, "bold": True})]], shape=b)
text(0.6, 6.98, 12.13, 0.35, [[("*Held-out threshold evaluation pending confirmation", {"size": 12})]])

# ======================= slide 8: simplified Figure 3, evidence collection with CheXagent (user's layout)
S.slide = prs.slides.add_slide(prs.slide_layouts[6])
text(0.3, 0.1, 12.73, 0.5, [[("Evidence collection with CheXagent", {"bold": True, "color": NAVY, "size": 22})]])
cur = rect(4.17, 0.7, 5.0, 0.6, fill=NIHB, border=None)
text(0, 0, 0, 0, [[("Current chest radiograph", {"bold": True, "color": WHITE, "size": 17})]], shape=cur)
LX8, RX8, CW8 = 0.6, 6.98, 5.75
lc8, rc8 = LX8 + CW8 / 2, RX8 + CW8 / 2
tree(6.667, 1.3, [lc8, rc8], 1.6)
card(LX8, 1.6, CW8, 1.05, NEU, "EDV: Claim-blinded verification",
     ["Conditions taken from the draft report", "Condition name only"], tsize=16, lsize=13)
card(RX8, 1.6, CW8, 1.05, NEU, "IXA: Report-independent screening",
     ["All 13 predefined conditions", "Does not use the draft report"], tsize=16, lsize=13)
merge_y = 2.92
for cx in (lc8, rc8):
    line(cx, 2.65, cx, merge_y)
line(lc8, merge_y, rc8, merge_y)
line(6.667, merge_y, 6.667, 3.15)
cx_ = rect(3.4, 3.15, 6.53, 0.78, fill=RGBColor(0x1F, 0x6F, 0xB0), border=None)
text(0, 0, 0, 0, [[("CheXagent", {"bold": True, "color": WHITE, "size": 18})],
                  [("Current image + condition name", {"color": WHITE, "size": 13})]], shape=cx_)
wh = rect(1.6, 4.12, 10.13, 0.45, fill=REF[0], border=REF[1])
text(0, 0, 0, 0, [[("Withheld: ", {"bold": True, "color": REF[2], "size": 13}),
                   ("report text · stated presence · certainty · side", {"color": REF[2], "size": 13})]], shape=wh)
# outputs: lines leave CheXagent at its sides, pass around the withheld bar
for edge, out_x, cx in ((3.4, 0.35, lc8), (9.93, 12.98, rc8)):
    line(edge, 3.54, out_x, 3.54)
    line(out_x, 3.54, out_x, 4.82)
    line(out_x, 4.82, cx, 4.82)
    line(cx, 4.82, cx, 5.05)
for x, t, a, b in [(LX8, "Finding-presence evidence", "Yes / No answer probabilities", "Presence score"),
                   (RX8, "Anatomical localization", "Localization prompt with no side named",
                    "Bounding box and anatomical side")]:
    o = rect(x, 5.05, CW8, 1.05, fill=SUP[0], border=SUP[1], width=1.25)
    text(0, 0, 0, 0, [[(t, {"bold": True, "color": NAVY, "size": 16})], [(a, {"size": 13})],
                      [(b, {"color": SUP[2], "size": 13})]], shape=o)
text(0.6, 6.25, 12.13, 0.35, [[("Evidence passed to calibrated assessment (RQ3)", {"size": 13, "color": NAVY})]])
text(0.6, 6.68, 12.13, 0.6, [[("Simplified Figure 3. ", {"bold": True, "size": 11.5}),
                              ("Evidence collection with CheXagent as used in practice. MAIRA-2 is evaluated "
                               "separately as a comparison model.", {"size": 11.5})]])

# ======================= slide 9: full study flow incl. MIMIC training and Indiana (user's layout)
S.slide = prs.slides.add_slide(prs.slide_layouts[6])
DS = (RGBColor(0xD6, 0xE3, 0xF0), BORDER, NAVY)      # dataset
CO = (RGBColor(0xF1, 0xF4, 0xF8), BORDER, NAVY)      # cohort selection
RE = (RGBColor(0xDD, 0xEE, 0xE6), RGBColor(0x6F, 0xA5, 0x8A), RGBColor(0x1E, 0x5C, 0x40))  # research evaluation
EX = (RGBColor(0xF6, 0xEE, 0xDC), RGBColor(0xC9, 0xA9, 0x6A), RGBColor(0x7A, 0x5A, 0x1E))  # external
tb = rect(4.17, 0.08, 5.0, 0.5, fill=HEADER, border=None)
text(0, 0, 0, 0, [[("Study datasets and cohort selection", {"bold": True, "color": WHITE, "size": 18})]], shape=tb)
C1, C2, C3, C4 = (0.15, 2.85), (3.1, 3.1), (6.35, 2.85), (9.35, 3.83)
mid = lambda c: c[0] + c[1] / 2
NIHX, NIHW = C2[0], C3[0] + C3[1] - C2[0]
tree(6.667, 0.58, [mid(C1), NIHX + NIHW / 2, mid(C4)], 0.82)
T, L_ = 12.5, 10.5
card(C1[0], 0.82, C1[1], 0.8, DS, "MIMIC-CXR", ["Training for the longitudinal model", "[Counts to be confirmed with Jay]"],
     tsize=T + 1, lsize=L_)
card(NIHX, 0.82, NIHW, 0.8, DS, "NIH ChestX-ray14", ["5,000 images · 5,000 patients"], tsize=T + 1, lsize=11)
card(C4[0], 0.82, C4[1], 0.8, DS, "VinDr-CXR", ["3,000 radiographs · 3 annotators per image"], tsize=T + 1, lsize=11)
# row 2
line(mid(C1), 1.62, mid(C1), 1.85)
tree(NIHX + NIHW / 2, 1.62, [mid(C2), mid(C3)], 1.85)
line(mid(C4), 1.62, mid(C4), 1.85)
card(C1[0], 1.85, C1[1], 0.88, CO, "Training / validation sets", ["Patient-level split", "(longitudinal model fine-tuning)"],
     tsize=T, lsize=L_)
card(C2[0], 1.85, C2[1], 0.88, CO, "Development set", ["3,500 images", "Evidence calibration"], tsize=T, lsize=L_)
card(C3[0], 1.85, C3[1], 0.88, CO, "Test set", ["1,500 images", "Held-out evidence threshold evaluation"],
     tsize=T, lsize=L_)
card(C4[0], 1.85, C4[1], 0.88, CO, "Unilateral finding selection",
     ["Exclude bilateral and conflicting annotations", "153 unilateral findings"], tsize=T, lsize=L_)
# row 3
line(mid(C1), 2.73, mid(C1), 2.98)
line(mid(C3), 2.73, mid(C3), 2.98)
line(mid(C4), 2.73, mid(C4), 2.98)
card(C1[0], 2.98, C1[1], 1.2, RE, "Longitudinal report generation (RQ1)",
     ["Supervised fine-tuning and", "reinforcement learning"], tsize=T, lsize=L_)
card(C2[0], 2.98, C2[1], 0.55, DS, "Indiana University CXR", ["544 radiographs · separate dataset"], tsize=T, lsize=L_)
line(mid(C2), 3.53, mid(C2), 3.63)
card(C2[0], 3.63, C2[1], 0.55, RE, "Cross-dataset model comparison", ["CheXagent and MAIRA-2 (RQ2a)"],
     tsize=T, lsize=L_)
card(C3[0], 2.98, C3[1], 1.2, RE, "499 prior–current pairs",
     ["Longitudinal reporting (RQ1)", "Finding-presence discrimination (RQ2a)"], tsize=T, lsize=L_)
card(C4[0], 2.98, C4[1], 1.2, RE, "Controlled laterality experiment (RQ2b)",
     ["Correct side · Incorrect side · No side", "CheXagent and MAIRA-2"], tsize=T, lsize=L_)
# separator
line(0.15, 4.42, 13.18, 4.42, dash=True, color=RGBColor(0x9A, 0xA5, 0xB1), width=1)
text(4.17, 4.43, 5.0, 0.3, [[("Clinical and external evaluation", {"bold": True, "color": NAVY, "size": 13})]])
# rows 4-6
LH, RH, HW9 = 0.15, 6.83, 6.35
card(LH, 4.75, HW9, 0.55, DS, "Radiologist review set", ["NIH ChestX-ray14 and MIMIC-CXR"], tsize=T, lsize=L_)
card(RH, 4.75, HW9, 0.55, DS, "Montefiore external set", ["20 patients · 20 current radiographs"], tsize=T, lsize=L_)
sw = (HW9 - 2 * 0.2) / 3
for base, items, final, style, flines in [
        (LH, [("NIH", "20 pairs"), ("Earlier MIMIC", "26 pairs"), ("Held-out MIMIC", "20 pairs")],
         "66 unique examination pairs", RE,
         ["Two radiologists · 19 shared pairs", "Verification and additional findings (RQ4)",
          "Interval-change assessment (RQ1)"]),
        (RH, [("Frontal", "18 images"), ("Oblique", "1 image"), ("Decubitus", "1 image")],
         "Exploratory external evaluation", EX,
         ["3 models · 13 conditions", "Single-image finding detection", "No prior examinations available"])]:
    cxs = [base + i * (sw + 0.2) + sw / 2 for i in range(3)]
    tree(base + HW9 / 2, 5.3, cxs, 5.45)
    for i, (t, s_) in enumerate(items):
        card(base + i * (sw + 0.2), 5.45, sw, 0.5, CO, t, [s_], tsize=12, lsize=10.5)
    my = 6.05
    for cx in cxs:
        line(cx, 5.95, cx, my)
    line(min(cxs), my, max(cxs), my)
    line(base + HW9 / 2, my, base + HW9 / 2, 6.15)
    card(base, 6.15, HW9, 0.85, style, final, flines, tsize=T, lsize=L_)
# legend
x = 0.2
for st, lab_ in [(DS, "Dataset"), (CO, "Cohort selection"), (RE, "Research evaluation (RQ1–RQ4)"),
                 (EX, "External evaluation")]:
    rect(x, 7.16, 0.24, 0.18, fill=st[0], border=st[1])
    text(x + 0.27, 7.08, 3.0, 0.32, [[(lab_, {"size": 11, "color": NAVY})]], align=PP_ALIGN.LEFT)
    x += 0.27 + 0.09 * len(lab_) + 0.5

# ======================= slide 10: Figure 3, claim-blinded evidence collection with example (user's layout)
# Radiograph: public NIH ChestX-ray14 00000001_000.png, illustration only. Report text, scores and boxes are
# illustrative, not model outputs.
XRAY = Path((cxr_paths.DATA + "/chestxray14/images/00000001_000.png"))
S.slide = prs.slides.add_slide(prs.slide_layouts[6])
GRNB = RGBColor(0x2E, 0xA0, 0x4A)


def xray(x, y, s, box=None):
    S.slide.shapes.add_picture(str(XRAY), Inches(x), Inches(y), Inches(s), Inches(s))
    text(x + 0.02, y + 0.02, 0.3, 0.25, [[("R", {"bold": True, "color": WHITE, "size": 11})]], align=PP_ALIGN.LEFT)
    if box:   # box as fractions of the image (x1, y1, x2, y2)
        b = S.slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x + box[0] * s), Inches(y + box[1] * s),
                                     Inches((box[2] - box[0]) * s), Inches((box[3] - box[1]) * s))
        b.fill.background()
        b.line.color.rgb = GRNB
        b.line.width = Pt(2.25)
        b.shadow.inherit = False


def bullets(x, y, w, h, items, size=11.5, shape=None, color=GREY):
    """items: list of runs-lists; each item gets a bullet."""
    paras = [[("•  ", {"size": size, "color": color})] + runs for runs in items]
    return text(x, y, w, h, paras, size=size, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, shape=shape)


def ttl(x, y, w, t, sub=None, size=14, color=NAVY):
    paras = [[(t, {"bold": True, "color": color, "size": size})]]
    if sub:
        paras.append([(sub, {"color": color, "size": size - 1.5})])
    text(x, y, w, 0.5 if sub else 0.3, paras, anchor=MSO_ANCHOR.TOP)


EQ = {"italic": True}
BOX_B = (0.12, 0.62, 0.42, 0.9)          # illustrative box: lower part of the image's left side (patient's right)

# row 1: inputs and withheld information
rect(0.25, 0.3, 2.2, 2.3, fill=BLUE, border=BORDER)
ttl(0.25, 0.33, 2.2, "Current radiograph", "(image input)", size=13)
xray(0.6, 0.98, 1.5)
rect(2.6, 0.3, 3.2, 1.3, fill=BLUE, border=BORDER)
ttl(2.6, 0.33, 3.2, "Generated longitudinal report", "(illustrative example)", size=13)
ex = rect(2.75, 0.88, 2.9, 0.62, fill=WHITE, border=BORDER)
text(0, 0, 0, 0, [[("… Moderate right pleural effusion with adjacent atelectasis, mildly increased from the prior "
                    "examination …", {"italic": True, "size": 10.5})]], shape=ex)
line(4.2, 1.6, 4.2, 1.8, color=NAVY, width=1.5, arrow=True)
card(2.6, 1.8, 3.2, 0.8, (BLUE, BORDER, NAVY), "Extract condition names", ["(e.g., pleural effusion, atelectasis)"],
     tsize=13, lsize=11)
rect(5.95, 0.3, 3.3, 2.3, fill=REF[0], border=REF[1])
ttl(5.95, 0.33, 3.3, "Information withheld", "from evidence collection", size=13, color=REF[2])
bullets(6.05, 1.0, 3.15, 1.6, [
    [("Stated presence ", {"bold": True, "color": NAVY}), ("(“moderate right …”)", {})],
    [("Stated side ", {"bold": True, "color": NAVY}), ("(“right”)", {})],
    [("Stated certainty ", {"bold": True, "color": NAVY}), ("(“moderate”, “probable”)", {})],
    [("Not given to CheXagent", {"italic": True, "color": REF[2]})]], size=12.5)

# inputs -> CheXagent (the withheld box is deliberately not connected)
line(1.35, 2.6, 1.35, 2.78)
line(4.2, 2.6, 4.2, 2.78)
line(1.35, 2.78, 4.75, 2.78)
line(4.75, 2.78, 4.75, 2.95, color=NAVY, width=1.5, arrow=True)
chx = rect(0.6, 2.95, 8.3, 0.62, fill=RGBColor(0xCF, 0xE0, 0xF2), border=RGBColor(0x1F, 0x6F, 0xB0), width=1.5)
text(0, 0, 0, 0, [[("CheXagent-2-3B", {"bold": True, "color": NAVY, "size": 16})],
                  [("Claim-blinded evidence collection: current image + condition name", {"color": NAVY, "size": 12})]],
     shape=chx)
line(4.75, 3.57, 4.75, 3.72)
line(2.47, 3.72, 7.07, 3.72)
for cx in (2.47, 7.07):
    line(cx, 3.72, cx, 3.88, color=NAVY, width=1.5, arrow=True)

# presence evidence panel
rect(0.25, 3.88, 4.45, 2.2, fill=SUP[0], border=SUP[1])
ttl(0.25, 3.92, 4.45, "Presence evidence", "(finding-presence assessment)", size=13)
q = rect(0.4, 4.52, 2.0, 0.34, fill=WHITE, border=BORDER)
text(0, 0, 0, 0, [[("Is there pleural effusion?", {"size": 11})]], shape=q)
for i, (a, b) in enumerate([("Answer", "Probability"), ("Yes", "0.86"), ("No", "0.14")]):
    for j, v in enumerate((a, b)):
        c = rect(0.4 + j * 1.0, 4.98 + i * 0.32, 1.0, 0.32, fill=LIGHT if i == 0 else WHITE, border=BORDER,
                 rounded=False)
        text(0, 0, 0, 0, [[(v, {"bold": i == 0, "size": 11, "color": NAVY})]], shape=c)
line(2.45, 5.45, 2.7, 5.45, color=NAVY, width=1.5, arrow=True)
ps = rect(2.72, 4.55, 1.88, 1.4, fill=IND[0], border=IND[1])
text(0, 0, 0, 0, [[("Presence score", {"bold": True, "color": NAVY, "size": 12})],
                  [("p", {"size": 12, **EQ}), ("present", {"size": 8, **EQ}), (" =", {"size": 11})],
                  [("0.86 / (0.86 + 0.14)", {"size": 11})],
                  [("= 0.86", {"bold": True, "color": NAVY, "size": 13})]], shape=ps)

# anatomical evidence panel
rect(4.85, 3.88, 4.4, 2.2, fill=SUP[0], border=SUP[1])
ttl(4.85, 3.92, 4.4, "Anatomical evidence", "(anatomical localization)", size=13)
xray(5.0, 4.45, 1.5, box=BOX_B)
lo = rect(6.65, 4.5, 2.45, 1.45, fill=WHITE, border=BORDER)
text(0, 0, 0, 0, [[("Localization output", {"bold": True, "color": NAVY, "size": 12})]], shape=lo,
     anchor=MSO_ANCHOR.TOP)
bullets(6.72, 4.85, 2.35, 1.05, [[("Bounding box (x", {}), ("1", {"size": 8}), (", y", {}), ("1", {"size": 8}),
                                  (", x", {}), ("2", {"size": 8}), (", y", {}), ("2", {"size": 8}), (")", {})],
                                 [("Anatomical side: ", {}), ("Right", {"bold": True, "color": NAVY})]], size=11)

# merge to collected evidence
for cx in (2.47, 7.07):
    line(cx, 6.08, cx, 6.2)
line(2.47, 6.2, 7.07, 6.2)
line(4.75, 6.2, 4.75, 6.32, color=NAVY, width=1.5, arrow=True)
ev = rect(0.6, 6.32, 8.3, 0.55, fill=IND[0], border=IND[1])
text(0, 0, 0, 0, [[("Evidence collected before comparison with the report", {"bold": True, "color": NAVY, "size": 13})],
                  [("Used for calibrated evidence assessment (RQ3) and radiologist review (RQ4)", {"size": 11})]],
     shape=ev)

# right column: (a) and (b)
line(9.42, 0.3, 9.42, 6.9, dash=True, color=RGBColor(0xB0, 0xB8, 0xC2), width=1)
rect(9.55, 0.3, 3.55, 2.65, fill=LIGHT, border=BORDER)
text(9.65, 0.35, 3.4, 0.35, [[("(a) Presence score calculation", {"bold": True, "color": NAVY, "size": 13})]],
     align=PP_ALIGN.LEFT)
eq = rect(9.75, 0.78, 3.15, 0.55, fill=BLUE, border=BORDER)
text(0, 0, 0, 0, [[("p", {"size": 15, **EQ}), ("present", {"size": 9, **EQ}),
                   (" = P(Yes) / [P(Yes) + P(No)]", {"size": 13, **EQ})]], shape=eq)
bullets(9.65, 1.42, 3.4, 1.5, [
    [("P(Yes): probability that the first answer word is “Yes”", {})],
    [("P(No): probability that it is “No”", {})],
    [("Score from 0 to 1; not a calibrated probability of disease", {})]], size=10.5)
rect(9.55, 3.1, 3.55, 3.8, fill=LIGHT, border=BORDER)
text(9.65, 3.15, 3.4, 0.55, [[("(b) Anatomical localization", {"bold": True, "color": NAVY, "size": 13})],
                             [("(example: pleural effusion)", {"size": 11, "color": NAVY})]], align=PP_ALIGN.LEFT,
     anchor=MSO_ANCHOR.TOP)
xray(10.38, 3.75, 1.9, box=BOX_B)
chk = rect(9.7, 5.75, 3.25, 1.05, fill=WHITE, border=BORDER)
bullets(0, 0, 0, 0, [[("Condition: ", {"bold": True, "color": NAVY}), ("pleural effusion", {})],
                     [("Box: ", {"bold": True, "color": NAVY}), ("(x1, y1, x2, y2)", {})],
                     [("Side: ", {"bold": True, "color": NAVY}),
                      ("box center in the image's left half = patient's right", {})]], size=10.5, shape=chk)

text(0.25, 6.95, 12.85, 0.5, [[
    ("Figure 3. Claim-blinded evidence collection. ", {"bold": True, "size": 10.5}),
    ("CheXagent receives the current radiograph and the condition names taken from the generated report, but not "
     "the report text, stated side, or stated certainty. The report text, scores, and box shown are illustrative, "
     "not model outputs.", {"size": 10.5})]], align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP)

# ======================= slide 11: Figure 4, longitudinal reporting and finding detection (499 NIH pairs)
# Values from experiments/results/edv_trained.md (comparison-language counts, mean AUCs) and
# experiments/results/review_analyses.md (CheXagent alone, MAIRA-2 alone; exploratory). Wilson 95% CIs for panel A.
S.slide = prs.slides.add_slide(prs.slide_layouts[6])
PLAN = RGBColor(0x3F, 0x6E, 0x96)
EXPL = RGBColor(0x9A, 0xA8, 0xBC)
TRACK = RGBColor(0xEC, 0xEF, 0xF3)
GRID = RGBColor(0xDD, 0xE2, 0xE8)
text(0.3, 0.08, 12.73, 0.5, [[("Longitudinal reporting and finding detection (499 NIH prior–current pairs)",
                               {"bold": True, "color": NAVY, "size": 20})]], align=PP_ALIGN.LEFT)


def whisker(x1, x2, y, color, h=0.1):
    line(x1, y, x2, y, color=color, width=1.75)
    for x in (x1, x2):
        line(x, y - h / 2, x, y + h / 2, color=color, width=1.75)


# panel A
rect(0.35, 0.62, 12.63, 1.82, fill=PANEL, border=BORDER)
text(0.5, 0.67, 12, 0.35, [[("A. Reports that use comparison language", {"bold": True, "color": NAVY, "size": 14})]],
     align=PP_ALIGN.LEFT)
AX0, AXW = 3.1, 7.9
for i, (lab_, k, n, lo, hi, col) in enumerate([("Base MedGemma", 3, 499, 0.2, 1.8, EXPL),
                                               ("Fine-tuned MedGemma", 487, 499, 95.8, 98.6, PLAN)]):
    y = 1.1 + i * 0.52
    text(0.5, y - 0.02, 2.5, 0.36, [[(lab_, {"size": 12.5, "color": NAVY})]], align=PP_ALIGN.RIGHT)
    rect(AX0, y, AXW, 0.32, fill=TRACK, border=None, rounded=False)
    rect(AX0, y, max(AXW * k / n, 0.03), 0.32, fill=col, border=None, rounded=False)
    whisker(AX0 + AXW * lo / 100, AX0 + AXW * hi / 100, y + 0.16, NAVY, h=0.2)
    text(AX0 + AXW + 0.1, y - 0.02, 2.0, 0.36, [[(f"{100 * k / n:.1f}%", {"bold": True, "color": NAVY, "size": 12.5}),
                                                 (f"  ({k}/{n}; {lo}–{hi})", {"size": 10.5})]], align=PP_ALIGN.LEFT)
text(AX0, 2.12, AXW + 2, 0.3, [[("Word search for comparison terms (e.g., prior, interval, unchanged, new, worsen). "
                                 "Both models received the prior and current images. Whiskers: 95% CI.",
                                 {"size": 10})]], align=PP_ALIGN.LEFT)

# panel B
rect(0.35, 2.58, 12.63, 4.12, fill=PANEL, border=BORDER)
text(0.5, 2.63, 8, 0.35, [[("B. Mean AUC for identifying conditions", {"bold": True, "color": NAVY, "size": 14})]],
     align=PP_ALIGN.LEFT)
lx = 5.9
for col, nm in ((PLAN, "Planned comparison"), (EXPL, "Exploratory")):
    d = S.slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(lx), Inches(2.74), Inches(0.16), Inches(0.16))
    d.fill.solid(); d.fill.fore_color.rgb = col; d.line.fill.background(); d.shadow.inherit = False
    text(lx + 0.18, 2.65, 2.0, 0.32, [[(nm, {"size": 11, "color": NAVY})]], align=PP_ALIGN.LEFT)
    lx += 2.0
BX0, BXW, LO_, HI_ = 3.3, 7.4, 0.5, 0.9
X = lambda v: BX0 + (v - LO_) / (HI_ - LO_) * BXW
rows = [("Fine-tuned MedGemma", 0.593, 0.571, 0.616, PLAN),
        ("Fine-tuned MedGemma + MAIRA-2", 0.693, 0.655, 0.729, PLAN),
        ("Fine-tuned MedGemma + CheXagent", 0.837, 0.810, 0.862, PLAN),
        ("Base MedGemma", 0.545, 0.532, 0.558, EXPL),
        ("Base MedGemma + CheXagent", 0.835, 0.809, 0.860, EXPL),
        ("MAIRA-2 alone", 0.667, 0.624, 0.707, EXPL),
        ("CheXagent alone", 0.840, 0.813, 0.865, EXPL)]
top, step = 3.15, 0.43
bottom = top + step * (len(rows) - 1)
for t in (0.5, 0.6, 0.7, 0.8, 0.9):
    line(X(t), top - 0.2, X(t), bottom + 0.2, color=GRID, width=0.75, dash=t == 0.5)
    text(X(t) - 0.3, bottom + 0.22, 0.6, 0.28, [[(f"{t:.1f}", {"size": 11})]])
text(BX0, bottom + 0.48, BXW, 0.28, [[("Mean AUC (0.5 = chance)", {"size": 11.5, "color": NAVY})]])
text(X(0.9) + 0.25, top - 0.42, 2.1, 0.28, [[("Mean AUC (95% CI)", {"bold": True, "size": 10.5, "color": NAVY})]],
     align=PP_ALIGN.LEFT)
for i, (lab_, v, lo, hi, col) in enumerate(rows):
    y = top + i * step
    if i == 3:
        line(0.5, y - step / 2, 12.85, y - step / 2, color=GRID, width=0.75)
    text(0.45, y - 0.16, BX0 - 0.6, 0.32, [[(lab_, {"size": 12, "color": NAVY})]], align=PP_ALIGN.RIGHT)
    whisker(X(lo), X(hi), y, col)
    d = S.slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(X(v) - 0.09), Inches(y - 0.09), Inches(0.18), Inches(0.18))
    d.fill.solid(); d.fill.fore_color.rgb = col; d.line.color.rgb = WHITE; d.line.width = Pt(1.5)
    d.shadow.inherit = False
    text(X(0.9) + 0.25, y - 0.15, 2.1, 0.3, [[(f"{v:.3f} ({lo:.3f}, {hi:.3f})", {"size": 11})]], align=PP_ALIGN.LEFT)

text(0.35, 6.75, 12.63, 0.7, [[
    ("Figure 4. ", {"bold": True, "size": 10.5}),
    ("Mean AUC over the nine conditions with at least 10 positive images; 95% CIs from 2,000 bootstrap resamples. "
     "Combined scores average the report score (1 stated, 0.5 possible, 0 not stated) with the checker's percentile "
     "rank. CheXagent's score used the prior and current images. CheXagent alone and the report combined with "
     "CheXagent performed almost the same (difference −0.003; 95% CI: −0.008, +0.004).", {"size": 10.5})]],
     align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP)

# ======================= slide 12: Figure 5, laterality test (VinDr-CXR, 153 unilateral findings)
# Counts recomputed from results/vindr_grounding_{chexagent,maira2}.jsonl with the amendment's box_sides rule; they
# match results/vindr_grounding_amendment.md. Wilson 95% CIs. LR+ and CIs from vindr_grounding_amendment.md.
# Panel C: real readings for the first case in vindr_grounding_cases.json (image 009d4c31..., right pleural effusion),
# not chosen for appearance. VinDr-CXR image: check the dataset licence before publication.
import io  # noqa: E402
import math  # noqa: E402
from PIL import Image  # noqa: E402

S.slide = prs.slides.add_slide(prs.slide_layouts[6])
FREE = RGBColor(0x3F, 0x6E, 0x96)
WRONGP = RGBColor(0xC2, 0x6B, 0x63)
text(0.3, 0.08, 12.73, 0.5, [[("Effect of naming a side on localization (VinDr-CXR, 153 one-sided findings)",
                               {"bold": True, "color": NAVY, "size": 20})]], align=PP_ALIGN.LEFT)


def dot(x, y, col, d=0.18):
    s = S.slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x - d / 2), Inches(y - d / 2), Inches(d), Inches(d))
    s.fill.solid(); s.fill.fore_color.rgb = col; s.line.color.rgb = WHITE; s.line.width = Pt(1.5)
    s.shadow.inherit = False


# panel A: boxes on the opposite side
rect(0.35, 0.62, 6.25, 3.05, fill=PANEL, border=BORDER)
text(0.5, 0.66, 6, 0.35, [[("A. Boxes on the opposite side", {"bold": True, "color": NAVY, "size": 14})]],
     align=PP_ALIGN.LEFT)
lx = 0.55
for col, nm in ((FREE, "No side named"), (WRONGP, "Wrong side named")):
    rect(lx, 1.1, 0.2, 0.16, fill=col, border=None, rounded=False)
    text(lx + 0.23, 1.02, 1.9, 0.3, [[(nm, {"size": 11, "color": NAVY})]], align=PP_ALIGN.LEFT)
    lx += 2.0
PA0, PAW = 1.55, 2.9
for i, (m, rows_) in enumerate([("CheXagent", [(22, 10, 21, FREE, "14%", "20 of 22 spanned both sides"),
                                               (131, 79, 90, WRONGP, "86%", None)]),
                                ("MAIRA-2", [(63, 34, 49, FREE, "41%", "14 of 63 spanned both sides"),
                                             (152, 96, 100, WRONGP, "99%", None)])]):
    y0 = 1.5 + i * 1.0
    text(0.5, y0 + 0.08, 1.0, 0.5, [[(m, {"bold": True, "color": NAVY, "size": 12.5})]], align=PP_ALIGN.LEFT)
    for j, (k, lo, hi, col, lab_, note) in enumerate(rows_):
        y = y0 + j * 0.36
        rect(PA0, y, PAW, 0.26, fill=TRACK, border=None, rounded=False)
        rect(PA0, y, PAW * k / 153, 0.26, fill=col, border=None, rounded=False)
        whisker(PA0 + PAW * lo / 100, PA0 + PAW * hi / 100, y + 0.13, NAVY, h=0.16)
        t = [(f"{lab_} ", {"bold": True, "color": NAVY, "size": 11.5}), (f"({k}/153)", {"size": 9.5})]
        if note:
            t.append((f" · {note}", {"size": 9.5}))
        text(PA0 + PAW + 0.05, y - 0.04, 6.45 - PAW - PA0, 0.34, [t], align=PP_ALIGN.LEFT)
text(0.5, 3.48 - 0.32, 6.0, 0.5, [[("A box covering both sides counts as opposite side. Whiskers: 95% CI.",
                                    {"size": 9.5})]], align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP)

# panel B: side-free likelihood ratio, log scale
rect(6.75, 0.62, 6.23, 3.05, fill=PANEL, border=BORDER)
text(6.9, 0.66, 6, 0.6, [[("B. Does the box find the correct side when no side is named?",
                           {"bold": True, "color": NAVY, "size": 14})],
                         [("Positive likelihood ratio for the correct side (planned primary measure)",
                           {"size": 11, "color": NAVY})]], align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP)
LB0, LBW, LLO, LHI = 8.2, 3.7, 0.5, 20.0
LX_ = lambda v: LB0 + (math.log(v) - math.log(LLO)) / (math.log(LHI) - math.log(LLO)) * LBW
for t in (0.5, 1, 2, 5, 10, 20):
    line(LX_(t), 1.55, LX_(t), 2.75, color=GRID if t != 1 else RGBColor(0x55, 0x55, 0x55), width=0.75 if t != 1 else 1,
         dash=t == 1)
    text(LX_(t) - 0.3, 2.78, 0.6, 0.26, [[(f"{t:g}", {"size": 10.5})]])
text(LB0, 3.02, LBW, 0.26, [[("Likelihood ratio (log scale; 1 = no information)", {"size": 10.5, "color": NAVY})]])
for i, (m, v, lo, hi, note) in enumerate([("CheXagent", 6.73, 4.78, 10.52, "151 vs 22 of 153"),
                                          ("MAIRA-2", 1.31, 0.99, 1.80, "83 vs 63 of 153")]):
    y = 1.85 + i * 0.6
    text(6.85, y - 0.2, 1.35, 0.4, [[(m, {"bold": True, "color": NAVY, "size": 12.5})]], align=PP_ALIGN.RIGHT)
    whisker(LX_(lo), LX_(hi), y, FREE)
    dot(LX_(v), y, FREE)
    text(LX_(hi) + 0.08, y - 0.17, 1.6, 0.34, [[(f"{v:.2f} ({lo:.2f}, {hi:.2f})", {"size": 10.5})]],
         align=PP_ALIGN.LEFT)
text(6.9, 3.3, 5.95, 0.34, [[("Planned rule: informative if the lower 95% bound is above 1. "
                              "CheXagent: yes. MAIRA-2: no.", {"size": 10})]], align=PP_ALIGN.LEFT)

# panel C: one real case
rect(0.35, 3.8, 12.63, 3.1, fill=PANEL, border=BORDER)
text(0.5, 3.84, 12.3, 0.35, [[("C. Example case: right pleural effusion (first case in the test set, not chosen "
                               "for appearance)", {"bold": True, "color": NAVY, "size": 14})]], align=PP_ALIGN.LEFT)
with Image.open((cxr_paths.DATA + r"\vindr-cxr-kaggle-derived\png_test\009d4c31ebf87e51c5c8c160a4bd8006.png")) as im:
    im = im.convert("L")
    im.thumbnail((600, 600))
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    asp = im.size[0] / im.size[1]
TRUTH = [12.17, 15.50, 45.94, 83.94]          # first of the three readers' boxes (all three are on the right)
EXB = {("CheXagent", "No side named"): [10, 20, 47, 85], ("CheXagent", "Correct side named"): [9, 18, 47, 85],
       ("CheXagent", "Wrong side named"): [76, 74, 90, 86],
       ("MAIRA-2", "No side named"): [59.5, 56.2, 90.5, 86.8], ("MAIRA-2", "Correct side named"): [11.5, 47.6, 44.5, 82.9],
       ("MAIRA-2", "Wrong side named"): [60.5, 54.3, 91.5, 86.8]}
IH = 2.05
IW = IH * asp
gap = (12.63 - 0.3 - 6 * IW - 0.35) / 5
x = 0.5
for gi, m in enumerate(("CheXagent", "MAIRA-2")):
    gx = x
    for cond in ("No side named", "Correct side named", "Wrong side named"):
        buf.seek(0)
        S.slide.shapes.add_picture(buf, Inches(x), Inches(4.55), Inches(IW), Inches(IH))
        for bx, col, dsh, wd in ((TRUTH, RGBColor(0xF2, 0xC1, 0x4E), True, 1.5), (EXB[(m, cond)], None, False, 2.25)):
            right_side = (bx[0] + bx[2]) / 2 < 50
            c = col or (GRNB if right_side else RGBColor(0xE0, 0x3C, 0x31))
            b = S.slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x + bx[0] / 100 * IW), Inches(4.55 + bx[1] / 100 * IH),
                                         Inches((bx[2] - bx[0]) / 100 * IW), Inches((bx[3] - bx[1]) / 100 * IH))
            b.fill.background(); b.line.color.rgb = c; b.line.width = Pt(wd); b.shadow.inherit = False
            if dsh:
                b.line.dash_style = MSO_LINE_DASH_STYLE.DASH
        text(x - 0.1, 6.62, IW + 0.2, 0.26, [[(cond, {"size": 10.5, "color": NAVY})]])
        x += IW + gap
    text(gx, 4.2, 3 * IW + 2 * gap, 0.3, [[(m, {"bold": True, "color": NAVY, "size": 13})]])
    x += 0.35 - gap if gi == 0 else 0
line(0.5 + 3 * IW + 2 * gap + (0.35 + gap) / 2 - 0.0, 4.25, 0.5 + 3 * IW + 2 * gap + (0.35 + gap) / 2, 6.85,
     color=GRID, width=1)
text(0.35, 6.95, 12.63, 0.5, [[
    ("Figure 5. ", {"bold": True, "size": 10.5}),
    ("Dashed yellow: a radiologist's box (patient's right). Model box: green = patient's right (correct), red = "
     "patient's left (wrong). In panel C, CheXagent found the correct side without a side in the prompt; MAIRA-2 did "
     "not. Both models moved to the wrong side when the prompt named it.", {"size": 10.5})]],
     align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP)

OUT.parent.mkdir(parents=True, exist_ok=True)
if OUT.exists():
    raise SystemExit(f"{OUT} exists; not overwriting")
prs.save(OUT)
print(OUT)
