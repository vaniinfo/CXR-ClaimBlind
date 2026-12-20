"""One editable PowerPoint slide: study datasets and cohort selection (native shapes and lines, light theme).

Counts are the ones used in the manuscript draft (NIH 5,000 / 3,500 / 1,500 / 499 pairs; VinDr 3,000 / 153;
radiologist review 66 pairs = 20 NIH + 26 earlier MIMIC-CXR + 20 held-out MIMIC-CXR, 19 shared; Montefiore 20).
No patient data. Writes a new time-stamped file; never overwrites.

    python experiments/study_flow_slide.py      (needs python-pptx)
"""
import time
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

OUT = Path(__file__).resolve().parent / "results" / "figures" / f"study_flow_slide_{time.strftime('%Y%m%d-%H%M%S')}.pptx"

NAVY = RGBColor(0x1F, 0x3A, 0x56)
GREY = RGBColor(0x4A, 0x55, 0x63)
LINE = RGBColor(0x8A, 0x9B, 0xB0)
STYLE = {  # fill, border, title colour
    "title": (RGBColor(0x24, 0x45, 0x63), RGBColor(0x24, 0x45, 0x63), RGBColor(0xFF, 0xFF, 0xFF)),
    "data": (RGBColor(0xD6, 0xE3, 0xF0), LINE, NAVY),
    "sub": (RGBColor(0xF1, 0xF4, 0xF8), LINE, NAVY),
    "result": (RGBColor(0xDD, 0xEE, 0xE6), RGBColor(0x6F, 0xA5, 0x8A), RGBColor(0x1E, 0x5C, 0x40)),
    "explore": (RGBColor(0xF6, 0xEE, 0xDC), RGBColor(0xC9, 0xA9, 0x6A), RGBColor(0x7A, 0x5A, 0x1E)),
}

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
slide = prs.slides.add_slide(prs.slide_layouts[6])  # blank


def box(x, y, w, h, title, lines=(), kind="data", tsize=15, lsize=11.5):
    fill, border, tcol = STYLE[kind]
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.adjustments[0] = 0.08
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    s.line.color.rgb = border
    s.line.width = Pt(1)
    s.shadow.inherit = False
    tf = s.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for m in ("margin_left", "margin_right"):
        setattr(tf, m, Inches(0.06))
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = title
    r.font.size, r.font.bold, r.font.name = Pt(tsize), True, "Calibri"
    r.font.color.rgb = tcol
    for text in lines:
        q = tf.add_paragraph()
        q.alignment = PP_ALIGN.CENTER
        r = q.add_run()
        r.text = text
        r.font.size, r.font.name = Pt(lsize), "Calibri"
        r.font.color.rgb = tcol if kind in ("result", "explore", "title") else GREY
    return s


def line(x1, y1, x2, y2, dash=False, color=LINE, width=1.25):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color
    c.line.width = Pt(width)
    if dash:
        c.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    return c


def tree(parent_x, parent_bottom, child_xs, child_top):
    """Elbow lines from one parent to children: down, across, down."""
    mid = (parent_bottom + child_top) / 2
    line(parent_x, parent_bottom, parent_x, mid)
    if len(child_xs) > 1:
        line(min(child_xs), mid, max(child_xs), mid)
    for cx in child_xs:
        line(cx, mid, cx, child_top)


def merge(child_xs, child_bottom, target_x, target_top):
    mid = (child_bottom + target_top) / 2
    for cx in child_xs:
        line(cx, child_bottom, cx, mid)
    line(min(child_xs), mid, max(child_xs), mid)
    line(target_x, mid, target_x, target_top)


LX, RX, CW, G = 0.45, 6.88, 6.0, 0.15          # left/right column x, column width, gap
LC, RC = LX + CW / 2, RX + CW / 2               # column centres
HW = (CW - G) / 2                               # half-width box
TW = (CW - 2 * G) / 3                           # third-width box

# Title
box(4.67, 0.2, 4.0, 0.55, "Study datasets and cohort selection", kind="title", tsize=18)
tree(6.667, 0.75, [LC, RC], 1.0)

# Row 1
box(LX, 1.0, CW, 0.7, "NIH ChestX-ray14", ["5,000 images · 5,000 patients"])
box(RX, 1.0, CW, 0.7, "VinDr-CXR", ["3,000 radiographs · 3 annotators per image"])

# Row 2
dev_c, test_c = LX + HW / 2, LX + HW + G + HW / 2
tree(LC, 1.7, [dev_c, test_c], 1.98)
box(LX, 1.98, HW, 0.75, "Development set", ["3,500 images", "Evidence calibration"], kind="sub", tsize=14)
box(LX + HW + G, 1.98, HW, 0.75, "Test set", ["1,500 images", "Finding detection"], kind="sub", tsize=14)
line(RC, 1.7, RC, 1.98)
box(RX, 1.98, CW, 0.75, "Unilateral finding selection",
    ["Exclude bilateral and conflicting annotations", "153 unilateral findings"], kind="sub", tsize=14)

# Row 3
line(test_c, 2.73, test_c, 2.98)
box(LX + HW + G, 2.98, HW, 0.95, "499 prior–current pairs",
    ["Longitudinal reporting (RQ1)", "Finding discrimination (RQ2)"], kind="result", tsize=14)
line(RC, 2.73, RC, 2.98)
box(RX, 2.98, CW, 0.95, "Controlled laterality experiment (RQ3)",
    ["Correct side · Incorrect side · No side", "CheXagent and MAIRA-2"], kind="result", tsize=14)

# Separator
line(LX, 4.03, RX + CW, 4.03, dash=True, color=RGBColor(0x9A, 0xA5, 0xB1), width=1)
lab = slide.shapes.add_textbox(Inches(4.67), Inches(4.04), Inches(4.0), Inches(0.32))
lab.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
r = lab.text_frame.paragraphs[0].add_run()
r.text = "Clinical and external evaluation"
r.font.size, r.font.bold, r.font.name = Pt(13), True, "Calibri"
r.font.color.rgb = NAVY

# Row 4
box(LX, 4.38, CW, 0.6, "Radiologist review set", ["NIH ChestX-ray14 and MIMIC-CXR"])
box(RX, 4.38, CW, 0.6, "Montefiore external set", ["20 patients · 20 current radiographs"])

# Row 5
lxs = [LX + i * (TW + G) + TW / 2 for i in range(3)]
rxs = [RX + i * (TW + G) + TW / 2 for i in range(3)]
tree(LC, 4.98, lxs, 5.15)
tree(RC, 4.98, rxs, 5.15)
for i, (t, s) in enumerate([("NIH", "20 pairs"), ("Earlier MIMIC", "26 pairs"), ("Held-out MIMIC", "20 pairs")]):
    box(LX + i * (TW + G), 5.15, TW, 0.58, t, [s], kind="sub", tsize=13, lsize=11)
for i, (t, s) in enumerate([("Frontal", "18 images"), ("Oblique", "1 image"), ("Decubitus", "1 image")]):
    box(RX + i * (TW + G), 5.15, TW, 0.58, t, [s], kind="sub", tsize=13, lsize=11)

# Row 6
merge(lxs, 5.73, LC, 5.9)
merge(rxs, 5.73, RC, 5.9)
box(LX, 5.9, CW, 1.05, "66 unique examination pairs",
    ["Two radiologists · 19 shared pairs", "Verification and additional findings (RQ4)",
     "Interval-change assessment (RQ1)"], kind="result", tsize=14, lsize=11)
box(RX, 5.9, CW, 1.05, "Exploratory external evaluation",
    ["6 models · 13 conditions", "Single-image finding detection", "No prior examinations available"],
    kind="explore", tsize=14, lsize=11)

# Color legend
line(LX, 7.03, RX + CW, 7.03, color=RGBColor(0xC8, 0xD0, 0xD9), width=0.75)
x = LX
for kind, label in [("data", "Dataset"), ("sub", "Cohort selection"), ("result", "Research evaluation"),
                    ("explore", "External evaluation")]:
    fill, border, _ = STYLE[kind]
    sw = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(7.12), Inches(0.24), Inches(0.2))
    sw.fill.solid()
    sw.fill.fore_color.rgb = fill
    sw.line.color.rgb = border
    sw.line.width = Pt(1)
    sw.shadow.inherit = False
    t = slide.shapes.add_textbox(Inches(x + 0.28), Inches(7.05), Inches(2.4), Inches(0.32))
    t.text_frame.margin_left = Inches(0.02)
    r = t.text_frame.paragraphs[0].add_run()
    r.text = label
    r.font.size, r.font.name = Pt(12), "Calibri"
    r.font.color.rgb = NAVY
    x += 0.28 + 0.1 + 0.085 * len(label) + 0.35

OUT.parent.mkdir(parents=True, exist_ok=True)
if OUT.exists():
    raise SystemExit(f"{OUT} exists; not overwriting")
prs.save(OUT)
print(OUT)
