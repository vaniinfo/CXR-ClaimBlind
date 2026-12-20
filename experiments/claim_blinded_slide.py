"""One editable PowerPoint slide: 3.5 Claim-blinded evidence collection (native shapes, text and lines).

Content follows the code, not the earlier draft figure:
- CheXagent presence score: P(Yes) / (P(Yes) + P(No)) for the first answer token ("Is there {condition}?").
- Box side (medrax/tools/medgemma.py describe_location): "both sides" if the box's left edge < 40% and right edge
  > 60% of image width; otherwise the box centre decides (left half of the image = patient's right).
- MAIRA-2: P(S+) / (P(S+) + P(S-)), S+ = "There is {a} {condition}.", S- = "There is no {condition}.",
  teacher-forced after its standard report prompt.
Radiograph: NIH ChestX-ray14 00000001_000.png (public dataset), illustration only. No restricted data.
Writes a new time-stamped file; never overwrites.

    python experiments/claim_blinded_slide.py      (needs python-pptx)
"""
import sys as _sys, pathlib as _pathlib  # noqa: E401
_root = str(_pathlib.Path(__file__).resolve().parents[1])  # repository root, for medrax.paths
_root in _sys.path or _sys.path.append(_root)
from medrax import paths as cxr_paths  # noqa: E402  machine-specific locations (see .env.example)
import time
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

OUT = Path(__file__).resolve().parent / "results" / "figures" / f"claim_blinded_slide_{time.strftime('%Y%m%d-%H%M%S')}.pptx"
XRAY = Path((cxr_paths.DATA + "/chestxray14/images/00000001_000.png"))

NAVY = RGBColor(0x1F, 0x3A, 0x56)
GREY = RGBColor(0x40, 0x48, 0x52)
BORDER = RGBColor(0x8A, 0x9B, 0xB0)
PANEL = RGBColor(0xF7, 0xF9, 0xFC)
HEAD = RGBColor(0xE3, 0xEB, 0xF4)
BLUE = RGBColor(0xDC, 0xE7, 0xF3)
GREEN = RGBColor(0xDF, 0xF0, 0xE4)
GREEN_B = RGBColor(0x6F, 0xA5, 0x8A)
RED = RGBColor(0xF8, 0xE1, 0xDF)
RED_B = RGBColor(0xC9, 0x8A, 0x84)
DARKRED = RGBColor(0xA3, 0x22, 0x1C)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
slide = prs.slides.add_slide(prs.slide_layouts[6])


def rect(x, y, w, h, fill=WHITE, border=BORDER, rounded=True, width=1.0):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE,
                               Inches(x), Inches(y), Inches(w), Inches(h))
    if rounded:
        s.adjustments[0] = 0.06
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if border is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = border
        s.line.width = Pt(width)
    s.shadow.inherit = False
    return s


def text(x, y, w, h, runs, size=12, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, shape=None):
    """runs: list of paragraphs; each paragraph a list of (text, dict(bold, italic, color, size, font))."""
    tb = shape if shape is not None else slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.06)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    for i, para in enumerate(runs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        for t, st in para:
            r = p.add_run()
            r.text = t
            r.font.size = Pt(st.get("size", size))
            r.font.bold = st.get("bold", False)
            r.font.italic = st.get("italic", False)
            r.font.name = st.get("font", "Calibri")
            r.font.color.rgb = st.get("color", GREY)
    return tb


def line(x1, y1, x2, y2, color=BORDER, width=1.25, dash=False, arrow=False):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color
    c.line.width = Pt(width)
    if dash:
        c.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    if arrow:  # arrowhead at the end point
        ln = c.line._get_or_add_ln()
        tail = ln.makeelement("{http://schemas.openxmlformats.org/drawingml/2006/main}tailEnd",
                              {"type": "triangle", "w": "med", "len": "med"})
        ln.append(tail)
    return c


def down_arrow(x, y1, y2):
    line(x, y1, x, y2, color=NAVY, width=1.5, arrow=True)


def fraction(x, y, w, h, lhs, num, den, tag=None):
    rect(x, y, w, h, fill=WHITE)
    M = {"font": "Cambria Math", "italic": True, "color": NAVY, "size": 16}
    text(x + 0.1, y, 0.55, h, [[(lhs, M)]])
    fx, fw = x + 0.65, w - (1.25 if tag else 0.8)
    text(fx, y + 0.04, fw, h / 2 - 0.04, [[(num, M)]], anchor=MSO_ANCHOR.BOTTOM)
    line(fx + 0.1, y + h / 2, fx + fw - 0.1, y + h / 2, color=NAVY, width=1.0)
    text(fx, y + h / 2, fw, h / 2 - 0.04, [[(den, M)]], anchor=MSO_ANCHOR.TOP)
    if tag:
        text(x + w - 0.55, y, 0.5, h, [[(tag, {"color": NAVY, "size": 14})]])


def bullets(x, y, w, h, items, size=11.5):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.04)
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(3)
        for t, st in [("•  ", {})] + it:
            r = p.add_run()
            r.text = t
            r.font.size, r.font.name = Pt(size), st.get("font", "Calibri")
            r.font.italic = st.get("italic", False)
            r.font.color.rgb = GREY


def panel(x, y, w, h, title, head_fill=HEAD):
    rect(x, y, w, h, fill=PANEL, rounded=False)
    hd = rect(x, y, w, 0.42, fill=head_fill, border=None, rounded=False)
    text(0, 0, 0, 0, [[(title, {"bold": True, "color": NAVY, "size": 15})]], align=PP_ALIGN.LEFT, shape=hd)
    hd.text_frame.margin_left = Inches(0.15)


def emoji(x, y, w, h, ch, size=28):
    text(x, y, w, h, [[(ch, {"font": "Segoe UI Emoji", "size": size, "color": NAVY})]])


B = {"bold": True, "color": NAVY}
I_ = {"font": "Cambria Math", "italic": True}

# ---- title
text(0.3, 0.12, 9, 0.5, [[("3.5 Claim-blinded evidence collection", {"bold": True, "color": NAVY, "size": 24})]],
     align=PP_ALIGN.LEFT)

# ---- inputs
rect(0.35, 0.72, 4.25, 2.1, fill=WHITE)
text(0.45, 0.76, 2, 0.35, [[("Inputs", {"bold": True, "color": NAVY, "size": 15})]], align=PP_ALIGN.LEFT)
slide.shapes.add_picture(str(XRAY), Inches(0.7), Inches(1.12), Inches(1.2), Inches(1.2))
text(0.4, 2.33, 1.8, 0.45, [[("Current radiograph", {"color": NAVY, "size": 12})], [("(used)", {"size": 11})]])
line(2.3, 1.15, 2.3, 2.7, color=RGBColor(0xC8, 0xD0, 0xD9), width=0.75)
emoji(2.85, 1.05, 0.7, 0.65, "📄", 34)
emoji(3.35, 1.3, 0.55, 0.5, "🔒", 20)
text(2.35, 1.72, 2.2, 1.05, [[("Generated report ", {"color": NAVY, "size": 12}),
                              ("(withheld)", {"color": DARKRED, "size": 12})],
                             [("No report text or stated side;", {"size": 10})],
                             [("only the condition name is passed", {"size": 10})]])

# ---- arrow to CheXagent
line(4.62, 1.77, 5.05, 1.77, color=NAVY, width=2, arrow=True)
cx = rect(5.1, 1.02, 2.45, 1.5, fill=BLUE, border=NAVY, width=1.25)
emoji(5.1, 1.05, 2.45, 0.5, "🤖", 24)
text(5.1, 1.5, 2.45, 1.0, [[("CheXagent", {"bold": True, "color": NAVY, "size": 17})],
                           [("image-based evidence,", {"size": 11})], [("claim-blinded", {"size": 11})]])

# ---- branch to the two uses
line(7.55, 1.77, 7.8, 1.77, color=NAVY, width=1.5)
line(7.8, 1.2, 7.8, 2.32, color=NAVY, width=1.5)
line(7.8, 1.2, 8.05, 1.2, color=NAVY, width=1.5, arrow=True)
line(7.8, 2.32, 8.05, 2.32, color=NAVY, width=1.5, arrow=True)
rect(8.08, 0.72, 4.9, 0.98, fill=BLUE)
emoji(8.12, 0.8, 0.7, 0.8, "☑️", 24)
text(8.8, 0.76, 4.15, 0.9, [[("Claim-blinded verification", {"bold": True, "color": NAVY, "size": 15})],
                           [("Assess each condition stated in the generated report,", {"size": 11})],
                           [("using only the condition name and the current image", {"size": 11})]],
     align=PP_ALIGN.LEFT)
rect(8.08, 1.84, 4.9, 0.98, fill=GREEN, border=GREEN_B)
emoji(8.12, 1.92, 0.7, 0.8, "🔍", 24)
text(8.8, 1.88, 4.15, 0.9, [[("Report-independent screening", {"bold": True, "color": NAVY, "size": 15})],
                           [("Assess the same 13 conditions on every image,", {"size": 11})],
                           [("whatever the report says (possible additional findings)", {"size": 11})]],
     align=PP_ALIGN.LEFT)

# ---- panel A: presence scoring
PX, PW, PY, PH = [0.35, 4.6, 8.85], 4.1, 2.98, 3.5
x = PX[0]
panel(x, PY, PW, PH, "A. Finding-presence scoring (CheXagent)")
p = rect(x + 0.4, 3.52, PW - 0.8, 0.42, fill=WHITE)
text(0, 0, 0, 0, [[("Prompt:  ", B), ("“Is there {condition}?”", {"color": NAVY})]], shape=p, size=13)
down_arrow(x + PW / 2, 3.95, 4.13)
yes = rect(x + 0.6, 4.15, (PW - 1.2) / 2, 0.36, fill=GREEN, border=GREEN_B, rounded=False)
text(0, 0, 0, 0, [[("P(Yes)", {"color": NAVY})]], shape=yes, size=13)
no = rect(x + 0.6 + (PW - 1.2) / 2, 4.15, (PW - 1.2) / 2, 0.36, fill=RED, border=RED_B, rounded=False)
text(0, 0, 0, 0, [[("P(No)", {"color": NAVY})]], shape=no, size=13)
down_arrow(x + PW / 2, 4.52, 4.7)
fraction(x + 0.4, 4.72, PW - 0.8, 0.78, "p =", "P(Yes)", "P(Yes) + P(No)", tag="(1)")
bullets(x + 0.15, 5.58, PW - 0.3, 0.86, [
    [("p", I_), (" is a presence score: the model’s preference for “Yes” as its first answer word.", {})],
    [("It is not a calibrated probability that the condition is present.", {})]])

# ---- panel B: localization
x = PX[1]
panel(x, PY, PW, PH, "B. Anatomical localization (CheXagent)")
p = rect(x + 0.3, 3.5, PW - 0.6, 0.5, fill=WHITE)
text(0, 0, 0, 0, [[("Prompt:  ", B), ("“Please locate the following phrase: {condition}”", {"color": NAVY})]],
     shape=p, size=12)
down_arrow(x + 1.05, 4.0, 4.12)
IX, IY, IS = x + 0.15, 4.12, 1.55
slide.shapes.add_picture(str(XRAY), Inches(IX), Inches(IY), Inches(IS), Inches(IS))
for frac in (0.4, 0.6):
    line(IX + IS * frac, IY, IX + IS * frac, IY + IS, color=RGBColor(0xF2, 0xC1, 0x4E), width=1, dash=True)
text(IX, IY - 0.02, 0.35, 0.3, [[("R", {"bold": True, "color": WHITE, "size": 13})]])
text(IX + IS - 0.35, IY - 0.02, 0.35, 0.3, [[("L", {"bold": True, "color": WHITE, "size": 13})]])
text(IX + IS * 0.4 - 0.3, IY + IS - 0.27, 0.6, 0.25, [[("40%", {"color": WHITE, "size": 9})]])
text(IX + IS * 0.6 - 0.3, IY + IS - 0.27, 0.6, 0.25, [[("60%", {"color": WHITE, "size": 9})]])
bx = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(IX + IS * 0.66), Inches(IY + IS * 0.42),
                            Inches(IS * 0.2), Inches(IS * 0.24))
bx.fill.background()
bx.line.color.rgb = RGBColor(0x5C, 0xD6, 0x5C)
bx.line.width = Pt(2)
rule = rect(x + 1.8, 4.12, PW - 1.92, IS, fill=BLUE)
text(0, 0, 0, 0, [[("Side assignment", B)],
                  [("Both sides: ", B), ("box spans from left of 40% to right of 60% of width", {})],
                  [("Otherwise, by box center:", B)],
                  [("left half → patient’s right", {})],
                  [("right half → patient’s left", {})]],
     shape=rule, size=10, align=PP_ALIGN.LEFT)
rule.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
bullets(x + 0.15, 5.72, PW - 0.3, 0.72, [
    [("No side in the prompt, except in the side-named arms of the laterality test.", {})],
    [("Used only to check side, not size or extent.", {})]], size=10.5)

# ---- panel C: MAIRA-2
x = PX[2]
panel(x, PY, PW, PH, "C. MAIRA-2 comparison (finding presence)")
sp = rect(x + 0.4, 3.48, PW - 0.8, 0.36, fill=GREEN, border=GREEN_B)
text(0, 0, 0, 0, [[("S", {"color": NAVY}), ("+", {"color": NAVY, "size": 9}),
                   (":  “There is {a} {condition}.”", {"color": NAVY})]], shape=sp, size=13)
sn = rect(x + 0.4, 3.88, PW - 0.8, 0.36, fill=RED, border=RED_B)
text(0, 0, 0, 0, [[("S", {"color": NAVY}), ("−", {"color": NAVY, "size": 9}),
                   (":  “There is no {condition}.”", {"color": NAVY})]], shape=sn, size=13)
down_arrow(x + PW / 2, 4.25, 4.38)
cm = rect(x + 0.4, 4.4, PW - 0.8, 0.48, fill=WHITE)
text(0, 0, 0, 0, [[("Likelihood of each sentence after the", {"color": NAVY})],
                  [("standard report prompt (teacher forcing)", {"color": NAVY})]], shape=cm, size=11.5)
down_arrow(x + PW / 2, 4.89, 5.0)
fraction(x + 0.4, 5.02, PW - 0.8, 0.66, "p =", "L(S+)", "L(S+) + L(S−)", tag="(2)")
bullets(x + 0.15, 5.72, PW - 0.3, 0.72, [
    [("L(S)", I_), (": MAIRA-2’s likelihood of the sentence (it has no question mode).", {})],
    [("Same form as (1); also not a calibrated probability.", {})]], size=10.5)

# ---- conditions bar
bar = rect(0.35, 6.62, 12.63, 0.7, fill=WHITE)
lab = rect(0.35, 6.62, 4.0, 0.7, fill=BLUE, border=None)
text(0, 0, 0, 0, [[("Conditions used for report-independent screening (13)", {"bold": True, "color": NAVY})]],
     shape=lab, size=13)
line(4.45, 6.72, 4.45, 7.22, color=BORDER, width=0.75)
text(4.55, 6.62, 8.35, 0.7, [[("Cardiomegaly, pleural effusion, pneumothorax, consolidation, pulmonary edema, "
                               "atelectasis, pneumonia, infiltration, emphysema, nodule, mass, fibrosis, and "
                               "pleural thickening.", {})]], size=12, align=PP_ALIGN.LEFT)

OUT.parent.mkdir(parents=True, exist_ok=True)
if OUT.exists():
    raise SystemExit(f"{OUT} exists; not overwriting")
prs.save(OUT)
print(OUT)
