"""Manuscript draft (Word), revision 18 (2026-12-07): final editorial and language review (plain American English, main text shortened, implementation details moved to the supplement, Figure 1 with drawn illustrations). Earlier revision 17 notes: reorganized around the four-step framework (RQ1-RQ4), original title restored, new Figure 1. Earlier revision 16 notes: Montefiore removed, VinDr examples replaced by a schematic,
framing and length revised. Built on revision 15; earlier notes follow.
Revision 14 notes follow.

Applies the corrections of experiments/results/evidence_engine_audit_final_report_20261207.md (Section 7) and
reports Evidence Engine likelihood ratios with score intervals from
experiments/results/engine_lr_score_intervals_20261207-182106.md. No experiment is run. Figures are written to a
new dated folder (results/figures/manuscript_v14_<time>/); no earlier figure or draft is overwritten.

    python experiments/build_manuscript_v14.py   -> logs/manuscript_v14_<time>.docx
"""

import sys
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as pa  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH  # noqa: E402
from docx.oxml import OxmlElement  # noqa: E402
from docx.shared import Pt  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build_detection_grounding_doc import AUC_ROWS, FIG, Doc  # noqa: E402

ROOT = HERE.parent
BLUE, ORANGE, GREEN, MUTED, INK = "#2a78d6", "#eb6834", "#1baf7a", "#898781", "#0b0b0b"
STAMP = time.strftime("%Y%m%d-%H%M%S")
FIGV = FIG / f"manuscript_v18_{STAMP}"   # new figures for this revision only
LR_FILE = "engine_lr_score_intervals_20261207-182106.md"


# ------------------------------------------------------------------ figures

def overview_figure(path):
    """Figure 1: A, laterality conditioning and evidence accuracy; B, downstream use."""
    INK, MUTED, LINE = "#16233a", "#5f6470", "#1f2d44"
    GREY, BLUE, GREEN, ORANGE, PURPLE, YELLOW, TEAL = ("#ececec", "#dbe7ef", "#dff1e8", "#fde6d8", "#e6dcef",
                                                        "#fff4d1", "#d4ebe3")
    fig, ax = plt.subplots(figsize=(12, 13.2))
    ax.set_xlim(0, 100)
    ax.set_ylim(-1.5, 110)
    ax.axis("off")

    def box(x, y, w, h, title, body="", fc=GREY, size=10.5):
        ax.add_patch(pa.Rectangle((x, y), w, h, fc=fc, ec=LINE, lw=1.3))
        if body:
            ax.text(x + w / 2, y + h - 1.5, title, ha="center", va="top", fontsize=size, fontweight="bold",
                    color=INK)
            ax.text(x + w / 2, y + h - 4.1, body, ha="center", va="top", fontsize=size - 1.2, color=INK,
                    linespacing=1.35)
        else:
            ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=size, fontweight="bold",
                    color=INK)

    def path_arrow(points):
        xs, ys = zip(*points)
        ax.plot(xs[:-1] + (xs[-1],), ys[:-1] + (ys[-1],), color=LINE, lw=1.3, solid_capstyle="butt")
        ax.annotate("", points[-1], points[-2], arrowprops=dict(arrowstyle="-|>", color=LINE, lw=1.3,
                                                                 mutation_scale=13))

    # ======================= Panel A
    ax.text(0, 108.5, "A   Does the prompt decide the evidence? (pre-registered; CheXagent and MAIRA-2)",
            fontsize=13, fontweight="bold", color=INK, va="top")
    ax.text(0, 105.2, "Same image and checker; only the localization prompt differs. 153 one-sided VinDr-CXR "
                      "findings.", fontsize=10, color=MUTED, va="top")
    rows = [
        ("Side-free prompt", "\"Locate pleural effusion\"", BLUE,
         "Side of the returned box is\ncompared with the true side afterwards",
         "Box on true / opposite side:\nCheXagent 99% / 14%; MAIRA-2 54% / 41%\n"
         "LR+ 6.73 (4.78-10.52) vs 1.31 (inconclusive)"),
        ("Prompt names the true side", "\"Locate right pleural effusion\"", GREY,
         "Box on the named side", "CheXagent 100%, MAIRA-2 99%"),
        ("Prompt names the opposite side", "\"Locate left pleural effusion\"", ORANGE,
         "Box on the named (wrong) side", "CheXagent 86%, MAIRA-2 99%"),
    ]
    for i, (t, q, fc, mid, res) in enumerate(rows):
        y = 91 - i * 11.5
        box(1, y, 27, 9.5, t, q, fc=fc, size=10.5)
        box(36, y, 26, 9.5, "Checker returns a box", mid, fc="#f6f6f6", size=10.5)
        box(70, y, 29, 9.5, "Result", res, fc=TEAL if i == 0 else "#fbe3e3", size=10.5)
        path_arrow([(28, y + 4.75), (36, y + 4.75)])
        path_arrow([(62, y + 4.75), (70, y + 4.75)])
    ax.add_patch(pa.Rectangle((1, 58.3), 98, 6.7, fc="#f6f6f6", ec=LINE, lw=1.0, ls=(0, (4, 3))))
    ax.text(50, 61.65, "Also evaluated with no report involved: claim-blinded presence scores for 13 conditions "
                       "against dataset labels\n(NIH 1,500 · Indiana 544 · VinDr 3,000 images) and boxes against "
                       "947 NIH radiologist boxes.", ha="center", va="center", fontsize=10, color=INK,
            linespacing=1.4)

    # ======================= Panel B
    ax.plot([0, 100], [55.6, 55.6], color="#c9ccd2", lw=1)
    ax.text(0, 54.2, "B   Downstream application to generated reports (NIH; presence only)", fontsize=13,
            fontweight="bold", color=INK, va="top")
    box(1, 44, 20, 6, "Report prompt*", fc=GREY)
    box(25, 44, 18, 6, "Current X-ray", fc=GREY)
    box(47, 44, 18, 6, "Prior X-ray†", fc=GREY)
    box(16, 32, 32, 8, "MedGemma", "base, or fine-tuned for comparison reports", fc=BLUE)
    box(56, 32, 24, 8, "Generated report", "findings and impression", fc="#f3f6f8")
    path_arrow([(11, 44), (11, 42), (24, 42), (24, 40)])
    path_arrow([(34, 44), (34, 40)])
    path_arrow([(56, 44), (56, 42), (42, 42), (42, 40)])
    path_arrow([(48, 36), (56, 36)])

    # images to the checker (no report): along the top-right
    ax.plot([34, 34], [50, 52.2], color=LINE, lw=1.3)
    ax.plot([56, 56], [50, 52.2], color=LINE, lw=1.3)
    ax.plot([34, 92], [52.2, 52.2], color=LINE, lw=1.3)
    path_arrow([(92, 52.2), (92, 26)])
    ax.text(90.5, 47, "images only:\nno report text,\nno assertion", ha="right", va="center", fontsize=9.5,
            color=MUTED, linespacing=1.3)

    box(1, 14, 38, 12, "Report reader (Qwen)",
        "condition scores from the report text:\n1 present · 0.5 possible · 0 not stated\n"
        "an answer whose quote is not in the report\ncounts as not stated", fc=YELLOW)
    path_arrow([(68, 32), (68, 29.5), (20, 29.5), (20, 26)])

    box(54, 15, 44, 11, "Claim-blinded checker",
        "CheXagent or MAIRA-2\n\"Is there {condition}?\" for 13 fixed conditions\nno report text, no polarity",
        fc=PURPLE)
    box(54, 4.5, 44, 8, "Presence evidence",
        "CheXagent: calibrated likelihood-ratio states‡\nMAIRA-2: uncalibrated score", fc="#efe9f5")
    path_arrow([(76, 15), (76, 12.5)])

    box(1, 0, 46, 10.5, "Compare with NIH labels",
        "score fusion (both checkers) · editing rule (CheXagent)\nwith report-only and checker-only baselines\n"
        "side not compared here (NIH has no side labels)", fc=GREEN)
    path_arrow([(20, 14), (20, 10.5)])
    path_arrow([(54, 8.5), (47, 8.5)])

    fig.text(0.02, 0.012, "* Base MedGemma: report prompt. Fine-tuned MedGemma: its training input format, with "
                          "placeholders for the prior report and indication.\n† Paired settings only.   "
                          "‡ Frozen engine for six conditions; provisional cut-offs for seven.\nAutomatic report "
                          "correction is not established: most additions by the editing rule disagreed with the "
                          "reference labels.", fontsize=8.8, color=MUTED, linespacing=1.4)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(path, dpi=170)
    plt.close(fig)


def conditioning_figure(path, dpi=170, extra_formats=()):
    """dpi default reproduces the original; --sharp-fig2 writes a time-stamped 300-dpi PNG + vector PDF."""
    data = {"CheXagent": {"bt": 99, "bw": 14, "ct": 100, "cw": 86}, "MAIRA-2": {"bt": 54, "bw": 41, "ct": 99, "cw": 99}}
    keys = ["bt", "bw", "ct", "cw"]
    labels = ["Side-free:\ntrue side", "Side-free:\nopposite side", "Prompt names\ntrue side", "Prompt names\nopposite side"]
    fig, axs = plt.subplots(1, 2, figsize=(11, 4.4), sharey=True)
    for ax, (model, vals) in zip(axs, data.items()):
        bars = ax.bar(range(4), [vals[k] for k in keys], color=[GREEN, "#a8dcc6", BLUE, ORANGE], width=0.65)
        for b, k in zip(bars, keys):
            ax.text(b.get_x() + b.get_width() / 2, vals[k] + 2, f"{vals[k]}%", ha="center", fontsize=11)
        ax.set_xticks(range(4), labels, fontsize=10)
        ax.set_title(model, fontsize=13, fontweight="bold", loc="left")
        ax.set_ylim(0, 112)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    axs[0].set_ylabel("Box on the side in question (%)", fontsize=11)
    fig.suptitle("When the prompt names a side, both checkers localize that side, whether true or not",
                 fontsize=12.5, fontweight="bold", x=0.02, ha="left")
    fig.text(0.02, 0.875, "153 one-sided VinDr-CXR findings (pre-registered). A box crossing the midline counts for "
                          "both sides, so the side-free columns can overlap.", fontsize=9.5, color="#52514e")
    fig.tight_layout(rect=(0, 0, 1, 0.85))
    fig.savefig(path, dpi=dpi)
    for ext in extra_formats:
        fig.savefig(Path(path).with_suffix(ext), dpi=dpi)
    plt.close(fig)


def presence_chart(out_dir):
    """Presence AUC by dataset (chart 5) on a smaller canvas, so its labels are larger on the page."""
    import model_charts as MC
    name = "manuscript_fig3_presence_auc.png"
    MC.chart_external(out_dir, "maira_vs_chexagent_all_conditions.md", name, scale=0.62)
    return out_dir / name


def fusion_chart(out_dir):
    """Mean AUC of report alone, each checker alone and each fused score, per setting, with 95% CIs
    (image-level), read from results/review_analyses.md."""
    import re
    text = (HERE / "results" / "review_analyses.md").read_text(encoding="utf-8")
    blocks = re.split(r"^### ", text, flags=re.M)[1:4]
    systems = ["report alone", "CheXagent alone", "report + CheXagent", "MAIRA-2 alone", "report + MAIRA-2"]
    shown = ["Report alone", "CheXagent alone", "Fused: report + CheXagent", "MAIRA-2 alone", "Fused: report + MAIRA-2"]
    vals = []  # per setting: {system: (auc, lo, hi)}
    for b in blocks:
        v = {}
        for sname in systems:
            m = re.search(r"^\| " + re.escape(sname) + r" \| ([\d.]+) \| ([\d.]+)-([\d.]+) \|", b, flags=re.M)
            v[sname] = tuple(float(x) for x in m.groups())
        vals.append(v)
    settings = [("(a) Base MedGemma, single image (1,500)", "o", "#ffffff"),
                ("(b) Base MedGemma, prior + current (499)", "D", None),
                ("(c) Trained MedGemma, prior + current (499)", "s", None)]
    colors = [MUTED, BLUE, BLUE, ORANGE, ORANGE]
    fig, ax = plt.subplots(figsize=(10, 5.6))
    for i, sname in enumerate(systems):
        yc = len(systems) - 1 - i
        for j, ((label, marker, face), v) in enumerate(zip(settings, vals)):
            a, lo, hi = v[sname]
            y = yc + 0.22 - 0.22 * j
            ax.plot([lo, hi], [y, y], color=colors[i], alpha=0.45, lw=2.5, solid_capstyle="round")
            ax.scatter([a], [y], marker=marker, s=70, color=face or colors[i], edgecolor=colors[i], linewidth=1.8,
                       zorder=3, label=label if i == 0 else None)
            ax.text(hi + 0.006, y, f"{a:.3f}", va="center", fontsize=10, color="#52514e")
    ax.set_yticks(range(len(systems)), list(reversed(shown)), fontsize=12)
    ax.set_xlim(0.5, 0.95)
    ax.set_xlabel("Mean AUC over conditions with at least 10 positives (95% CI)", fontsize=11)
    ax.tick_params(axis="x", labelsize=11)
    ax.grid(axis="x", color="#e1e0d9")
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    from matplotlib.lines import Line2D
    proxies = [Line2D([], [], marker=mk, linestyle="", markersize=8, markeredgewidth=1.8, markeredgecolor=MUTED,
                      markerfacecolor=face or MUTED) for _, mk, face in settings]
    ax.legend(proxies, [lab for lab, _, _ in settings], loc="lower center", bbox_to_anchor=(0.42, -0.44),
              ncol=1, frameon=False, fontsize=10)
    fig.suptitle("Adding CheXagent raises detection well above MedGemma's findings alone; CheXagent alone is similar",
                 fontsize=13, fontweight="bold", x=0.02, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    name = "manuscript_fig4_fusion_with_baselines.png"
    fig.savefig(out_dir / name, dpi=170, bbox_inches="tight")
    plt.close(fig)
    return out_dir / name


def tidy_tables(document):
    """Repeat each table's header row on new pages and keep rows from splitting across pages."""
    for t in document.tables:
        for i, row in enumerate(t.rows):
            trPr = row._tr.get_or_add_trPr()
            trPr.append(OxmlElement("w:cantSplit"))
            if i == 0:
                trPr.append(OxmlElement("w:tblHeader"))
            if len(t.rows) <= 15 and i < len(t.rows) - 1:  # keep short tables on one page
                for cell in row.cells:
                    for par in cell.paragraphs:
                        par.paragraph_format.keep_with_next = True


# ------------------------------------------------------------------ manuscript

def laterality_schematic(path):
    """Schematic of the three prompt arms of E1. Drawn shapes only: no radiograph and no model output."""
    from matplotlib.patches import Ellipse, Rectangle
    arms = [("Side-free prompt", "\"Pleural effusion\"", None, "Box side is compared with the\ntrue side afterwards"),
            ("Prompt names the true side", "\"Right pleural effusion\"", "true", "Agreement with the named side\nis expected"),
            ("Prompt names the opposite side", "\"Left pleural effusion\"", "opposite",
             "A box on the named side means\nthe checker followed the prompt")]
    fig, axs = plt.subplots(1, 3, figsize=(12, 4.6))
    for ax, (title, prompt, named, note) in zip(axs, arms):
        ax.set_xlim(0, 100)
        ax.set_ylim(0, 100)
        ax.set_aspect("equal")
        ax.axis("off")
        ax.add_patch(Rectangle((8, 8), 84, 78, fc="#f2f2f0", ec="#b9bcc4", lw=1))
        for cx in (32, 68):
            ax.add_patch(Ellipse((cx, 50), 28, 58, fc="white", ec="#6b6e75", lw=1.2))
        ax.add_patch(Ellipse((50, 40), 16, 22, fc="#e4e4e0", ec="#6b6e75", lw=1))
        ax.add_patch(Rectangle((19, 22), 26, 14, fc="#cfe8f7", ec=BLUE, lw=1.2, ls="--"))
        ax.text(32, 29, "finding\n(patient's right)", ha="center", va="center", fontsize=7.5, color=BLUE)
        ax.text(12, 80, "R", fontsize=11, fontweight="bold", color=INK)
        ax.text(88, 80, "L", fontsize=11, fontweight="bold", color=INK, ha="right")
        if named == "opposite":
            ax.add_patch(Rectangle((55, 20), 28, 18, fill=False, ec=ORANGE, lw=2))
            ax.text(69, 40, "named side", ha="center", fontsize=8, color=ORANGE)
        elif named == "true":
            ax.add_patch(Rectangle((17, 20), 30, 18, fill=False, ec=GREEN, lw=2))
            ax.text(32, 40, "named side", ha="center", fontsize=8, color=GREEN)
        ax.text(50, 96, title, ha="center", fontsize=11, fontweight="bold", color=INK)
        ax.text(50, 89.5, prompt, ha="center", fontsize=9.5, color=MUTED, style="italic")
        ax.text(50, 1, note, ha="center", va="bottom", fontsize=8.5, color=INK)
    fig.text(0.5, 0.005, "Schematic illustration only: drawn shapes, not a radiograph and not a model output.",
             ha="center", fontsize=9, color=MUTED)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(path, dpi=170)
    plt.close(fig)


def framework_figure(path):
    """Figure 1 (revision 18): the four-step framework with drawn, schematic medical illustrations (no patient
    images, no numbers). Saved as PNG for the Word file and as vector PDF and SVG next to it."""
    from matplotlib.patches import FancyBboxPatch, Ellipse, Rectangle, Polygon, Circle
    fig, ax = plt.subplots(figsize=(8.6, 11.6))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 138)
    ax.axis("off")
    bands = [(98, 136, "#eef2f7", "#5b6b80", "Step 1", "Longitudinal\nReport\nGeneration\n(RQ1)"),
             (66, 96, "#e8f4ec", "#2f7a4f", "Step 2", "Claim-Blinded\nEvidence\nCollection\n(RQ2a, RQ2b)"),
             (19, 64, "#e8f0fb", "#2a5c9e", "Step 3", "Calibrated\nEvidence\nAssessment\n(RQ3)"),
             (1, 17, "#f2edf8", "#6a4f9a", "Step 4", "Exploratory\nRadiologist\nEvaluation\n(RQ4)")]
    for y0, y1, fc, ec, step, name in bands:
        ax.add_patch(FancyBboxPatch((0.5, y0), 99, y1 - y0, boxstyle="round,pad=0,rounding_size=1.5", fc=fc, ec=ec,
                                    lw=1.2))
        ax.text(2, y1 - 2.2, step, fontsize=10.5, fontweight="bold", color=ec, va="top")
        ax.text(2, y1 - 6, name, fontsize=8.1, color=ec, va="top", linespacing=1.15)

    def box(x, y, w, h, title, body="", fc="white", ec="#6b6e75", size=8, ls="-", tcol=INK, lw=1):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1", fc=fc, ec=ec, lw=lw, ls=ls))
        if body:
            ax.text(x + w / 2, y + h - 1.4, title, ha="center", va="top", fontsize=size, fontweight="bold", color=tcol,
                    linespacing=1.1)
            nl = title.count("\n") + 1
            ax.text(x + w / 2, y + h - 1.4 - nl * 0.9 * size / 2.6, body, ha="center", va="top", fontsize=size - 1.2,
                    color=INK, linespacing=1.2)
        else:
            ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=size, fontweight="bold", color=tcol,
                    linespacing=1.15)

    def arrow(x1, y1, x2, y2, label=None, lx=None, ly=None, ha="left"):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", color="#4a4d55", lw=1.1))
        if label:
            ax.text(lx if lx is not None else (x1 + x2) / 2 + 1, ly if ly is not None else (y1 + y2) / 2, label,
                    fontsize=6.8, color=MUTED, style="italic", va="center", ha=ha)

    # ---- drawn illustrations (schematic only)
    def radiograph(x, y, w, h, gbox=None, lesion=None):
        """A drawn frontal chest radiograph: dark film, two lung fields, spine, heart, clavicles."""
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.6", fc="#1d2329", ec="#3b4148",
                                    lw=0.8))
        cx = x + w / 2
        for s in (-1, 1):
            ax.add_patch(Ellipse((cx + s * w * 0.22, y + h * 0.52), w * 0.34, h * 0.72, fc="#4b5660", ec="none"))
        ax.add_patch(Rectangle((cx - w * 0.035, y + h * 0.08), w * 0.07, h * 0.84, fc="#aeb6bd", ec="none"))
        ax.add_patch(Ellipse((cx + w * 0.07, y + h * 0.33), w * 0.3, h * 0.28, fc="#9aa3ab", ec="none"))
        for s in (-1, 1):
            ax.plot([cx + s * w * 0.04, cx + s * w * 0.38], [y + h * 0.86, y + h * 0.80], color="#c9cfd4", lw=1.0)
        if lesion is not None:   # drawn basal opacity on the image-left side (the patient's right)
            ax.add_patch(Ellipse((cx - w * 0.22, y + h * 0.24), w * 0.28, h * 0.14, fc="#c2c9cf", ec="none",
                                 alpha=lesion))
        if gbox:
            ax.add_patch(Rectangle((cx - w * 0.4, y + h * 0.12), w * 0.36, h * 0.25, fc="none", ec=gbox, lw=1.3))

    def document(x, y, w, h, tags=None, ec="#6b6e75"):
        """A page with a folded corner and text lines; optional colored tags beside lines."""
        f = min(w, h) * 0.25
        ax.add_patch(Polygon([(x, y), (x + w, y), (x + w, y + h - f), (x + w - f, y + h), (x, y + h)], closed=True,
                             fc="white", ec=ec, lw=0.9))
        ax.add_patch(Polygon([(x + w - f, y + h), (x + w - f, y + h - f), (x + w, y + h - f)], closed=True,
                             fc="#e4e6ea", ec=ec, lw=0.7))
        for i in range(5):
            yy = y + h * (0.78 - i * 0.15)
            ax.plot([x + w * 0.14, x + w * (0.62 if tags else 0.84)], [yy, yy], color="#9a9da4", lw=0.9)
            if tags and i < len(tags) and tags[i]:
                ax.add_patch(FancyBboxPatch((x + w * 0.68, yy - h * 0.045), w * 0.22, h * 0.09,
                                            boxstyle="round,pad=0,rounding_size=0.3", fc=tags[i], ec="#6b6e75",
                                            lw=0.4))

    def radiologist(x, y):
        """A reader at a viewing monitor (drawn icon)."""
        ax.add_patch(FancyBboxPatch((x + 5.2, y + 3.2), 7.5, 6.0, boxstyle="round,pad=0,rounding_size=0.4",
                                    fc="#1d2329", ec="#4b3474", lw=0.9))
        for sd in (-1, 1):
            ax.add_patch(Ellipse((x + 8.95 + sd * 1.6, y + 6.3), 2.4, 4.0, fc="#4b5660", ec="none"))
        ax.plot([x + 8.95, x + 8.95], [y + 3.2, y + 2.0], color="#4b3474", lw=1.2)
        ax.plot([x + 7.2, x + 10.7], [y + 2.0, y + 2.0], color="#4b3474", lw=1.2)
        ax.add_patch(Circle((x + 2.3, y + 7.4), 1.5, fc="#cdb8ea", ec="#4b3474", lw=0.9))
        ax.add_patch(FancyBboxPatch((x + 0.2, y + 1.2), 4.2, 4.4, boxstyle="round,pad=0,rounding_size=1.4",
                                    fc="#cdb8ea", ec="#4b3474", lw=0.9))

    # ---- Step 1
    radiograph(20, 114, 10.5, 13)
    radiograph(33, 114, 10.5, 13, lesion=0.9)
    document(47, 114, 9, 13)
    for x, lab in ((25.25, "Prior\nradiograph"), (38.25, "Current\nradiograph"),
                   (51.5, "Prior report and\nclinical indication*")):
        ax.text(x, 112.8, lab, ha="center", va="top", fontsize=6.9, color=INK, linespacing=1.1)
    box(62, 118, 35, 10, "Fine-tuned MedGemma 1.5 4B", "supervised fine-tuning (SFT) +\nreinforcement learning (RL), "
        "MIMIC-CXR", fc="#dfe6ef", size=7.8)
    arrow(56.5, 121, 61.8, 122.5)
    document(64, 101, 6.5, 9)
    box(72, 100.5, 25, 10, "Initial longitudinal\nreport", "findings, side, and\ninterval-change wording", size=7.4)
    arrow(79.5, 118, 79.5, 110.7)
    ax.text(47, 101, "*placeholders when\nnot available (NIH)", fontsize=6.3, color=MUTED, va="bottom",
            style="italic", linespacing=1.1)

    # ---- Step 2
    ax.text(40, 93.2, "Checker: CheXagent-2-3b (the same model in both paths)", ha="left", fontsize=7.9,
            color="#2f7a4f", fontweight="bold")
    paths = ((20, "Independent screening (IXA)", "all 13 predefined conditions\nreceives: image + condition name\n"
                                                 "never sees the generated report"),
             (59.5, "Claim-blinded verification (EDV)", "conditions named in the report\nreceives: image + condition "
                                                       "name\nwithheld: report text, asserted presence,\ncertainty and side"))
    for x, title, lines in paths:
        box(x, 68, 37.5, 23.3, title, lines, fc="#f6fbf7", ec="#2f7a4f", size=7.9, tcol="#1f5a3a")
        box(x + 1.5, 69.4, 15.5, 8.4, "Presence score", "p_present\n(Yes / [Yes + No])", ec="#2f7a4f", size=7)
        radiograph(x + 19, 69.2, 6.6, 8.6, gbox="#e0a526", lesion=0.9)
        ax.text(x + 26.8, 75.8, "Anatomical\ngrounding:", fontsize=6.4, color=INK, va="center", fontweight="bold",
                linespacing=1.05)
        ax.text(x + 26.8, 71.2, "box and side,\nwhere available", fontsize=6.0, color=MUTED, va="center",
                linespacing=1.05)
    arrow(84.5, 100.5, 84.5, 91.5, "condition\nnames only", lx=85.6, ly=93.6)
    arrow(38.25, 108.6, 38.25, 91.5, "images\n(to both paths)", lx=37.2, ly=104.5, ha="right")

    # ---- Step 3
    box(20, 52.5, 77, 9, "Calibrated Evidence Assessor (Evidence Engine v1.0, frozen)",
        "p_present → Platt calibration → likelihood ratio (LR) with 95% CI, per condition", fc="#dce8f7", ec="#2a5c9e",
        size=8, tcol="#1d4580")
    for x in (38.75, 78.25):
        arrow(x, 68, x, 61.7)
        arrow(x, 41, x, 37.7)
    states = [("SUPPORTING", "lower 95% bound\nof LR ≥ 5", "#dff0e4", "#2f7a4f"),
              ("UNCERTAIN", "indeterminate:\nneither criterion met", "#f6efdc", "#8a6a1e"),
              ("REFUTING", "upper bound ≤ 0.2\nand band check", "#f6e0de", "#a5463d"),
              ("INSUFFICIENT DATA", "outside calibrated range\nor < 20 dev. positives", "#eeeeee", "#5b5e65")]
    for i, (t, b, fc, ec) in enumerate(states):
        box(20 + i * 19.5, 41, 18.5, 9.5, t, b, fc=fc, ec=ec, size=7.2, tcol=ec)
    arrow(58.5, 52.5, 58.5, 50.7)
    ax.text(58.5, 39.5, "Evidence states (what the image evidence says)", ha="center", fontsize=6.6, color="#1d4580",
            style="italic")
    box(20, 28.5, 37.5, 9, "Compare with report assertions", "stated finding → Agree / Not agree flag\n"
        "(box side checked when a side is stated)", ec="#2a5c9e", size=7.4)
    box(59.5, 28.5, 37.5, 9, "Compare with report content", "SUPPORTING but not in the report\n→ Consider flag "
        "(possible omission)", ec="#2a5c9e", size=7.4)
    ax.text(58.5, 27.0, "Flags are review prompts, not verdicts. “Not agree” means the evidence did not support the "
            "finding;\nit does not mean the finding is incorrect or refuted.", ha="center", va="top", fontsize=6.6,
            color="#a5463d", linespacing=1.15)
    document(27, 19.8, 4.6, 5.4, tags=["#dff0e4", "#f6e0de", "#f6efdc", None, "#dff0e4"], ec="#2a5c9e")
    ax.text(33, 23.4, "Evidence-Annotated Radiology Report", fontsize=7.4, color="#1d4580", va="center",
            fontweight="bold")
    ax.text(33, 21.2, "generated report + flags; interval-change wording is not checked by the evidence",
            fontsize=6.7, color=INK, va="center")

    # ---- Step 4
    radiologist(20.5, 3.2)
    box(35, 3, 37, 12, "Exploratory radiologist evaluation\n(performed in this study)",
        "rated: generated findings · verification flags\ninterval-change descriptions · grounding boxes",
        fc="#ece4f6", ec="#6a4f9a", size=7.4, tcol="#4b3474")
    box(75, 4, 22, 10, "Final report", "intended clinical use;\nnot evaluated here", fc="white", ec="#6a4f9a", ls="--",
        size=7.4, tcol="#4b3474")
    arrow(53.5, 19.4, 53.5, 15.2)
    arrow(72, 9, 74.8, 9)
    fig.text(0.5, 0.006, "Schematic diagram. Radiographs, documents and the reader are drawings, not patient images or "
             "model outputs.\nSolid boxes: steps evaluated in this study. Dashed box: intended use, not evaluated.",
             ha="center", fontsize=6.9, color=MUTED, linespacing=1.3)
    fig.tight_layout(rect=(0, 0.024, 1, 1))
    fig.savefig(path, dpi=300)
    for ext in (".pdf", ".svg"):
        fig.savefig(Path(path).with_suffix(ext))
    plt.close(fig)


def build(d, fig1, fig2, fig3, fig4):
    t = d.d.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = t.add_run("Longitudinal Chest X-ray Report Generation and Claim-Blinded Verification Using a Multi-Model "
                  "Evidence Assessment Framework")
    r.bold = True
    r.font.size = Pt(16)
    a = d.d.add_paragraph()
    a.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = a.add_run("[Authors and affiliations]   ·   DRAFT, revision 18   ·   December 2026   ·   [TODO: target journal and its "
                  "abstract word limit]")
    r.italic = True
    r.font.size = Pt(10)

    # ---------------- abstract
    d.h("Abstract", 1)
    d.p("**Purpose.** Radiologists compare each chest radiograph with earlier examinations, and AI-generated reports "
        "must be checked against the image. We evaluated a framework that drafts longitudinal reports and checks them "
        "with image evidence collected without the report's claims.")
    d.p("**Materials and Methods.** MedGemma 1.5 4B was fine-tuned on MIMIC-CXR comparison reports with supervised "
        "fine-tuning and reinforcement learning. CheXagent received only the image and a condition name. It checked "
        "the conditions named in each report and screened 13 conditions for possible omissions. On 499 NIH "
        "ChestX-ray14 prior-current pairs, we compared report findings alone, combined with CheXagent evidence, and "
        "CheXagent alone. In a pre-specified experiment, CheXagent and MAIRA-2 localized 153 one-sided VinDr-CXR "
        "findings with no side, the correct side or the opposite side named. A frozen likelihood-ratio rule labeled "
        "evidence as supporting, indeterminate or refuting on 1,500 NIH and 3,000 VinDr-CXR images. Two radiologists "
        "rated 66 selected pairs in an exploratory, unblinded evaluation.")
    d.p("**Results.** Fine-tuned MedGemma used comparison language in 487 of 499 reports (base model, 3 of 499), "
        "which does not establish accurate interval-change descriptions. Adding CheXagent evidence raised mean AUC "
        "from 0.593 to 0.837 (difference, 0.244; 95% CI: 0.220, 0.269), but CheXagent alone reached 0.840. With the "
        "opposite side named, CheXagent localized that side in 86% of findings and MAIRA-2 in 99%. Without a named "
        "side, CheXagent separated the correct side from the opposite side (positive likelihood ratio, 6.73; 95% CI: "
        "4.78, 10.52). Supporting evidence met its criterion for five of six conditions on NIH images. Refuting "
        "evidence met it only on VinDr-CXR, for two conditions, where training overlap is possible. Radiologists rated "
        "findings incorrect in 27 of 73 ratings (37%) without CheXagent support and 10 of 60 (17%) with it, and rated "
        "most screening additions correct.")
    d.p("**Conclusion.** Naming a side largely decided where the checkers localized findings, which supports "
        "collecting verification evidence without the claim. The framework flagged findings for review, but clinical "
        "benefit was not shown.")

    # ---------------- introduction
    d.h("1. Introduction", 1)
    d.p("Radiologists rarely read a chest radiograph alone. They compare it with earlier examinations and say whether "
        "each finding is new, unchanged, better or worse. Medical vision-language models, which read images and write "
        "text, can now draft chest radiograph reports [MAIRA-2; MedGemma; CheXagent], and some use prior images or "
        "reports [MAIRA-2; Longitudinal-MIMIC; Dalla Serra 2023]. A draft like this is useful only if its statements "
        "can be trusted.")
    d.p("Generated reports make several kinds of errors. They can state a finding the image does not show, miss a "
        "finding that is present, put a finding on the wrong side, or describe change wrongly. Wrong-side statements "
        "are a known error in radiology reports [Kathait 2024]. Vision-language models judged left-right relations in "
        "medical images at about chance level [Other Left], and generated reports can mention prior examinations that "
        "were never provided [Banerjee DPO].")
    d.p("One safeguard is to check each generated finding against the image with a second model, which we call the "
        "checker. In many designs, the checker is given the statement it must check [CXRAgent; Mahmood 2025]. If that "
        "statement shapes the checker's answer, the check may simply repeat the draft. We call this claim-induced "
        "verification bias. Laterality is a direct test case. A grounding model, which draws a box around a named "
        "finding, may put a box on the left when asked to find \"left pleural effusion\" only because the prompt "
        "says left.")
    d.p("Claim-blinded evidence collection is one way to avoid this. The checker gets the image and the name of a "
        "condition, but not the report text, the stated side or the stated certainty. Its evidence is compared with "
        "the report only afterward. This removes one direct way the claim can shape the evidence. It does not make "
        "the checker correct, and it does not make the errors of the two models statistically independent.")
    d.p("Evidence from a model also has to be weighed. The probability a language model gives to its next word is not "
        "a calibrated probability of disease [Gao 2024], and weak evidence for a finding is not evidence that the "
        "finding is absent. We therefore turned presence scores into condition-specific likelihood ratios. A "
        "likelihood ratio says how much a result should change the odds that a finding is present. We then labeled "
        "the evidence as supporting, indeterminate or refuting with criteria set in advance.")
    d.p("We evaluated a framework with four steps (Figure 1): longitudinal report generation with a fine-tuned "
        "MedGemma, claim-blinded evidence collection with CheXagent, calibrated evidence assessment, and an "
        "exploratory evaluation by radiologists. The study addresses four research questions:")
    d.bullets([
        "**RQ1 - Longitudinal report generation:** Can supervised fine-tuning and reinforcement learning improve the "
        "ability of MedGemma to generate longitudinal chest radiograph reports?",
        "**RQ2 - Claim-blinded evidence collection:** Can claim-blinded image assessment provide useful evidence of "
        "finding presence and anatomical location? **RQ2a:** Does adding claim-blinded image evidence improve "
        "finding-presence discrimination compared with generated reports alone? **RQ2b:** How does specifying "
        "laterality in localization prompts influence anatomical localization, and can localization without stated "
        "laterality distinguish the reference side from the opposite side?",
        "**RQ3 - Calibrated evidence assessment:** Can condition-specific calibration of model-generated presence "
        "scores distinguish supporting, indeterminate, and refuting evidence using predefined likelihood-ratio "
        "criteria?",
        "**RQ4 - Radiologist evaluation:** Can claim-blinded verification and independent screening identify "
        "potentially incorrect or missing findings in AI-generated chest radiograph reports for further radiologist "
        "review?",
    ])

    # ---------------- related work
    d.h("2. Related work", 1)
    d.p("**Chest X-ray vision-language models.** CheXagent is an instruction-tuned chest X-ray model that answers "
        "questions and localizes findings [CheXagent]. MAIRA-2 writes grounded findings from current and prior images "
        "[MAIRA-2]. MedGemma is a medical vision-language model that can draft reports [MedGemma; MedGemma 1.5].")
    d.p("**Prior-aware report generation.** MAIRA-2 uses prior images and reports [MAIRA-2], and other systems have "
        "used prior reports as inputs [Longitudinal-MIMIC; Dalla Serra 2023]. Supervised fine-tuning followed by GRPO, "
        "a reinforcement learning method, has been applied to chest X-ray reports [EditGRPO; CheXOne], and GRPO has "
        "trained an interval-change labeling step [STRIVE]. In one small classification study, reinforcement "
        "learning after supervised training lowered performance on NIH images [ChexReason]. Generated reports can "
        "also refer to comparisons that do not exist [Banerjee DPO].")
    d.p("**Checking reports against a reference report.** Reference-based measures compare generated and reference "
        "reports through extracted labels [CheXbert], entities and relations [RadGraph], counts of clinically "
        "significant errors judged by a language model [GREEN], or sentence-level entailment that includes boxes "
        "[MAIRA-2]. All of them need a reference report.")
    d.p("**Checking generated findings against the image.** Mahmood et al. trained a dedicated fact-checking model "
        "that labels each report finding as real or fake and predicts its box. They evaluated it on ChestX-ray8, "
        "VinDr-CXR, MS-CXR and Chest ImaGenome [Mahmood 2025], and the same group paired it with language-model "
        "correction [Mahmood 2024]. Counter-evidence verification localizes each claim with a grounding model, masks "
        "that region and tests whether the claim persists [CoEV]. CLEAR studies visually unsupported statements by "
        "perturbing candidate image regions and measuring how the model's answers and image-phrase alignment change "
        "[Zou 2026]. Other methods turn claims into visual questions [UniVRSE], use the generator's hidden states "
        "[ReXTrust], re-measure specific findings with dedicated modules [FactCheXcker], or benchmark error "
        "correction, including side confusion [CorBenchX]. Agent frameworks coordinate chest X-ray tools under a "
        "language-model planner [MedRAX; CXRAgent], and our implementation builds on MedRAX. CXRAgent's EDV step gives "
        "the statement and the image to a multimodal model. RadAgents prompts MAIRA-2 with a side-free pneumothorax "
        "phrase and assigns the side afterward from lung masks, as part of its own reading rather than to audit a "
        "report [RadAgents]. In the methods we found, the checker receives the claim it checks (Table 1).")
    d.p("**Prompt dependence and laterality.** Language models tend to agree with beliefs a user states [sycophancy], "
        "and medical vision-language models change answers when a diagnosis or premise is suggested [EchoBench]. When "
        "the anatomy or disease in a chest X-ray question is swapped for one that does not fit, models often keep "
        "their original answer [HEAL-MedVQA]. In medical visual question answering, verifiers accepted most incorrect "
        "candidate answers, and hiding the candidate did not reliably prevent this [Verification Mirage]. In a "
        "20-question pilot, agents revised correct answers mainly when a false finding was attributed to a "
        "radiologist [Deference]. Most natural-image grounding models assume the referent exists and return a box "
        "even when the expression's attributes do not match the image [C-REC]. One chest X-ray grounding model "
        "(RadVLM) often confused left and right structures on horizontally flipped images [AnatomiX]. Asking "
        "verification questions without the draft's answers has a text-only precedent in factored "
        "chain-of-verification, although the questions themselves come from the draft [CoVe]. We found no controlled "
        "measurement of whether chest X-ray grounding models localize the side named in the prompt.")
    d.p("**Confidence from vision-language models.** First-token yes/no probabilities from a medical vision-language "
        "model have been used with conformal prediction to separate certain from uncertain findings [CONRep], and "
        "studies of medical vision-language confidence stress errors made at high confidence [Calibrated triage]. "
        "Head-to-head grounding comparisons of CheXagent and MAIRA-2 exist on other datasets, and which model ranks "
        "higher depends on the task, for example anatomical versus abnormality grounding [RadVLM; AnatomiX; CheXOne].")
    d.table(["", "EDV (CXRAgent)", "Fact-checking model (Mahmood 2025)", "This work"], [
        ("Checker", "Multimodal language model (as the Director)", "Dedicated model trained on synthetic "
         "real / perturbed findings", "Off-the-shelf CheXagent or MAIRA-2, compared head-to-head"),
        ("Checker input", "The tool's statement and the image", "The image and the report finding "
         "(polarity and finding; whether the stated location is an input is not clear from the paper)",
         "The image and a condition name; no report assertion; no side in localization"),
        ("Evidence produced", "Written supporting / refuting evidence; High / Medium / Low", "Real / fake "
         "label and a predicted box", "CheXagent: presence likelihood ratio with 95% CI. MAIRA-2: an "
         "uncalibrated presence score. Both: a box and its side"),
        ("Decision rule", "Judgment by the multimodal model", "Learned classifier output",
         "CheXagent only: predefined, frozen thresholds (Evidence Engine v1.0)"),
        ("Dependence on the assertion", "Not studied", "Not studied", "Measured for laterality (E1)"),
        ("Evaluation", "Downstream task accuracy and report metrics", "Accuracy, box overlap and agreement "
         "with ground-truth error scores", "Against labels and radiologist boxes (pre-specified); downstream "
         "fusion and editing, with checker-only baselines"),
    ], widths=[2.8, 4.2, 4.6, 4.9], size=8, caption="Prior approaches to checking generated findings against "
                                                   "the image, and this work (CXRAgent arXiv v2 and code at "
                                                   "commit 0514b489; Mahmood et al., MICCAI 2025).")
    d.p("**How this study differs.** We did not evaluate these systems ourselves, including EDV's multimodal "
        "validator. Our study differs in three ways. It measures, in a controlled experiment, how much a stated side "
        "changes the localization evidence of two general-purpose checkers. It collects presence and localization "
        "evidence without the report's assertion. And it states that evidence as a likelihood ratio with criteria set "
        "in advance, inside a workflow that also generates longitudinal reports.")

    # ---------------- methods
    d.h("3. Methods", 1)
    d.h("3.1 Study design and framework", 2)
    d.fig(fig1, "The four-step framework and its research questions. Step 1: a fine-tuned MedGemma writes a "
                "longitudinal report. Step 2: CheXagent collects presence and anatomical grounding evidence in two "
                "claim-blinded paths, independent screening of 13 predefined conditions (IXA) and verification of the "
                "conditions named in the report (EDV). Step 3: the frozen Evidence Engine assigns one of four evidence "
                "states, and the evidence is then compared with the report to give Agree, Not agree and Consider "
                "flags. A Not agree flag asks for review; it does not mean the finding is incorrect or refuted. Step 4: "
                "exploratory radiologist evaluation. The figure shows the intended workflow; the inputs used in each "
                "experiment are given in Sections 3.4 to 3.8. All drawings are schematic, not patient images.",
          width_cm=16)
    d.p("This retrospective study evaluated the four steps in Figure 1. In Step 1, a fine-tuned MedGemma writes a "
        "longitudinal report. In Step 2, CheXagent collects presence and localization evidence without seeing the "
        "report's assertions. In Step 3, a frozen rule labels the evidence, and the evidence is compared with the "
        "report to flag findings that may be unsupported and conditions that may be missing. In Step 4, two "
        "radiologists rated the outputs. Figure 1 shows the intended workflow. Public datasets lack some of its inputs "
        "(NIH, for example, has no prior reports), so Sections 3.4 to 3.8 state the inputs each experiment used.")
    d.p("**Analysis protocols.** Before each main analysis, we committed a written, version-controlled protocol that "
        "stated the data, models, prompts, measures, hypotheses and decision rules. It was committed before the model "
        "outputs were generated or, where an amendment says so, before they were read. Changes were made only as "
        "dated amendments. The protocols were not publicly registered, so we call these analyses pre-specified. "
        "Analyses added after results were known are labeled exploratory. The Evidence Engine departs from this in "
        "two ways, described in Section 3.6. Supplementary S9 lists each protocol with its commit and date. [TODO: "
        "ethics statement and IRB determination or exemption.]")

    d.h("3.2 Datasets and patient separation", 2)
    d.table(["Dataset", "Images used", "Labels", "Analyses"], [
        ("NIH ChestX-ray14 [NIH]", "Random sample of 5,000 images, one per patient; split 3,500 development and 1,500 test by iterative stratification on the six principal labels [Sechidis 2011]. Also 600 images from other patients, enriched for pulmonary edema, consolidation, "
         "pneumothorax and cardiomegaly (150 each), split 420 development and 180 test",
         "Image-level labels text-mined by the dataset authors from the original reports (not "
         "released); 13 of 14 labels (hernia excluded)", "Presence and engine evaluation (test); calibration "
         "(development). Enriched images: REFUTING band check and secondary analyses only"),
        ("NIH prior + current pairs", "The 499 test images whose patient has an earlier image; the prior is "
         "outside the 5,600 images", "Current image's labels", "Longitudinal setting of E4; the 20 NIH "
         "radiologist-review pairs are drawn from these"),
        ("NIH box subset", "947 radiologist boxes on 847 images (699 patients); test-split images excluded",
         "Radiologist boxes", "Grounding"),
        ("Indiana (Open-i) [Open-i]", "544 frontal images, selected per condition (enriched); split by image into "
         "381 development and 163 test", "Open-i's manually coded problem and MeSH terms for each report, mapped "
         "to 6 conditions by a fixed term list", "Presence; earlier CheXagent development (see text)"),
        ("VinDr-CXR [VinDr], Kaggle VinBigData release", "VinDr-CXR's training split as released on Kaggle "
         "(15,000 labeled images, each read independently by 3 radiologists, no consensus label); a "
         "label-independent random sample of 3,000", "Our rule (pre-specified, Amendment 2): present if at least "
         "2 of the 3 readers drew a box for it; their boxes. Pulmonary edema is not a class",
         "Presence; engine evaluation; laterality (one-sided findings)"),
        ("MIMIC-CXR [MIMIC-CXR] review pairs", "46 prior + current pairs: 26 from an earlier evaluation set and 20 "
         "from the team's held-out set; five share a patient with another pair", "The radiologist's report of the current study "
         "(with its comparison to the prior)", "Radiologist evaluation (exploratory)"),
    ], widths=[3.6, 5, 4.4, 3.5], caption="Datasets.", size=8.5)
    d.fig(FIGV / "manuscript_flow.png", "Study flow. How each analysis set was formed from the three datasets, with "
                                       "exclusions and the experiments that use each set.", width_cm=16)
    d.p("**Patient separation.** The NIH random sample and the enriched images contain one image per patient. No "
        "patient appears in more than one of the four NIH groups (development and test, random and enriched: 3,500, "
        "1,500, 420 and 180 patients). Each of the 499 prior images belongs to the same patient as its test-split "
        "current image and lies outside all four groups. The 20 NIH radiologist-review pairs come from these 499 "
        "pairs, so they appear in both E4 and the radiologist evaluation. The 947 grounding findings come from 699 "
        "patients, and 42 of these patients also have a different image in the test split. Indiana was split by "
        "image. The VinDr-CXR and Indiana files give no patient identifiers. Separation between the MIMIC-CXR "
        "fine-tuning data and the 46 MIMIC-CXR review pairs has not yet been verified [TODO Jay: confirm that none of "
        "the 46 pairs was used for training, validation or checkpoint selection].")
    d.p("**Our own earlier use of the evaluation data.** Being left out of a model's training is not the same as "
        "being left out of our research process. The 544 Indiana images were our first CheXagent development set. We "
        "chose CheXagent as the default checker, and \"Is there {condition}?\" as its question, after seeing its "
        "results on them. No threshold or calibration in any reported analysis was fitted on Indiana. The NIH test "
        "images were used for raw-score checks before the Evidence Engine protocol and for the engine's first "
        "evaluation before its REFUTING amendment (Section 3.6). VinDr-CXR data were first obtained after their "
        "evaluation had been pre-specified. Dates are in Supplementary S9.")

    d.h("3.3 Models and training provenance", 2)
    d.table(["Role", "Model", "Version and runtime"], [
        ("Checker", "CheXagent-2-3b [CheXagent]", "StanfordAIMI/CheXagent-2-3b, the same snapshot in every experiment "
         "[CheXagent-2-3b]; bf16; greedy decoding"),
        ("Checker", "MAIRA-2 [MAIRA-2]", "Revision 795a2b1c; bf16 (8-bit in the laterality test); greedy decoding"),
        ("Report generator", "MedGemma 1.5 4B, base [MedGemma 1.5]", "Ollama model medgemma1.5:4b, 4-bit (Q4_K_M); "
         "temperature 0. Its match to Google's released weights was not verified"),
        ("Report generator", "MedGemma 1.5 4B, fine-tuned [MedGemma 1.5]", "Supervised then reinforcement-learning "
         "fine-tuning on MIMIC-CXR comparison reports [MIMIC-CXR]; revision e346cb1; bf16; greedy decoding"),
        ("Report reader", "Qwen3.8, 27.3B parameters, local copy", "Ollama, 4-bit (Q4_K_M); temperature 0; thinking "
         "disabled. Used for every report reading in this study"),
    ], widths=[3, 4.8, 8.7], caption="Models used. Snapshot identifiers, file hashes and software versions are in "
                                     "Supplementary S2.", size=8.5)
    d.table(["Dataset", "CheXagent development", "MAIRA-2 development", "Overlap with our evaluation images"], [
        ("NIH ChestX-ray14", "Listed among CheXagent's 32 source datasets; the authors state that official or traditional splits were followed [CheXagent]", "Image encoder (RAD-DINO-MAIRA-2) trained with self-supervised learning on data including 112,120 NIH images; not in report training [MAIRA-2; RAD-DINO]", "CheXagent: dataset overlap documented. Of our 5,600 NIH images, 5,036 (89.9%) are in NIH's official training/validation list and 564 in its official test list; whether CheXagent-2-3b was trained on them is not documented. MAIRA-2's image encoder: "
         "likely, as it used the full dataset"),
        ("VinDr-CXR", "Listed among the source datasets [CheXagent]", "Not listed", "CheXagent: image-level "
         "overlap suspected, not confirmed; our images come from VinDr-CXR's official training split"),
        ("Open-i (Indiana)", "Listed among the 32 source datasets, but stated to be held out from training [CheXagent]", "Used only as an external test set [MAIRA-2]",
         "None documented"),
        ("MIMIC-CXR", "Listed", "Included", "Dataset overlap documented for both; image-level unknown for the 46 "
         "review pairs"),
    ], widths=[3, 4.6, 4.6, 4.3], size=8.5,
       caption="Training provenance as documented in each model's paper or model card. The CheXagent-2-3b model "
               "card documents no training data and cites arXiv:2401.12208; version 2 of that paper describes a "
               "3.1-billion-parameter CheXagent and its 32 source datasets. That the released checkpoint was "
               "trained as described there is assumed, not verified. Overlap is not inferred from model "
               "performance.")

    d.h("3.4 Step 1: longitudinal report generation (RQ1)", 2)
    d.p("**Fine-tuned report generator.** The team fine-tuned MedGemma 1.5 4B to write comparison reports. Each "
        "training example paired a prior and a current MIMIC-CXR image with the prior report and the clinical "
        "indication. The target was the radiologist's report of the current study, which describes interval change "
        "and gives an impression. Training used a MIMIC-CXR subset of 3,548 patients with two time points, with 5% of "
        "patients (177) held out for validation. Supervised fine-tuning (SFT) with low-rank adaptation [LoRA] came "
        "first. Reinforcement learning (RL) with group relative policy optimization [GRPO] followed. Its reward was "
        "the RadGraph-XL partial F1 [RadGraph-XL] plus a penalty for truncated outputs. Step 600 of RL was selected on "
        "the validation patients. Hyperparameters are in Supplementary S2. These details come from the training "
        "team's description [TODO Jay: confirm the training details here and in Supplementary S2]. Fine-tuning used "
        "only MIMIC-CXR, so no NIH image was used in it. MedGemma's own pretraining data are described in [MedGemma; "
        "MedGemma 1.5].")
    d.p("**Configurations used in this study.** In its training format, the model receives the prior and current "
        "images, the prior report and the clinical indication. NIH pairs have no prior report or indication, so "
        "placeholders were used (\"Not available.\" and \"Not provided.\"). For the MIMIC-CXR review pairs, the prior "
        "report and indication were provided. The base MedGemma received the prior and current images with an "
        "instruction to note change, through a 4-bit runtime rather than bf16 (Table 3).")

    d.h("3.5 Step 2: claim-blinded evidence collection (RQ2)", 2)
    d.p("**Two evidence paths.** In claim-blinded verification (EDV in Figure 1), CheXagent is asked only about the "
        "conditions the report names. In independent screening (IXA), it is asked about all 13 conditions on every "
        "image, whatever the report says. In both paths it receives the image and a condition name. It never receives "
        "the report text, the asserted presence, the certainty or the side, but it does know which condition is being "
        "tested. Both paths use the same model, so their evidence is not independent. Presence scores used the current "
        "image alone, except in E4 settings (b) and (c) and for the NIH radiologist-review pairs, where they used the "
        "prior and current images together. Localization always used the current image.")
    d.p("**What claim-blinding does and does not mean.** We keep five ideas apart. Claim-blinding is a property of "
        "the checker's inputs. Patient separation means that no patient contributes images to both development and "
        "evaluation data (Section 3.2). Independence of rule development and evaluation means that a rule is fixed "
        "before its evaluation data are examined, and Section 3.6 states where this did not hold. Training "
        "independence means that the evaluation images were not in a model's training data, which is documented only "
        "at the dataset level (Table 4). Finally, MedGemma, CheXagent and MAIRA-2 were trained on overlapping public "
        "data, including MIMIC-CXR, so their errors may be correlated even when one model never sees the other's "
        "output. Claim-blinding does not make the models statistically independent, and we did not measure how "
        "correlated their errors are.")
    d.p("**Presence score.** CheXagent was asked \"Is there {condition}?\". Its score, p_present, is the probability "
        "of \"Yes\" relative to \"No\" as the first answer word. MAIRA-2 has no question-answering mode, so we scored "
        "a fixed positive sentence and a fixed negative sentence after its standard report prompt, and used the "
        "positive sentence's share of their combined probability (details in Supplementary S1).")
    d.p("**Localization.** CheXagent was asked to \"locate the following phrase: {condition}\", and MAIRA-2 received "
        "the condition name as its grounding phrase. Side words were never included, except in the side-naming arms "
        "of E1. We call side-free prompts laterality-blinded localization and prompts that include a side "
        "laterality-conditioned localization. Each box was assigned a side from its center (the patient's right is on "
        "the image's left). A box crossing the middle of the image (left edge left of 40% of the width and right edge "
        "right of 60%) counted for both sides. A case with no box agreed with neither side.")

    d.h("3.6 Step 3: calibrated evidence assessment (RQ3)", 2)
    d.p("For six principal conditions (cardiomegaly, pleural effusion, pneumothorax, consolidation, pulmonary edema "
        "and atelectasis), Platt calibration [Platt 1999] on NIH development data turns p_present into a calibrated "
        "probability. From it we compute a likelihood ratio [Diagnostic LR] with a 95% CI from 1,000 bootstrap refits. "
        "The rule has four states:")
    d.bullets([
        "**SUPPORTING:** the lower 95% bound of the likelihood ratio is at least 5.",
        "**REFUTING:** the upper bound is at most 0.2, and a second check on the development data (the band check) "
        "also gives an upper bound of at most 0.2 for the score band that contains p_present.",
        "**UNCERTAIN,** reported as indeterminate: neither criterion is met.",
        "**INSUFFICIENT DATA:** the score is outside the range the development data cover, or the condition has fewer "
        "than 20 development positives.",
    ])
    d.p("The rule, its parameters and file checksums were frozen on 2026-09-27 as Evidence Engine v1.0. Formulas and "
        "exact cut-offs are in Supplementary S8.")
    d.p("**Development history.** Two departures from our protocol practice apply. First, the engine's protocol was "
        "written after raw CheXagent scores on the NIH test images had been examined in an earlier calibration study, "
        "though before any engine state was evaluated on them. Second, the original REFUTING rule (likelihood-ratio "
        "bound only) missed its criterion for some conditions on those images, so we added the band check and "
        "evaluated the amended rule on the same images. NIH REFUTING results for v1.0 are therefore test-informed and "
        "are reported next to the original rule. The SUPPORTING rule was evaluated once and not changed. The VinDr-CXR "
        "evaluation of the frozen engine was pre-specified before any VinDr-CXR data were obtained.")
    d.p("**Provisional cut-offs.** For seven more conditions (pneumonia, infiltration, emphysema, nodule, mass, "
        "fibrosis and pleural thickening), cut-offs were fitted the same way. A state was used only if it passed a "
        "pre-specified check on the NIH test split, which is also the E4 test set. Five SUPPORTING states and one "
        "REFUTING state (nodule) passed (Supplementary S8). They are used only by the E4 editing rule, which is "
        "therefore not fully independent of its test set.")
    d.p("**Verification flags.** The evidence is compared with the report only after it is collected. For a "
        "condition the report states, the flag is Agree when the evidence is SUPPORTING and, if the report gives a "
        "side, CheXagent's box is on that side. Otherwise the flag is Not agree. This covers indeterminate or refuting "
        "evidence, evidence leaning against the finding (likelihood ratio below 1), a box on the opposite side, and "
        "no box. A condition the report does not state is marked Consider when screening finds SUPPORTING evidence. "
        "Flags are shown to the reader and do not change the report. A Not agree flag asks the reader to look again; "
        "it does not mean the finding is incorrect. Interval-change wording and devices are not checked.")

    d.h("3.7 Experiments", 2)
    d.p("The experiments keep their protocol names (E1 to E5). E1 (laterality conditioning) and E3 (grounding) "
        "address RQ2b. E2 (presence) and E4 score fusion address RQ2a. The Evidence Engine evaluation addresses RQ3, "
        "and E4 report editing and the radiologist evaluation address RQ4.")
    d.p("**E1, laterality conditioning (VinDr-CXR, pre-specified).** We used 153 findings marked on one side only "
        "(pleural effusion 104, consolidation 24, pneumothorax 15, atelectasis 10). Each checker localized each "
        "finding three times: with no side, with the true side and with the opposite side named. The primary "
        "endpoint was the positive likelihood ratio (LR+) for side-free prompts, which compares how often a box fell "
        "on a side when that side was the true side with how often it did when it was not. It was supported if its "
        "lower 95% bound was above 1. The co-primary endpoint was the increase in opposite-side agreement from "
        "side-free to opposite-side prompts (one-sided exact McNemar test, Holm-adjusted across the two models). "
        "Intervals were clustered by image.")
    d.p("**E2, presence (pre-specified).** We compared the AUC of CheXagent and MAIRA-2 for each dataset and labeled "
        "condition (29 comparisons). The criterion was a 95% CI for the difference above 0. Comparisons with fewer "
        "than 10 positives were reported but not counted.")
    d.p("**E3, grounding (pre-specified).** Each checker localized 947 NIH findings that have radiologist boxes, from "
        "the side-free condition name. A hit meant that the best box overlapped the radiologist's box by at least a "
        "set intersection over union (IoU). The primary measure was recall at IoU 0.5. Secondary measures were recall "
        "at IoU 0.3, the pointing game [pointing game] and union-of-boxes recall.")
    d.p("**E4, use with generated reports.** The report reader (Table 3) read each MedGemma report for 13 conditions. "
        "It had to quote the sentence it relied on, and an answer whose quote was not in the report counted as not "
        "stated. The report score was 1 for stated, 0.5 for possible and 0 for not stated. E4 had three parts:")
    d.bullets([
        "*Score fusion (pre-specified):* each checker's score was converted, without labels, to its percentile among "
        "that checker's scores and averaged with the report score. The hypotheses were that fusion with CheXagent "
        "beats the report alone and beats fusion with MAIRA-2, in mean AUC over conditions with at least 10 positives.",
        "*Checker-only baselines (exploratory, added in review):* each checker's score alone on the same images.",
        "*Report editing (pre-specified secondary):* a stated condition is removed if CheXagent's evidence is against "
        "it, and pleural effusion or cardiomegaly is added if the evidence supports it. The rule was fixed before the "
        "E4 protocol. It uses the engine states for the six principal conditions and the provisional states for the "
        "other seven. When the engine returns INSUFFICIENT DATA because the score is outside its range, the rule falls "
        "back to treating p_present of 0.5 or more as supporting and below 0.5 as against. This fallback is not part "
        "of Evidence Engine v1.0 and was not stated in the E4 protocol. The rule's design was based on reliability "
        "figures that included NIH test images. Its effect is summarized by balanced accuracy (Supplementary S7).",
    ])
    d.p("E4 used three settings: (a) base MedGemma on 1,500 single test images; (b) base MedGemma on the 499-pair "
        "subset, with prior and current images given to all models; and (c) the fine-tuned MedGemma on the same 499 "
        "pairs in its training format, with placeholders for the prior report and indication. Settings (b) and (c) "
        "use a subset of (a)'s images and share checker readings, so the three are related evaluations, not "
        "independent replications.")
    d.p("**E5, additional checks (exploratory).** Alternative MAIRA-2 scores; the side named in the localization "
        "phrase (40 NIH pneumothorax cases); CheXagent given two images versus one; and grounding without "
        "cardiomegaly.")

    d.h("3.8 Step 4: exploratory radiologist evaluation (RQ4)", 2)
    d.p("**What was rated.** For each finding, the radiologists rated four separate things, not overall report "
        "quality: (1) whether a finding MedGemma stated is present on the current image; (2) whether CheXagent's flag "
        "for it (Agree or Not agree) is correct; (3) whether MedGemma's description of change from the prior "
        "examination is correct; and (4) whether CheXagent's box marks the right place. They also rated conditions "
        "found only by CheXagent's screening and conditions in the reference report that neither model stated.")
    d.p("**Cases.** The evaluation is exploratory and is not a clinical validation cohort. It covered 66 prior and "
        "current pairs: 20 NIH pairs from the 499 used in E4, 26 MIMIC-CXR pairs from an earlier evaluation set and "
        "20 from the team's held-out MIMIC-CXR set. Pairs were chosen to include the six principal conditions, so the "
        "set is enriched and not random. Five MIMIC-CXR pairs share a patient with another pair, because the earlier "
        "image of one pair is the current image of another.")
    d.p("**Outputs shown.** For each pair, the fine-tuned MedGemma wrote a report in its training format. The report "
        "reader listed the conditions the report stated and the change it described for each. CheXagent, without the "
        "report, scored each condition from the current image for MIMIC-CXR pairs and from the prior and current "
        "images for NIH pairs. Its evidence was shown as the flags of Section 3.6, and it boxed each finding MedGemma "
        "stated.")
    d.p("**Readers and scoring.** Two radiologists [TODO: qualifications and years of experience] took part. Reader A "
        "rated 53 pairs (163 findings) and Reader B 32 pairs (98 findings), and both rated the same 19 pairs (53 "
        "findings). Each page showed the prior, current and boxed images, the reference report, MedGemma's report "
        "and one row per finding, so readers were not blinded to the reference report or the model outputs. Each item "
        "was scored from 1 (completely incorrect) to 5 (completely correct) or left blank if it could not be judged. "
        "Scores of 3 to 5 counted as correct and 1 to 2 as incorrect. When a reader scored the same finding on two "
        "forms, the score from form A (Reader A) or form B (Reader B) was used. Emphysema and pleural thickening were "
        "excluded because they are hard to judge on a radiograph. Findings rated by both readers count once per "
        "reader (rating events). All analyses were chosen after the scores were seen. Inter-reader agreement used "
        "percent agreement and linearly weighted κ [Cohen 1968]. MIMIC-CXR material was shared only under the "
        "PhysioNet data use agreement.")

    d.h("3.9 Statistical analysis", 2)
    d.p("AUC is the Mann-Whitney statistic [Hanley-McNeil 1982]. CIs for AUCs, recalls, paired differences and κ use "
        "2,000 bootstrap resamples with fixed seeds [Davison-Hinkley]. Proportions use Wilson intervals [Wilson 1927], "
        "and differences in proportions use Newcombe's hybrid score interval [Newcombe 1998]. Paired proportions use "
        "exact McNemar tests [McNemar 1947], with Holm adjustment [Holm 1979] where stated. Means over conditions "
        "include conditions with at least 10 positives.")
    d.p("**Likelihood-ratio intervals for evidence states.** For each engine state we report its observed likelihood "
        "ratio, P(state | positive) / P(state | negative). The pre-specified bootstrap interval broke down when no "
        "positive, or only a few, fell in a state. After a post hoc audit of the results, we instead report score "
        "intervals for a ratio of two independent proportions [Koopman 1984; Miettinen-Nurminen 1985]. These stay "
        "defined when a count is zero but can be too narrow in small, unequal samples [Fagerland 2015]. Point "
        "estimates and the engine's cut-offs did not change, and the original intervals are in Supplementary S10. The "
        "E1 LR+ keeps its pre-specified interval.")
    d.p("**Multiplicity.** As pre-specified, E1's co-primary test was Holm-adjusted, while the 29 E2 comparisons and "
        "the six E4 fusion hypotheses were tested without adjustment. Exploratory Holm adjustments of both are in "
        "Supplementary S7.")

    # ---------------- results
    d.h("4. Results", 1)
    d.h("4.1 Longitudinal report generation (RQ1)", 2)
    d.p("These were exploratory, descriptive analyses. The 499 NIH prior-current pairs come from a dataset and "
        "hospital not used in fine-tuning. On them, the fine-tuned MedGemma used comparison language in 487 reports "
        "(Table 5). Base MedGemma, given the same two images and an instruction to note change, did so in 3 of 499. "
        "Comparison language was found by a word search for terms such as prior, interval, unchanged, new or worsen. "
        "The fine-tuned reports also identified labeled conditions better. The mean AUC of the report score was 0.593 "
        "vs 0.545 (difference, +0.049; 95% CI: +0.025, +0.073). The largest gains were for consolidation, "
        "atelectasis, pneumothorax and pleural effusion. Both models rarely mentioned emphysema, nodules, fibrosis or "
        "pleural thickening.")
    d.table(["Measure (499 NIH pairs)", "Base MedGemma", "Fine-tuned MedGemma"], [
        ("Reports using comparison language (word search)", "3", "487"),
        ("Mean AUC of report score (9 conditions)", "0.545", "0.593"),
        ("Pleural effusion AUC (45 positives)", "0.775", "0.818"),
        ("Atelectasis AUC (41 positives)", "0.553", "0.665"),
        ("Consolidation AUC (17 positives)", "0.514", "0.669"),
        ("Pneumothorax AUC (16 positives)", "0.499", "0.586"),
        ("Fusion with CheXagent: gain over CheXagent alone", "-0.004", "-0.003"),
    ], widths=[7.5, 4, 4], size=8.5,
       caption="Base and fine-tuned MedGemma on the same NIH pairs. Per-condition values are point estimates "
               "without CIs; the mean difference is +0.049 (+0.025 to +0.073).")
    d.p("The two models also differ in quantization, runtime and input format, so this comparison does not isolate "
        "the effect of fine-tuning. The fine-tuned model also ran without the prior report and indication it was "
        "trained with. NIH labels describe only the current image, so they cannot test interval-change statements. "
        "Radiologists rated those statements (Section 4.5).")
    d.p("**Answer to RQ1.** Fine-tuning changed what MedGemma writes. Its reports used comparison language and "
        "identified labeled conditions somewhat better than the base model's. Because of the configuration "
        "differences, this does not isolate the effect of SFT and RL, and comparison language does not show that the "
        "described changes are correct.")

    d.h("4.2 Finding-presence evidence (RQ2a)", 2)
    d.fig(fig3, "Presence AUC of CheXagent (blue) and MAIRA-2 (orange) with 95% CIs, by dataset and condition. "
                "Left numbers: positives / images.")
    d.p("CheXagent's presence AUC was higher than MAIRA-2's in all 29 comparisons, and the pre-specified criterion was "
        "met in 26 (Supplementary S3). It was not met for NIH consolidation (+0.101; 95% CI: -0.004, +0.211), NIH "
        "pneumonia (9 positives) or NIH infiltration, where both models were near chance. With an exploratory Holm "
        "adjustment, all 26 stayed below 0.05 (each adjusted p = 0.029, a value set by the number of bootstrap "
        "resamples). On Indiana, which CheXagent's authors held out from training and MAIRA-2 used only as an "
        "external test set, the criterion was met for all 6 conditions (differences +0.091 to +0.349). We had seen "
        "CheXagent's results on these images before (Section 3.2). NIH and VinDr-CXR are among CheXagent's documented "
        "source datasets, so differences there may be inflated.")
    d.p("**Fusion.** All six pre-specified fusion hypotheses were supported (Table 6; Figure 4). Adding CheXagent's "
        "evidence raised mean AUC over the report score alone by 0.306, 0.291 and 0.244 in settings (a), (b) and (c). "
        "With the fine-tuned MedGemma, in setting (c), it went from 0.593 to 0.837. Fusion with CheXagent also beat "
        "fusion with MAIRA-2, by +0.144 to +0.162.")
    d.p("**Checker-only baseline.** CheXagent's score alone was as discriminative as the combination in every setting "
        "(differences -0.002, -0.004 and -0.003, with upper 95% bounds of -0.002, -0.002 and +0.004). The gain over "
        "the report came from CheXagent's own detection, and MedGemma's findings added no further discrimination. "
        "Fusion with MAIRA-2 improved slightly on MAIRA-2 alone (Supplementary S7).")
    d.table(["Setting", "Report alone", "CheXagent alone*", "Fused, CheXagent", "MAIRA-2 alone*", "Fused, MAIRA-2"], [
        ("(a) Base, single image (1,500)", "0.557", "0.866", "0.863", "0.695", "0.711"),
        ("(b) Base, prior + current (499)", "0.545", "0.840", "0.835", "0.667", "0.673"),
        ("(c) Trained, prior + current (499)", "0.593", "0.840", "0.837", "0.667", "0.693"),
    ], widths=[4.4, 2.2, 2.4, 2.4, 2.4, 2.4], size=8.5,
       caption="Mean AUC over conditions with at least 10 positives (12 in a; 9 in b and c). *Exploratory "
               "baselines added in review. Pre-specified differences: fused CheXagent minus report alone "
               "+0.306, +0.291, +0.244; fused CheXagent minus fused MAIRA-2 +0.152, +0.162, +0.144 (all CIs "
               "above 0).")
    d.fig(fig4, "Mean AUC of the report score alone, each checker alone (exploratory baselines) and each fused "
                  "score (pre-specified), in the three settings, with 95% CIs.", width_cm=15)
    d.p("**Scoring MAIRA-2 (exploratory).** Our MAIRA-2 score could understate MAIRA-2. On 300 development images, a "
        "score built from 10 sampled MAIRA-2 reports matched MAIRA-2's own statements most closely (AUC 0.959 against "
        "its greedy report) but detected labeled conditions less well than the pre-specified score (mean AUC 0.777 vs "
        "0.828). The pre-specified score was the best of the four we tried (Supplementary S5).")
    d.p("**Answer to RQ2a.** Yes, compared with generated reports alone. Adding claim-blinded CheXagent evidence "
        "raised mean AUC by 0.24 to 0.31 and did better than adding MAIRA-2's. However, CheXagent alone performed as "
        "well as the combination, so the combination did not improve on the checker by itself.")

    d.h("4.3 Localization evidence and laterality conditioning (RQ2b)", 2)
    d.fig(FIGV / "manuscript_laterality_schematic.png",
          "Schematic of the three prompt arms of the laterality experiment, for one right-sided finding. The "
          "drawing is illustrative only; it is not a radiograph and does not show model output. Quantitative "
          "results are in Figure 6 and Section 4.3.", width_cm=15)
    d.fig(fig2, "Side agreement on 153 one-sided VinDr-CXR findings, by prompt.", width_cm=16)
    d.p("When the prompt named the opposite side, CheXagent placed a box on that side in 86% of findings (95% CI: "
        "79%, 91%) and MAIRA-2 in 99% (96%, 100%). From side-free to opposite-side prompts, opposite-side agreement "
        "rose from 14% to 86% for CheXagent and from 41% to 99% for MAIRA-2 (discordant pairs 109/0 and 89/0; "
        "Holm-adjusted p < 10^-26 for both). With side-free prompts, CheXagent's boxes covered the true side in 99% "
        "of findings and the opposite side in 14%. These overlap because boxes crossing the midline count for both "
        "sides. The resulting LR+ was 6.73 (95% CI: 4.78, 10.52), so the primary endpoint was supported. For MAIRA-2 "
        "the values were 54% and 41% (LR+ 1.31; 95% CI: 0.99, 1.80), which is inconclusive. In an exploratory check "
        "on 40 NIH pneumothorax cases, both checkers boxed whichever side the phrase named, true or opposite, in 40 "
        "of 40 cases.")
    d.p("Grounding is a separate question from presence. A box can sit in a plausible place even when the diagnosis "
        "is wrong, and a correct diagnosis can be poorly localized.")
    d.table(["Measure", "CheXagent", "MAIRA-2", "Difference [95% CI]"], [
        ("Recall at IoU 0.5 (primary)", "23.3%", "19.0%", "+4.3 [+1.7, +7.0]"),
        ("Recall at IoU 0.3", "52.5%", "30.3%", "+22.2 [+18.8, +25.6]"),
        ("Pointing game", "68.5%", "40.0%", ""),
        ("Mean IoU", "0.31", "0.22", ""),
        ("No box returned", "9 (1%)", "127 (13%)", ""),
    ], widths=[5, 3, 3, 4.5], caption="Grounding on 947 NIH radiologist boxes (pre-specified; image-clustered CIs).")
    d.p("At the strict standard (IoU 0.5), each checker matched about one in five radiologist boxes. CheXagent "
        "matched more at looser standards. MAIRA-2 more often returned no box (74 of 116 pneumonia cases) but matched "
        "cardiomegaly boxes better (100% vs 70% at IoU 0.5). Without cardiomegaly (exploratory), recall at IoU 0.5 was "
        "15.1% vs 4.8%. Patient-clustered intervals were similar (+1.5 to +7.3 points at IoU 0.5). Examples are in "
        "Supplementary S6.")
    d.p("**Answer to RQ2b.** Naming a side largely decided which side both checkers localized, even when the side was "
        "wrong. Without a stated side, CheXagent's localization distinguished the reference side from the opposite "
        "side, while MAIRA-2's result was inconclusive. Box overlap with radiologist boxes was modest for both.")

    d.h("4.4 Calibrated evidence assessment (RQ3)", 2)
    d.p("Assigning a state is not the same as showing that the state has the intended strength. We judged each state "
        "by whether its observed likelihood ratio met its criterion, using unrounded values: a lower 95% bound of at "
        "least 5 for SUPPORTING and an upper bound of at most 0.2 for REFUTING (Table 8). On the 1,500 NIH test "
        "images, the engine assigned SUPPORTING to 0.9% to 7.5% of images per condition, REFUTING to 0% to 58.5%, "
        "INSUFFICIENT DATA to at most 0.5%, and UNCERTAIN to the rest.")
    d.p("**Supporting evidence on NIH images.** SUPPORTING likelihood ratios ranged from 11.1 (atelectasis) to 21.3 "
        "(pulmonary edema). The lower bound reached 5 for five conditions. Consolidation was the exception. SUPPORTING "
        "was assigned to 13 images (3 of 27 positives), and its likelihood ratio of 16.4 (95% CI: 4.95, 50.1) did not "
        "establish the target. These states were fixed before any engine result on these images was seen, although "
        "raw CheXagent scores on them had been examined earlier.")
    d.p("**Refuting evidence on NIH images.** No NIH REFUTING result met its criterion under either the original or "
        "the amended rule. Atelectasis came closest under v1.0 (0.037; 95% CI: 0.007, 0.201). Pulmonary edema had no "
        "refuted positive, but with only 10 positives its upper bound was 1.45. The amendment reduced refuted "
        "positives from 9 to 8 of 77 for pleural effusion and from 5 to 1 of 93 for atelectasis, and it removed "
        "REFUTING for consolidation. Pleural effusion fell furthest short: 8 of 77 effusions (10%) were classified as "
        "refuting.")
    d.p("**Frozen rule on VinDr-CXR (pre-specified).** Three conditions had at least 20 positives. SUPPORTING "
        "likelihood ratios were 18.3 for cardiomegaly, 94.8 for pleural effusion and 36.2 for consolidation, all with "
        "lower bounds above 5. No positive image was refuted: 0 of 358 cardiomegaly cases (upper bound 0.020) and 0 "
        "of 120 effusions (0.040), while 1,434 of 2,642 and 2,224 of 2,880 negative images were refuted. The REFUTING "
        "criterion was therefore met for these two conditions. Consolidation is never refuted under the frozen rule, "
        "and pneumothorax, atelectasis and pulmonary edema could not be evaluated. These images come from VinDr-CXR's "
        "official training split, one of CheXagent's source datasets. CheXagent may have seen them in training, so "
        "these results may overstate performance on new images.")
    d.table(["Condition", "NIH: SUPPORTING", "NIH: REFUTING, original rule", "NIH: REFUTING, v1.0 "
             "(test-informed)", "VinDr: SUPPORTING", "VinDr: REFUTING"], [
        ("Cardiomegaly", "15.1 (9.60, 22.3)", "0.048 (0.008, 0.243); 1/35", "0.048 (0.008, 0.243); 1/35",
         "18.3 (15.1, 22.2)", "0 (0, 0.020); 0/358"),
        ("Pleural effusion", "14.7 (10.9, 19.5)", "0.193 (0.103, 0.343); 9/77", "0.190 (0.098, 0.351); 8/77",
         "94.8 (60.3, 148.8)", "0 (0, 0.040); 0/120"),
        ("Pneumothorax", "20.6 (10.5, 35.6)", "0.333 (0.059, 1.55); 1/18", "0.333 (0.059, 1.55); 1/18",
         "Not evaluable (15 positives)", "Not evaluable"),
        ("Consolidation", "16.4 (4.95, 50.1)", "0.827 (0.145, 4.16); 1/27", "Not assigned",
         "36.2 (16.7, 71.8)", "Not assigned"),
        ("Pulmonary edema", "21.3 (9.50, 37.6)", "0 (0, 1.45); 0/10", "0 (0, 1.45); 0/10", "Not labeled",
         "Not labeled"),
        ("Atelectasis", "11.1 (7.80, 15.5)", "0.120 (0.052, 0.268); 5/93", "0.037 (0.007, 0.201); 1/93",
         "Not evaluable (10 positives)", "Not evaluable"),
    ], widths=[2.6, 2.6, 3.0, 3.0, 2.6, 2.7], size=8,
       caption="Observed likelihood ratios of Evidence Engine states (rule 5 / 0.2) with score 95% CIs; after the "
               "semicolon, positives classified as refuting / all positives. NIH: 1,500 random test images. "
               "VinDr-CXR: 3,000 images. SUPPORTING and the original REFUTING rule were pre-specified; the v1.0 "
               "REFUTING rule was amended after the original results were seen and evaluated on the same NIH "
               "images. Pre-specified bootstrap intervals: Supplementary S10.")
    d.p("**Answer to RQ3.** In part. Supporting evidence met its criterion for five of six conditions on NIH images "
        "and for all three evaluable conditions on VinDr-CXR. Refuting evidence met its criterion only on VinDr-CXR, "
        "for cardiomegaly and pleural effusion, where training overlap is possible. No NIH refuting result met it.")

    d.h("4.5 Report assessment and radiologist evaluation (RQ4)", 2)
    d.p("**Automatic report editing.** With base MedGemma in setting (a), the editing rule changed balanced accuracy "
        "by +0.015 (+0.008 to +0.021). Pooled sensitivity rose from 0.113 to 0.145 and specificity fell from 0.989 to "
        "0.986. All 81 changes were additions of pleural effusion or cardiomegaly. By the NIH labels, 22 of them were "
        "correct and 59 were not. With the fine-tuned MedGemma in setting (c), the change was -0.0005 (95% CI: "
        "-0.001, -0.000, at three decimals), because the rule rarely triggered: there was one correct removal and seven "
        "incorrect additions. Using the other setting's summary gave the same conclusions (+0.019 in a; -0.0005 in c), "
        "and removing the provisional states or the fallback changed no edit (Supplementary S7).")
    d.p("**Radiologist evaluation.** All results below are exploratory and count rating events (Section 3.8). "
        "Radiologists rated 97 of 134 MedGemma findings correct (72%; 95% CI: 64%, 79%): Reader A 59 of 80 (74%) and "
        "Reader B 38 of 54 (70%).")
    d.p("**Verification flags.** Findings CheXagent did not support were rated incorrect more often (Table 9): 27 of "
        "73 (37%; 95% CI: 27%, 48%), against 10 of 60 (17%; 95% CI: 9%, 28%) for supported findings. The difference "
        "pointed the same way for each reader and for the reference report, but for Reader B its interval included "
        "zero. Not agree flags marked 27 of the 37 findings rated incorrect (73%; 95% CI: 57%, 85%). They also marked "
        "46 of the 96 findings rated correct (48%; 95% CI: 38%, 58%). Not agree came from indeterminate evidence for "
        "57 findings (16 rated incorrect), evidence leaning against the finding for 9 (7 incorrect) and a box on the "
        "opposite side for 7 (4 incorrect). No reviewed finding reached REFUTING evidence. Table 9 covers 133 of the "
        "134 rated findings. The remaining one, gastric distension, was shown as \"Not agree (not located)\".")
    d.table(["Rated by", "Agree (supported): rated incorrect", "Not agree: rated incorrect",
             "Difference in % incorrect (95% CI)"], [
        ("Reader A", "6 of 38 (16%)", "15 of 41 (37%)", "+21 points (+1, +38)"),
        ("Reader B", "4 of 22 (18%)", "12 of 32 (38%)", "+19 points (-6, +40)"),
        ("Both readers (rating events)", "10 of 60 (17%)", "27 of 73 (37%)", ""),
        ("Reference report (incorrect = not in the report)", "18 of 48 (38%)", "34 of 56 (61%)",
         "+23 points (+4, +40)"),
    ], widths=[4.6, 3.8, 3.8, 4.3], size=8.5,
       caption="MedGemma findings rated incorrect, by CheXagent flag (exploratory; selected cases; readers not "
               "blinded).")
    d.p("**Additional findings from screening.** Conditions found by screening but not stated by MedGemma were rated "
        "correct in 28 of 41 cases by Reader A (68%; 95% CI: 53%, 80%) and 12 of 13 by Reader B (92%; 95% CI: 67%, "
        "99%); 18 of 44 appeared in the reference report.")
    d.p("**Change descriptions and boxes.** Radiologists rated 101 of 132 change descriptions correct (77%; 95% CI: "
        "69%, 83%): 56 of 72 when a change was stated and 45 of 60 when none was. They rated 72 of 128 CheXagent "
        "boxes as correctly placed (56%; 95% CI: 48%, 65%): Reader A 50 of 74 (68%) and Reader B 22 of 54 (41%).")
    d.p("**Inter-reader agreement.** Both readers rated findings on 16 of the 19 shared pairs (the other 3 had no "
        "rated findings). They gave the same verdict for 71% of MedGemma findings (n = 42), 74% of flags (n = 42), 69% "
        "of change descriptions (n = 32) and 72% of boxes (n = 29). Linearly weighted κ on the five-point scores was "
        "0.43 (95% CI: 0.24, 0.60) for findings, 0.22 (0.01, 0.42) for flags, 0.13 (-0.13, 0.38) for change and 0.25 "
        "(0.01, 0.46) for boxes. Each reader agreed with the reference report about whether a finding was present for "
        "about half of the findings (Reader A 45% of 137; Reader B 57% of 79).")
    d.p("**Answer to RQ4.** In this exploratory evaluation, findings CheXagent did not support were rated incorrect "
        "about twice as often as supported findings, and most additional findings from screening were rated correct. "
        "The flags therefore pointed to findings worth a second look. They also marked about half of the findings "
        "rated correct, and automatic editing gave little benefit. The evaluation does not show better radiologist "
        "accuracy, faster reading or better patient outcomes.")

    d.h("4.6 Additional analyses", 2)
    d.bullets([
        "**Prior image for the checker:** giving CheXagent both images produced no clear improvement over the "
        "current image alone (+0.005, -0.002 to +0.012). Averaging separate prior and current readings was slightly "
        "worse (-0.014, -0.026 to -0.002).",
        "**Box failures:** MAIRA-2 placed boxes on the wrong side or returned none. CheXagent's heart boxes often "
        "covered only the lower cardiac silhouette. NIH gives one box per finding even when a finding is bilateral, "
        "which penalizes checkers that box both sides.",
    ])

    # ---------------- discussion
    d.h("5. Discussion", 1)
    d.p("**Longitudinal reports (RQ1).** Writing in comparison style is not the same as describing change correctly. "
        "NIH labels cannot test change statements. In the radiologist evaluation, 77% of change descriptions were "
        "rated correct, but the two readers agreed poorly on change (κ 0.13). The accuracy of the interval-change "
        "descriptions therefore remains open.")
    d.p("**Claim-blinded evidence (RQ2).** A validator that passes the asserted side to its grounding tool may get "
        "back a box that only repeats the assertion, and such a box is weak support for it. We measured this for "
        "laterality in two models and do not claim it for every kind of assertion or every model. Without the side, "
        "CheXagent's boxes still separated the reference side from the opposite side. Claim-blinding removes one "
        "direct way the claim can shape the evidence. It does not make the evidence correct, and the generator and "
        "checker may still share errors from overlapping training data. Adding CheXagent's evidence to MedGemma's findings raised discrimination "
        "a lot, but CheXagent alone did as well. Gains from combining models should be judged against the strongest "
        "single model, not only against the generator.")
    d.p("**Relation to other verification designs.** Our laterality experiment tested grounding models, not the "
        "multimodal model that performs CXRAgent's EDV, so it does not show that EDV repeats claims. It does show that "
        "MAIRA-2, one of the tools CXRAgent can call, boxed a stated opposite side in 99% of cases. EDV's High, Medium and Low labels carry no likelihood ratio without an "
        "extra mapping, while our evidence is stated as a likelihood ratio with fixed thresholds. CXRAgent was "
        "evaluated on different tasks and measures, so the results are not directly comparable. A dedicated "
        "fact-checking model trained on perturbed findings [Mahmood 2025] is a different design again, and our "
        "results do not show whether it follows a stated location or polarity.")
    d.p("**Calibrated evidence (RQ3).** Most scores carried too little evidence either way. On NIH test images, 37% "
        "to 99% of images per condition were indeterminate. A lack of supporting evidence is therefore not evidence "
        "that a finding is absent. Only a REFUTING state speaks against a finding, and it was rarely established. Part "
        "of the reason is statistical. REFUTING is assigned to images with very low scores, where few positives fall, "
        "so one or two missed positives decide whether the upper bound stays under 0.2. With 10 to 93 NIH positives "
        "per condition, a single refuted positive kept the bound above 0.2. The VinDr-CXR evaluation differed in "
        "three ways: it had more positives for cardiomegaly and effusion, radiologist labels, and possible training "
        "overlap. Any of these could explain the different result. These findings describe this engine, CheXagent "
        "and these datasets, not other checkers.")
    d.p("**Radiologist review and clinical use (RQ4).** Findings CheXagent did not support were rated incorrect about "
        "twice as often as supported findings (37% vs 17%), and screening added findings the radiologists mostly "
        "rated correct. But the flag also marked 46 of the 96 findings rated correct, which would add review work. "
        "The cases were selected, the readers saw the reference report, and the analyses were chosen after the "
        "scores were seen. The results suggest where review effort could go. They do not show that the framework "
        "improves accuracy, efficiency or outcomes, and the framework is not clinically validated.")
    d.p("Our results do not support automatic editing. All 81 changes the rule made to base MedGemma reports were "
        "additions, and 59 (73%) disagreed with the NIH labels. These are disagreements with text-mined labels, not "
        "radiologist-confirmed errors, and some may be label errors. Still, the small gain in balanced accuracy hides "
        "low precision for the changes themselves. Flagging findings for the reader is the safer use of the "
        "evidence.")
    d.p("**Limitations.** The first group of limitations concerns training exposure. NIH ChestX-ray14, VinDr-CXR and "
        "MIMIC-CXR are among CheXagent's documented source datasets, and Open-i was held out (Table 4). Our VinDr-CXR "
        "images come from its official training split, so image-level overlap is suspected but not confirmed. Of our "
        "NIH images, 89.9% are in NIH's official training/validation list, and whether CheXagent-2-3b was trained on "
        "them is not documented. MAIRA-2's image encoder used all NIH images. We do not infer overlap from AUC. "
        "Indiana, which neither checker was trained on, gave results in the same direction. We assume that the "
        "released CheXagent-2-3b checkpoint matches the model described in its paper. The separation of the "
        "fine-tuned MedGemma's training data from the 46 MIMIC-CXR review pairs awaits confirmation.")
    d.p("A second group concerns measurement. NIH labels are text-mined, and VinDr-CXR and Indiana labels are better "
        "but imperfect. The report reader has not been validated against manual review. Requiring a quote makes it "
        "cite real text, but a real quote can still be misread (for example, a negated, hedged or prior-only finding "
        "read as present), and stated findings can be missed. Reader errors and the coarse three-level report score "
        "would both lower the report-only AUCs. The pre-specified MAIRA-2 score understated MAIRA-2 for effusion. Box "
        "recall depends on how radiologists drew boxes, and grounding was tested only with the condition known to be "
        "present. Several conditions had few positives.")
    d.p("A third group concerns design and analysis. Base and fine-tuned MedGemma differ in quantization, runtime and "
        "input format, and the fine-tuned model ran on NIH images without the prior report and indication it was "
        "trained with. NIH REFUTING results for v1.0 "
        "are test-informed, and the only separate evaluation of the amended rule covers two VinDr-CXR conditions that "
        "may be affected by training overlap. The score intervals for engine likelihood ratios were chosen after the "
        "results were known. The models' "
        "errors may be correlated, and we did not measure this. Finally, the radiologist evaluation included 20 NIH "
        "pairs from E4 and showed low agreement on change. "
        "No prospective reader study was done, and clinical utility was not evaluated.")
    d.p("**Future studies.** Five studies would address the main gaps: manual validation of the report reader; a "
        "comparison of base and fine-tuned MedGemma run at the same precision with the same inputs; interval-change "
        "accuracy against radiologists' comparison reports on held-out MIMIC-CXR data; a comparison of the checkers' "
        "own free-text reports, read by the same reader; and a prospective study of radiologists reviewing drafts "
        "with and without evidence flags.")

    d.h("6. Conclusion", 1)
    d.p("We evaluated a four-step framework for longitudinal chest radiograph report generation and claim-blinded "
        "verification. Fine-tuned MedGemma wrote comparison-style reports and identified conditions better than the "
        "base model, but the accuracy of its interval-change descriptions was not established. Naming a side in the "
        "localization prompt largely decided the side two checkers returned, even when the side was wrong. Without a "
        "stated side, CheXagent distinguished the reference side from the opposite side. Calibrated supporting "
        "evidence met its criterion for most conditions, while reliable refuting evidence was limited. Adding "
        "CheXagent evidence improved on generated findings alone but not on CheXagent alone. In an exploratory review, "
        "flags pointed radiologists to findings that were more often incorrect, and automatic editing gave little "
        "benefit. Clinical utility was not established.")


    # ---------------- supplementary
    d.page_break()
    d.h("Supplementary material", 1)
    d.h("S1. Exact prompts", 2)
    report_prompt = (ROOT / "medrax" / "docs" / "medgemma_report_prompt.txt").read_text(encoding="utf-8").strip()
    from comparison_edv_pdf import GT_PROMPT  # the report reader's prompt
    from edv_improvement import CONDITIONS, EXTRA_RULES
    for label, text in (
            ("CheXagent presence", "Is there {condition}?"),
            ("CheXagent localization", "Please locate the following phrase: {condition}"),
            ("CheXagent two-image presence (setting b)", "The first image is the prior chest X-ray and the second is "
             "the current chest X-ray. Is there {condition} in the current chest X-ray?"),
            ("MAIRA-2 scoring prefix (processor-generated)", "You are an expert radiology assistant tasked with "
             "interpreting a chest X-ray study. USER: Given the current frontal image only <image> Provide a "
             "description of the findings in the radiology study in comparison to the prior frontal image. "
             "INDICATION: N/A TECHNIQUE: N/A COMPARISON: N/A ASSISTANT:"),
            ("MAIRA-2 scored sentences", "\"There is {a} {condition}.\" / \"There is no {condition}.\""),
            ("MAIRA-2 grounding", "phrase-grounding input with the capitalized condition name, e.g. \"Pleural effusion\""),
            ("Base MedGemma report prompt (settings a and b)", report_prompt),
            ("Prefix added before the report prompt in setting b", "The first image is the PRIOR study and the second "
             "is the CURRENT study; report on the CURRENT study and note change from the prior."),
            ("Trained MedGemma (setting c)", "Prior chest X-ray: <image> Prior report: Not available. Current chest "
             "X-ray: <image> Clinical indication for current study: Not provided. Compare the current chest X-ray to "
             "the prior chest X-ray. Describe any interval change in findings and provide an impression."),
            ("Report reader (Qwen), exactly as sent; {generated report} is replaced by the MedGemma report",
             GT_PROMPT.format(truth="{generated report}", findings="\n".join(f"- {c}" for c in CONDITIONS),
                              extra="".join(f"\n- {r}" for r in EXTRA_RULES))),
    ):
        d.p(f"**{label}:**", after=1)
        d.quote(text)
    d.p("The prompt was written for comparing a report with a ground-truth report; in E4 the generated report "
        "fills the report slot. The rule \"Subcutaneous emphysema (air in the soft tissues) is not "
        "emphysema.\" was added by amendment A1 of the E4 protocol, before any report was read, and was used in "
        "all three settings. A \"present\" answer whose quoted evidence is not found in the report is counted "
        "as not stated; \"(possible)\" answers score 0.5.")

    d.p("**MAIRA-2 presence score.** The score is computed by teacher forcing after MAIRA-2's standard report "
        "prompt. For the positive and negative sentences above, we sum the token log-probabilities, including the "
        "final period, without an end-of-sequence token and without length normalization. The score is "
        "P(positive) / (P(positive) + P(negative)). The processor-generated prompt for a single image contains the "
        "phrase \"in comparison to the prior frontal image\" even when no prior is supplied; we did not assess its "
        "effect.")

    d.h("S2. Configurations", 2)
    d.bullets([
        "Hardware: one NVIDIA RTX 3090 (24 GB).",
        "Decoding: greedy in all pre-specified runs. MAIRA-2 sampled reports (exploratory): temperature 1, "
        "10 per image.",
        "Images: NIH 1024 × 1024 PNG; VinDr converted from DICOM; base MedGemma inputs reduced to at most "
        "1024 px; other models use their own processors.",
        "Bootstrap: 2,000 resamples; seeds fixed in each protocol.",
        "Software (installed versions at writing; run-time versions were recorded only for the p_present "
        "validation, results/REPRODUCE.md): Python 3.11.8; PyTorch 2.6.0+cu124; transformers 4.46.0.dev0 "
        "(CheXagent, MAIRA-2) and 4.57.3 (fine-tuned MedGemma); SciPy 1.17.1; scikit-learn 1.9.1; pandas 2.3.3; "
        "NumPy 2.4.6 (1.26.4 at the p_present validation); Ollama 0.40.21.",
        "Model versions and hashes: CheXagent-2-3b snapshot 8f19b53a in every experiment (the only snapshot in the "
        "local cache; the loading code does not pin a revision), transformers 4.46. Base MedGemma: Ollama model "
        "medgemma1.5:4b, manifest SHA-256 8b992bfb77b4, model layer a051c2bd4ab8, Q4_K_M. Fine-tuned MedGemma: merged "
        "weights vaniinfoorg/medgemma_trained, revision e346cb1, transformers 4.57.3. Report reader: Ollama library "
        "model qwen3.8 (family qwen35), local copy tagged qwen3.8-edv, manifest SHA-256 67f762aeb910, Q4_K_M, context "
        "8,192 tokens (Ollama 0.40.21 installed; run-time version not recorded).",
        "Fine-tuned MedGemma training [TODO Jay: confirm these details]: supervised fine-tuning on 10,674 training and "
        "566 validation pairs with LoRA (rank 16, dropout 0.05, all linear layers; 3 epochs; learning rate 2 × 10^-4; "
        "batch size 4 with 4-step gradient accumulation; bf16; maximum length 4,096 tokens; loss on the target report "
        "only); adapters merged. Reinforcement learning on 10,641 training and 518 validation pairs with GRPO and a new "
        "language-model-only adapter (rank 32; 1,200 steps; learning rate 5 × 10^-6; 8 samples per prompt at "
        "temperature 0.7). Reward: RadGraph-XL partial F1 plus 0.3 times a completion-format reward that penalized "
        "truncated outputs. Checkpoints saved every 100 steps were compared with greedy decoding on the validation "
        "patients by RadGraph-F1; step 600 was selected (mean RadGraph-F1 about 0.28).",
    ])

    d.h("S3. Presence AUC, all comparisons", 2)
    d.table(["Dataset", "Condition", "Positives / n", "CheXagent", "MAIRA-2", "Difference [95% CI]", "Criterion met?"],
            AUC_ROWS, widths=[1.7, 2.9, 2.4, 1.8, 1.8, 3.6, 2.8], size=8,
            caption="Presence AUC (pre-specified). *VinDr labels nodule and mass together.")

    d.h("S4. Grounding by condition", 2)
    d.table(["Condition", "Cases", "IoU 0.5 C / M", "IoU 0.3 C / M", "Pointing game C / M"], [
        ("Atelectasis", "173", "12% / 2%", "42% / 16%", "61% / 31%"),
        ("Pleural effusion", "150", "6% / 3%", "38% / 28%", "67% / 41%"),
        ("Cardiomegaly", "141", "70% / 100%", "99% / 100%", "99% / 100%"),
        ("Infiltration", "117", "21% / 11%", "58% / 29%", "74% / 44%"),
        ("Pneumonia", "116", "17% / 4%", "53% / 12%", "78% / 16%"),
        ("Pneumothorax", "93", "33% / 13%", "55% / 22%", "68% / 32%"),
        ("Mass", "81", "21% / 1%", "47% / 7%", "63% / 26%"),
        ("Nodule", "76", "1% / 0%", "11% / 3%", "17% / 3%"),
    ], widths=[3.5, 1.6, 3.6, 3.6, 3.6], caption="Grounding recall by condition (C = CheXagent, M = MAIRA-2).")

    d.h("S5. Alternative MAIRA-2 scores (exploratory)", 2)
    d.table(["MAIRA-2 score", "Tracks its own report (AUC)", "Detects NIH labels (mean AUC)"], [
        ("Pre-specified sentence pair", "0.883", "0.828"),
        ("Own phrasings", "0.838", "0.685"),
        ("Own phrasings, filtered", "0.878", "0.761"),
        ("Share of 10 sampled reports", "0.959", "0.777"),
        ("Single report, yes/no", "-", "0.654"),
        ("CheXagent p_present (reference)", "", "0.863"),
    ], widths=[6.5, 4.5, 5], caption="300 NIH development images; mean over 5 conditions with at least 10 positives.")

    d.h("S6. Grounding examples", 2)
    d.fig(FIG / "grounding_examples.png", "Overview of grounding outcomes (green: radiologist; blue: CheXagent; "
                                          "dashed orange: MAIRA-2).")
    d.fig(FIG / "grounding_maira2_better_cardiomegaly_iou05.png", "Cases where MAIRA-2's box is better: cardiomegaly.")
    d.fig(FIG / "grounding_chexagent_better_pneumothorax.png", "Cases where CheXagent's box is better: pneumothorax.")

    d.h("S7. Checker-only baselines and patient-clustered intervals (exploratory)", 2)
    d.table(["Setting", "Fused CheXagent minus CheXagent alone", "Fused MAIRA-2 minus MAIRA-2 alone",
             "CheXagent alone minus MAIRA-2 alone"], [
        ("(a)", "-0.002 [-0.003, -0.002]", "+0.016 [+0.005, +0.028]", "+0.170 [+0.140, +0.202]"),
        ("(b)", "-0.004 [-0.007, -0.002]", "+0.007 [+0.001, +0.012]", "+0.173 [+0.132, +0.215]"),
        ("(c)", "-0.003 [-0.008, +0.004]", "+0.027 [+0.010, +0.047]", "+0.173 [+0.133, +0.212]"),
    ], widths=[1.8, 4.9, 4.9, 4.9], size=8.5,
       caption="Paired differences in mean AUC, image-level bootstrap.")
    d.p("Each patient contributes exactly one image to these analyses, so patient-level and image-level "
        "resampling are the same sampling design. The patient-clustered intervals we computed differ by at most "
        "0.005 only because they use different random draws (Monte Carlo variation). Grounding is different: "
        "one image can carry several boxes, so its intervals keep an image's findings together, and the "
        "patient-clustered analysis there groups 947 findings into 699 patients (IoU 0.5: +1.5 to +7.3).")
    d.table(["Rule variant", "(a) change in balanced accuracy", "(c) change in balanced accuracy"], [
        ("As reported", "+0.015 [+0.008, +0.022]", "-0.0005 [-0.001, -0.000]"),
        ("Without provisional states", "+0.015 [+0.008, +0.022]", "-0.0005 [-0.001, -0.000]"),
        ("Without the fallback", "+0.015 [+0.008, +0.022]", "-0.0005 [-0.001, -0.000]"),
        ("Frozen engine only (neither)", "+0.015 [+0.008, +0.022]", "-0.0005 [-0.001, -0.000]"),
    ], widths=[5.5, 5.5, 5.5], size=8.5,
       caption="Editing rule sensitivity (exploratory; each setting's protocol summary; new bootstrap draws, so "
               "CIs differ slightly from the pre-specified ones). Source: results/review_editing_rule.md.")
    d.p("**Multiplicity (exploratory).** E2: the regenerated pre-specified resamples reproduced all 29 "
        "committed CIs. Among the 26 comparisons meeting the criterion, two-sided bootstrap p-values were 0.001 "
        "for 23 and 0.002 for 3 (NIH pulmonary edema, NIH fibrosis, VinDr atelectasis); Holm across the 29 left "
        "all 26 below 0.05 (each 0.029). E4: no resampled difference was at or below zero for any of the six "
        "hypotheses, so each two-sided p was 0.001 and each Holm-adjusted p 0.006. Full tables: "
        "experiments/results/review_multiplicity_exact.md (E2) and review_multiplicity.md (E4; its one-sided "
        "values are half of these). The earlier CI-based approximation for E2 also gave 26 of 29.")
    d.p("**Bootstrap p-values.** These p-values invert the percentile bootstrap interval. Without the +1 terms, p "
        "is the smallest level at which the two-sided percentile interval excludes zero, so the tests agree with "
        "the reported confidence intervals [Davison-Hinkley]. They rest on the same assumption as those intervals: "
        "that the bootstrap distribution approximates the sampling distribution of the difference. They are not "
        "permutation tests under a null hypothesis. The +1 terms follow the usual conservative convention for "
        "Monte Carlo p-values, so that no p is reported as zero [North 2002]. Adjusted values are exploratory and "
        "are reported only to show that the conclusions do not depend on the lack of adjustment.")
    d.p("**Editing-rule sensitivity.** Removing the provisional states, the fallback, or both left the results "
        "identical in both settings. Both parts did produce decisions: in setting (a), the fallback decided 22 "
        "image-condition pairs and the provisional states 429. None of these decisions changed a report: "
        "provisional supporting states cannot add a condition, the nodule refuting state never met a stated nodule, "
        "and the fallback's decisions fell on conditions already stated or not eligible for addition. The overall "
        "editing policy was itself informed by reliability figures that included NIH test images (Section 3.7).")

    d.p("**E4 summaries and the editing-rule record.** Fusion percentiles came from the development split in "
        "setting (a) and from within the 499 pairs in settings (b) and (c); the fused score is 0.5 × report score + "
        "0.5 × percentile. Balanced accuracy follows each setting's protocol: in (a), sensitivity and specificity are "
        "pooled over all 13 conditions; in (c), they are averaged over the 9 conditions with at least 10 positives. "
        "The editing rule was fixed on 2026-10-13 (chexagent_revision_rule.md), before the E4 protocol, by reference "
        "to the decision function chexagent_reliability.decide.")
    d.p("**P-value construction.** The exploratory Holm adjustments used two-sided bootstrap p-values, p = min(1, "
        "2(1 + k) / (B + 1)), where k is the number of the B = 2,000 resampled differences on the far side of zero. "
        "For E2, the pre-specified scripts use fixed seeds and a fixed order, so we regenerated their exact resamples; "
        "this reproduced all 29 committed CIs to three decimals. For E4, 2,000 new resamples were drawn. With "
        "B = 2,000, the smallest attainable p is 0.001, which limits how small adjusted values can be.")

    d.h("S8. Evidence Engine v1.0 cut-offs (p_present)", 2)
    d.p("**Rule details.** Platt calibration maps p_present to a calibrated probability q at the development "
        "prevalence π: logit q = a·logit(p) + b. The likelihood ratio is LR(p) = odds(q(p)) / odds(π). Its 95% CI "
        "comes from 1,000 Platt refits on bootstrap resamples of the development set and is stored on a fixed grid. "
        "The band check uses development score bands with edges 0, 0.02, 0.05, 0.1, 0.2, 0.4, 0.6, 0.8, 0.9 and 1. A "
        "band passes when the upper bound of its empirical likelihood ratio, the 97.5% Clopper-Pearson upper limit of "
        "the positives' share divided by the 97.5% lower limit of the negatives' share [Clopper-Pearson 1934], is at "
        "most 0.2. The band check used the development random sample and the 420 enriched development images. "
        "INSUFFICIENT DATA is returned when fewer than 10 development scores lie at or beyond p in its tail, or when "
        "the condition has fewer than 20 development positives. The specification, parameters and checksums were "
        "frozen as tag evidence-engine-v1.0 (commit a277a8a, 2026-09-27).")
    d.table(["Condition", "SUPPORTING if p ≥", "REFUTING if p ≤ (LR bound)", "Bands passing the band check",
             "Effective REFUTING region", "Calibrated range of p"], [
        ("Cardiomegaly", "0.8006", "0.0145", "[0, 0.02)", "0 ≤ p ≤ 0.0145", "0-0.991"),
        ("Pleural effusion", "0.7427", "0.0277", "[0, 0.02)", "0 ≤ p < 0.02", "0-0.991"),
        ("Pneumothorax", "0.4280", "0.0052", "[0, 0.02)", "0.001 ≤ p ≤ 0.0052", "0.001-0.941"),
        ("Consolidation", "0.8022", "0.0006", "None", "None", "0-0.906"),
        ("Pulmonary edema", "0.4900", "0.0006", "[0, 0.02)", "p = 0.000*", "0-0.938"),
        ("Atelectasis", "0.7908", "0.0573", "[0, 0.02)", "0.001 ≤ p < 0.02", "0.001-0.965"),
    ], widths=[2.8, 2.4, 2.6, 2.6, 3.4, 2.7], size=8.5,
       caption="Frozen cut-offs of the NIH engine (rule 5 / 0.2), from medrax/evidence/evidence_engine_v1.0.json "
               "(commit a277a8a), to four decimals (full precision in the file). Scores outside the calibrated "
               "range return INSUFFICIENT DATA. *Recorded p_present values have three decimal places, so a limit "
               "of 0.0006 admits only p = 0.000. Earlier drafts listed values found by stepping p in 0.0005 "
               "increments (for example 0.4285 and 0.0195); those were approximations.")
    d.table(["Condition", "SUPPORTING from (used?)", "REFUTING up to (used?)", "Development scores outside support"], [
        ("Pneumonia", "0.839 (no)", "0.0002 (no)", "INSUFFICIENT DATA -> no evidence"),
        ("Infiltration", "1.000 (no)", "none", "as above"),
        ("Emphysema", "0.784 (yes)", "0.0718 (no)", "as above"),
        ("Nodule", "0.868 (yes)", "0.0595 (yes)", "as above"),
        ("Mass", "0.871 (yes)", "0.0752 (no)", "as above"),
        ("Fibrosis", "0.822 (yes)", "0.0232 (no)", "as above"),
        ("Pleural thickening", "0.822 (yes)", "0.0470 (no)", "as above"),
    ], widths=[3.5, 4, 4, 5], size=8.5,
       caption="Provisional cut-offs (p_present), fitted on NIH development data; a state was used only if it "
               "passed the pre-specified check on the NIH test split (results/provisional_findings.md; design "
               "a4c832d, values 2eefcb8, both 2026-10-09). Only the nodule REFUTING state can remove a stated "
               "condition; provisional SUPPORTING states cannot add one, since the rule adds only pleural effusion "
               "and cardiomegaly.")
    d.fig(FIGV / "manuscript_calibration.png",
          "Calibration of the frozen Evidence Engine v1.0. Blue: likelihood ratio (LR) fitted on NIH development "
          "data, with its 95% CI. Orange: empirical LR in each score band on the NIH test split (random sample), "
          "with a 95% CI on the log scale; bands with no positive or no negative image are omitted. Dashed lines: "
          "the SUPPORTING (LR 5) and REFUTING (LR 0.2) thresholds. Region limits in the panel titles were found on "
          "a 0.0005 grid and are approximate; exact cut-offs are in the table above. A similar comparison on the "
          "test images prompted the REFUTING amendment (Section 3.6).", width_cm=16.5)

    d.h("S9. Protocol log and experiment provenance", 2)
    d.table(["Analysis", "Protocol committed", "Results committed", "Development evidence already known"], [
        ("p_present calibration study (Indiana, NIH)", "Tag ppresent-validation-v1, 14b4dde, 09-27",
         "14b4dde, 09-27", "Indiana discovery; NIH test raw scores were examined here"),
        ("Evidence Engine D1/D2 (original rules)", "47c6b64, 09-27", "9871ee8, 09-27",
         "NIH raw-score test checks (14b4dde)"),
        ("Evidence Engine D3 (REFUTING amendment) and v1.0", "aee83a3, 09-27; freeze a277a8a; runtime c30c5d7",
         "3643e42, 09-27", "D2 results on the same NIH test images (test-informed)"),
        ("Engine external validation (VinDr-CXR)", "5280b43, 09-27; data-source amendment 73a9d4f, 10-04",
         "4357857, 10-05", "None; protocol committed before VinDr data were obtained"),
        ("Provisional cut-offs (seven conditions)", "a4c832d, 10-09", "2eefcb8, 10-09", "NIH development data; "
         "state use checked on the NIH test split"),
        ("Editing rule", "8d615fd, 10-13 (via chexagent_reliability.decide, 9c81e21, 10-13)", "-", "Reliability of "
         "CheXagent decisions on Indiana, NIH (development and test) and VinDr"),
        ("E1 laterality (VinDr)", "daeb6fa, 10-04; data-source amendment 73a9d4f, 10-04", "ede4255, 10-05",
         "Exploratory side agreement on NIH and Indiana development data"),
        ("E2 presence", "79578de, 10-13; A1 9459f6d, 10-17; A2 9a14988, 10-18", "2270725, 10-17; 992ce10, 10-18",
         "MAIRA-2 vs CheXagent on NIH development data (six conditions)"),
        ("E3 grounding", "6106a1d, 10-24", "cd3ba76, 10-24", "Exploratory pointing game on 416 NIH boxes"),
        ("E4 setting a", "3189f6f, 10-18; A1 ae21a7f, 10-18 (reports generated, none read)", "d7e8b36, 10-19",
         "E2 presence results"),
        ("E4 setting b", "ed54d95, 10-19", "2ca38e5, 10-20", "Setting a results"),
        ("E4 setting c", "9362ffb, 10-24", "dbe2f1e, 10-25", "Settings a and b; input-format check on 3 "
         "development pairs"),
        ("Radiologist evaluation (exploratory)", "9bad291, 11-13 (after the first form was read)", "-",
         "NIH review pairs are part of E4"),
        ("Reader validation (manual review)", "pending commit, 10-25", "pending (annotation not started)",
         "All E4 results"),
        ("Own-report comparison (future work)", "bd777b0, 10-23; A1-A2 dd6bf1f, 10-25", "pending", "E2 results; "
         "exploratory MAIRA-2 effusion check"),
        ("Methodological audit (post hoc)", "-", "fbfe95f, 1918e66, 12-07", "All results"),
    ], widths=[3, 4.6, 3.4, 5.5], size=8,
       caption="Protocols, amendments and results (all dates 2026). Git commit times establish the order of "
               "commits, not when results were first viewed. The REFUTING amendment (aee83a3) was committed after "
               "the first NIH test-set results (9871ee8).")
    d.table(["Experiment", "Data (n)", "Protocol", "Prior exposure", "Independence", "Main limitations"], [
        ("p_present discovery", "Indiana 544 (381 / 163)", "None before analysis (14b4dde)", "None", "Discovery",
         "Selected sample; MeSH labels; query chosen here"),
        ("p_present validation", "NIH 5,000 + 600 enriched", "Parameters frozen before test scoring (14b4dde)",
         "Indiana results", "Development / test by patient; test used for raw-score checks", "Text-mined "
         "labels; CheXagent source dataset"),
        ("Engine D1/D2", "NIH test 1,500 (+180 enriched)", "47c6b64", "Raw-score test checks", "SUPPORTING: "
         "pre-specified engine states on a previously used test set", "As above"),
        ("Engine D3 and v1.0", "NIH development (bands); NIH test", "aee83a3; freeze a277a8a", "D2 test results; "
         "enriched development images used for earlier thresholds", "REFUTING: test-informed", "Bands and test "
         "evaluated in one run; sparse-event intervals"),
        ("Engine external validation", "VinDr 3,000", "5280b43; amendment 73a9d4f", "None", "Independent, "
         "pre-specified", "Suspected CheXagent overlap; three conditions evaluable"),
        ("E1 laterality", "VinDr, 153 findings", "daeb6fa; amendment 73a9d4f", "Exploratory NIH and Indiana "
         "development checks", "Independent, pre-specified", "Suspected CheXagent overlap; two of four "
         "conditions evaluable alone"),
        ("Provisional cut-offs", "NIH development (fit), test (check)", "a4c832d / 2eefcb8", "NIH test used in "
         "D2/D3 and E2", "Selection used the E4 test images", "Not independent of E4"),
        ("E2 presence", "NIH test 1,500; Indiana 544; VinDr 3,000", "79578de; A1; A2", "All three read with "
         "CheXagent earlier", "Pre-specified comparison", "CheXagent source datasets (NIH, VinDr)"),
        ("E4 fusion", "NIH 499 pairs (and 1,500 in setting a)", "3189f6f; ed54d95; 9362ffb", "E2 results",
         "Pre-specified; checker-only baselines exploratory", "Labels of the current image; placeholder prior "
         "report"),
        ("Radiologist evaluation", "66 pairs (20 NIH from E4; 46 MIMIC-CXR)", "9bad291, after the first form "
         "was read", "NIH pairs used in E4", "Exploratory", "Not blinded; selected cases; low agreement on change"),
        ("Methodological audit", "All of the above", "None (post hoc)", "All results", "Post hoc",
         "Score intervals not pre-specified"),
    ], widths=[2.6, 2.8, 2.6, 2.6, 3.0, 3.0], size=7.5,
       caption="Experiment provenance. Full version with file references: "
               "experiments/results/evidence_engine_audit_final_report_20261207.md (Section 8).")
    d.p("The repository, including protocol files and their commit history, will be made public at [TODO: repository URL] so these dates can be verified.")

    d.h("S10. Original and corrected likelihood-ratio intervals", 2)
    d.p("The protocols specified 2,000-sample image-level percentile bootstrap intervals for state likelihood "
        "ratios. When no positive image fell in a state, every resample gave a ratio of 0 and the interval had zero "
        "width; when one to three positives fell in it, many resamples contained none, giving a lower bound of 0 "
        "and an upper bound with unreliable coverage. In a post hoc audit (2026-12-07), all engine-state ratios "
        "were recalculated with the asymptotic score interval in Koopman's form (without the n/(n − 1) factor of "
        "Miettinen and Nurminen), checked numerically and against Clopper-Pearson ratio bounds. The score "
        "intervals were not used to develop the engine.")
    rows = []
    names = {"NIH D2": "NIH, original rule", "NIH v1.0": "NIH, v1.0", "VinDr v1.0": "VinDr-CXR, v1.0"}
    for ln in (HERE / "results" / LR_FILE).read_text(encoding="utf-8").splitlines():
        if ln.startswith("| NIH") or ln.startswith("| VinDr"):
            c = [x.strip() for x in ln.split("|")[1:-1]]
            rows.append((names[c[0]], c[1].capitalize(), c[2].capitalize(), c[3], c[4], c[5], c[7], c[6], c[8]))
    d.table(["Setting", "Condition", "State", "Positives in state / positives", "Negatives in state / negatives",
             "LR", "Pre-specified bootstrap 95% CI (as committed)", "Score 95% CI (used in Results)", "Note"],
            rows, widths=[2.2, 2.0, 1.9, 1.8, 1.9, 1.2, 2.3, 2.0, 1.7], size=7,
            caption="Evidence Engine state likelihood ratios with the pre-specified bootstrap intervals and the "
                    "score intervals adopted after the methodological audit. Point estimates are identical. "
                    "Source: experiments/results/" + LR_FILE + ". A scan of all 73 state likelihood ratios in "
                    "the committed engine reports, for both calibration sources, found 38 degenerate or sparse-event "
                    "intervals (13 with no positives in the state; 25 with a bootstrap lower bound of 0); all are "
                    "listed with revised values in experiments/results/evidence_engine_audit_final_20261207-181228.md.")

    d.h("S11. Data availability and references", 2)
    d.p("NIH ChestX-ray14 and Open-i are public. The VinDr-CXR images used here come from the Kaggle VinBigData competition release of VinDr-CXR's training split; VinDr-CXR itself is distributed under the PhysioNet Credentialed Health Data License 1.5.0 [VinDr]. No VinDr-CXR image is reproduced in this article; Figure 5 is a schematic. "
        "MIMIC-CXR is credentialed (PhysioNet data use agreement). No MIMIC-CXR text or images are included; the team-trained model, derived from MIMIC-CXR, is shared only with credentialed users. [TODO: data availability statement in the target journal's format.]")
    d.p("*References: verify every entry and complete details before submission.*")
    for ref in (
            "[CXRAgent] Lou J, Yang Y, Yu Z, Fu Z, Han W, Huang Q, Yu J. CXRAgent: Director-orchestrated multi-stage "
            "reasoning for chest X-ray interpretation. arXiv:2510.21324v2 [preprint]; 2026 (v1 24 Oct 2025). Code: "
            "https://github.com/laojiahuo2003/CXRAgent, commit 0514b4897fd0 (14 Jul 2026). The EDV description here "
            "follows v2 and that commit.",
            "[MedRAX] Fallahpour A, Ma J, Munim A, Lyu H, Wang B. MedRAX: Medical reasoning agent for chest X-ray. "
            "Proceedings of the 42nd International Conference on Machine Learning (ICML). PMLR 2025;267:15661-15676. "
            "arXiv:2502.02673. https://github.com/bowang-lab/MedRAX",
            "[CheXagent] Chen Z, Varma M, Xu J, et al. A vision-language foundation model to enhance efficiency of chest "
            "X-ray interpretation. arXiv:2401.12208v2 [preprint]; 2024 (v1 titled \"CheXagent: Towards a foundation "
            "model for chest X-ray interpretation\").",
            "[CheXagent-2-3b] Stanford AIMI. CheXagent-2-3b [model card]. Hugging Face; "
            "https://huggingface.co/StanfordAIMI/CheXagent-2-3b (snapshot 8f19b53a used here). No checkpoint-specific "
            "technical report; the card cites [CheXagent].",
            "[MAIRA-2] Bannur S, Bouzid K, Castro DC, et al. MAIRA-2: Grounded radiology report generation. "
            "arXiv:2406.04449v2 [preprint]; 2024. Model card: https://huggingface.co/microsoft/maira-2; image encoder: "
            "https://huggingface.co/microsoft/rad-dino-maira-2",
            "[RAD-DINO] Pérez-García F, Sharma H, Bond-Taylor S, et al. Exploring scalable medical image encoders beyond "
            "text supervision. Nat Mach Intell 2025;7(1):119-130. doi:10.1038/s42256-024-00965-w",
            "[MedGemma 1.5] Sellergren A, Gao C, Mahvar F, et al. MedGemma 1.5 technical report. arXiv:2604.05081v2 "
            "[preprint]; 2026. Model card: https://huggingface.co/google/medgemma-1.5-4b-it",
            "[MedGemma] Sellergren A, Kazemzadeh S, Mahvar F, et al. An open vision-language model for diverse medical "
            "applications. Nat Med 2026;32(10):3695-3704. doi:10.1038/s41591-026-04626-w (preprint: MedGemma technical "
            "report, arXiv:2507.05201).",
            "[NIH] Wang X, Peng Y, Lu L, Lu Z, Bagheri M, Summers RM. ChestX-ray8: Hospital-scale chest X-ray database "
            "and benchmarks on weakly-supervised classification and localization of common thorax diseases. Proc IEEE "
            "Conf Comput Vis Pattern Recognit (CVPR) 2017:3462-3471. doi:10.1109/CVPR.2017.369. Extended version with "
            "the 14-label release: arXiv:1705.02315v5.",
            "[VinDr] Nguyen HQ, Lam K, Le LT, et al. VinDr-CXR: An open dataset of chest X-rays with radiologist's "
            "annotations. Sci Data 2022;9(1):429. doi:10.1038/s41597-022-01498-w",
            "[Open-i] Demner-Fushman D, Kohli MD, Rosenman MB, et al. Preparing a collection of radiology examinations "
            "for distribution and retrieval. J Am Med Inform Assoc 2016;23(2):304-310. doi:10.1093/jamia/ocv080",
            "[MIMIC-CXR] Johnson AEW, Pollard TJ, Berkowitz SJ, et al. MIMIC-CXR, a de-identified publicly available "
            "database of chest radiographs with free-text reports. Sci Data 2019;6(1):317. doi:10.1038/s41597-019-0322-0",
            "[pointing game] Zhang J, Lin Z, Brandt J, Shen X, Sclaroff S. Top-down neural attention by excitation "
            "backprop. In: Computer Vision - ECCV 2016. Springer; 2016:543-559. doi:10.1007/978-3-319-46493-0_33",
            "[CheXbert] Smit A, Jain S, Rajpurkar P, Pareek A, Ng A, Lungren M. Combining automatic labelers and expert "
            "annotations for accurate radiology report labeling using BERT. Proc EMNLP 2020:1500-1519. "
            "doi:10.18653/v1/2020.emnlp-main.117",
            "[RadGraph] Jain S, Agrawal A, Saporta A, et al. RadGraph: Extracting clinical entities and relations from "
            "radiology reports. NeurIPS Datasets and Benchmarks Track (Round 1), 2021. arXiv:2106.14463",
            "[RadGraph-XL] Delbrouck JB, Chambon P, Chen Z, et al. RadGraph-XL: A large-scale expert-annotated dataset "
            "for entity and relation extraction from radiology reports. Findings of ACL 2024:12902-12915. "
            "doi:10.18653/v1/2024.findings-acl.765",
            "[GREEN] Ostmeier S, Xu J, Chen Z, et al. GREEN: Generative radiology report evaluation and error notation. "
            "Findings of EMNLP 2024:374-390. doi:10.18653/v1/2024.findings-emnlp.21",
            "[LoRA] Hu EJ, Shen Y, Wallis P, et al. LoRA: Low-rank adaptation of large language models. International "
            "Conference on Learning Representations (ICLR); 2022. arXiv:2106.09685",
            "[GRPO] Shao Z, Wang P, Zhu Q, et al. DeepSeekMath: Pushing the limits of mathematical reasoning in open "
            "language models. arXiv:2402.03300v3 [preprint]; 2024.",
            "[sycophancy] Sharma M, Tong M, Korbak T, et al. Towards understanding sycophancy in language models. "
            "International Conference on Learning Representations (ICLR); 2024. arXiv:2310.13548",
            "[Zou 2026] Zou K, Zhou N, Yang T, et al. Visually irrelevant hallucinations in medical vision-language "
            "models. arXiv:2610.38389 [preprint]; 2026.",
            "[Mahmood 2025] Mahmood R, Machado-Reyes D, Wu J, et al. Phrase-grounded fact-checking for automatically "
            "generated chest X-ray reports. In: MICCAI 2025. Lecture Notes in Computer Science, vol 15966. Springer; "
            "2025:441-452. doi:10.1007/978-3-032-04981-0_42. arXiv:2509.21356",
            "[Mahmood 2024] Mahmood R, Wong KCL, Reyes DM, et al. Anatomically-grounded fact checking of automated chest "
            "X-ray reports. arXiv:2412.02177 [preprint]; 2024.",
            "[CoEV] Zhou N, Zou K, Liu M, et al. Hallucination detection and correction in medical VLMs via "
            "counter-evidence verification. In: MICCAI 2026. Lecture Notes in Computer Science, vol 16878. Springer; "
            "2026:184-194. doi:10.1007/978-3-032-38059-3_18. arXiv:2606.18609",
            "[UniVRSE] Liao Z, Hu S, Zou K, et al. UniVRSE: Unified vision-conditioned response semantic entropy for "
            "hallucination detection in medical vision-language models. arXiv:2503.20504 [preprint]; 2025.",
            "[ReXTrust] Hardy R, Kim SE, Ro DH, Rajpurkar P. ReXTrust: A model for fine-grained hallucination detection "
            "in AI-generated radiology reports. Proc Mach Learn Res 2025;281:173-182. arXiv:2412.15264",
            "[FactCheXcker] Heiman A, Zhang X, Chen E, Kim SE, Rajpurkar P. FactCheXcker: Mitigating measurement "
            "hallucinations in chest X-ray report generation models. Proc IEEE/CVF CVPR 2025:30787-30796. "
            "arXiv:2411.18672",
            "[CorBenchX] Zou J, Li Q, Lian C, et al. CorBenchX: Large-scale chest X-ray error dataset and "
            "vision-language model benchmark for report error correction. arXiv:2505.12057 [preprint]; 2025.",
            "[RadAgents] Zhang K, Barrett CD, Kim J, Sun L, Taghavi T, Kenthapadi K. RadAgents: Multimodal agentic "
            "reasoning for chest X-ray interpretation with radiologist-like workflows. Proc Mach Learn Res (MIDL) "
            "2026;315:3496-3519. arXiv:2509.20490",
            "[Verification Mirage] Jin R, Zhao B, Kang M, et al. Verification mirage: Mapping and repairing the "
            "reliability boundary of self-verification in medical VQA. arXiv:2605.10850v2 [preprint]; 2026.",
            "[Deference] Roy R, Rashid MS, Mia MR. Source-dependent deference in medical imaging agents under falsified "
            "findings: A pilot audit. arXiv:2608.29800 [preprint]; 2026.",
            "[EchoBench] Yuan B, Zhou Y, Wang Y, et al. EchoBench: Benchmarking sycophancy in medical large "
            "vision-language models. arXiv:2509.20146 [preprint]; 2025.",
            "[HEAL-MedVQA] Nguyen D, Ho MK, Ta H, et al. Localizing before answering: A benchmark for grounded medical "
            "visual question answering. Proc IJCAI-25 2025:7670-7678. doi:10.24963/ijcai.2025/853. arXiv:2505.00744",
            "[C-REC] Yu Z, Li R. Revisiting counterfactual problems in referring expression comprehension. Proc IEEE/CVF "
            "CVPR 2024:13438-13448. doi:10.1109/CVPR52733.2024.01276",
            "[AnatomiX] Hashmi AUR, Saeed N, Lippert C. AnatomiX, an anatomy-aware grounded multimodal large language "
            "model for chest X-ray interpretation. arXiv:2601.03191 [preprint]; 2026 (CVPR 2026 Findings).",
            "[Other Left] Wolf D, Hillenhagen H, Taskin B, et al. Your other left! Vision-language models fail to "
            "identify relative positions in medical images. In: MICCAI 2025. Lecture Notes in Computer Science, vol "
            "15964. Springer; 2025:691-701. doi:10.1007/978-3-032-04971-1_65. arXiv:2508.00549",
            "[CoVe] Dhuliawala S, Komeili M, Xu J, et al. Chain-of-verification reduces hallucination in large language "
            "models. Findings of ACL 2024:3563-3578. doi:10.18653/v1/2024.findings-acl.212. arXiv:2309.11495",
            "[CONRep] Elyassirad D, Gheiji B, Vatanparast M, et al. CONRep: Uncertainty-aware vision-language report "
            "drafting using conformal prediction. J Imaging Inform Med 2026 (online first). doi:10.1007/s10278-026-02179-5. "
            "arXiv:2602.03910",
            "[Calibrated triage] Khanmohammadi R, Thind K, Ghassemi MM. Calibrated triage, not autonomy: Confidence "
            "estimation for medical vision-language models. arXiv:2606.15910v2 [preprint]; 2026.",
            "[RadVLM] Deperrois N, Matsuo H, Ruipérez-Campillo S, et al. RadVLM: A multitask conversational "
            "vision-language model for radiology. Sci Rep 2026;16(1):31103. doi:10.1038/s41598-026-66181-1",
            "[CheXOne] Zhang Y, Wang C, Gao Y, et al. A reasoning-enabled vision-language foundation model for chest "
            "X-ray interpretation. arXiv:2604.00493 [preprint]; 2026.",
            "[EditGRPO] Zhang K, Malon C, Sun L, Min MR. EditGRPO: Reinforcement learning with post-rollout edits for "
            "clinically accurate chest X-ray report generation. Proc IJCNLP-AACL 2025 (Short Papers):304-316. "
            "doi:10.18653/v1/2025.ijcnlp-short.26",
            "[STRIVE] Maeng J, Kang E, Suk HI. STRIVE: Multi-agent structured temporal reasoning with integrated "
            "verification for longitudinal radiology report generation. arXiv:2608.24237 [preprint]; 2026.",
            "[ChexReason] Berger A, Bergau M, Schneider H, et al. Benchmark success, clinical failure: When "
            "reinforcement learning optimizes for benchmarks, not patients. 2026 International Joint Conference on "
            "Neural Networks (IJCNN). IEEE; 2026:1-8. doi:10.1109/IJCNN69854.2026.11729875",
            "[Banerjee DPO] Banerjee O, Zhou HY, Wu K, Adithan S, Kwak S, Rajpurkar P. Direct preference optimization "
            "for suppressing hallucinated prior exams in radiology report generation. Proceedings of the 9th Machine "
            "Learning for Healthcare Conference. PMLR 2024;252. arXiv:2406.06496",
            "[Longitudinal-MIMIC] Zhu Q, Mathai TS, Mukherjee P, Peng Y, Summers RM, Lu Z. Utilizing longitudinal chest "
            "X-rays and reports to pre-fill radiology reports. In: MICCAI 2023. Lecture Notes in Computer Science, vol "
            "14224. Springer; 2023:189-198. doi:10.1007/978-3-031-43904-9_19",
            "[Dalla Serra 2023] Dalla Serra F, Wang C, Deligianni F, Dalton J, O'Neil A. Controllable chest X-ray report "
            "generation from longitudinal representations. Findings of EMNLP 2023:4891-4904. "
            "doi:10.18653/v1/2023.findings-emnlp.325",
            "[Gao 2024] Gao Y, Myers S, Chen S, et al. Uncertainty estimation in diagnosis generation from large "
            "language models: next-word probability is not pre-test probability. JAMIA Open 2025;8(1):ooae154. "
            "doi:10.1093/jamiaopen/ooae154",
            "[Kathait 2024] Kathait AS, Garza-Frias E, Sikka T, et al. Assessing laterality errors in radiology: "
            "comparing generative artificial intelligence and natural language processing. J Am Coll Radiol "
            "2024;21(10):1575-1582. doi:10.1016/j.jacr.2024.06.014",
            "[Sechidis 2011] Sechidis K, Tsoumakas G, Vlahavas I. On the stratification of multi-label data. In: ECML "
            "PKDD 2011. Lecture Notes in Computer Science, vol 6913. Springer; 2011:145-158. "
            "doi:10.1007/978-3-642-23808-6_10",
            "[Platt 1999] Platt JC. Probabilistic outputs for support vector machines and comparisons to regularized "
            "likelihood methods. In: Smola AJ, Bartlett P, Schölkopf B, Schuurmans D, eds. Advances in Large Margin "
            "Classifiers. MIT Press; 1999:61-74. doi:10.7551/mitpress/1113.003.0008",
            "[Diagnostic LR] Deeks JJ, Altman DG. Diagnostic tests 4: likelihood ratios. BMJ 2004;329(7458):168-169. "
            "doi:10.1136/bmj.329.7458.168",
            "[Hanley-McNeil 1982] Hanley JA, McNeil BJ. The meaning and use of the area under a receiver operating "
            "characteristic (ROC) curve. Radiology 1982;143(1):29-36. doi:10.1148/radiology.143.1.7063747",
            "[Wilson 1927] Wilson EB. Probable inference, the law of succession, and statistical inference. J Am Stat "
            "Assoc 1927;22(158):209-212. doi:10.1080/01621459.1927.10502953",
            "[Clopper-Pearson 1934] Clopper CJ, Pearson ES. The use of confidence or fiducial limits illustrated in the "
            "case of the binomial. Biometrika 1934;26(4):404-413. doi:10.1093/biomet/26.4.404",
            "[McNemar 1947] McNemar Q. Note on the sampling error of the difference between correlated proportions or "
            "percentages. Psychometrika 1947;12(2):153-157. doi:10.1007/BF02295996",
            "[Holm 1979] Holm S. A simple sequentially rejective multiple test procedure. Scand J Stat 1979;6(2):65-70. "
            "https://www.jstor.org/stable/4615733",
            "[Cohen 1968] Cohen J. Weighted kappa: nominal scale agreement with provision for scaled disagreement or "
            "partial credit. Psychol Bull 1968;70(4):213-220. doi:10.1037/h0026256",
            "[Newcombe 1998] Newcombe RG. Interval estimation for the difference between independent proportions: "
            "comparison of eleven methods. Stat Med 1998;17(8):873-890. "
            "doi:10.1002/(SICI)1097-0258(19980430)17:8<873::AID-SIM779>3.0.CO;2-I",
            "[Koopman 1984] Koopman PAR. Confidence intervals for the ratio of two binomial proportions. Biometrics "
            "1984;40(2):513-517. doi:10.2307/2531405",
            "[Miettinen-Nurminen 1985] Miettinen O, Nurminen M. Comparative analysis of two rates. Stat Med "
            "1985;4(2):213-226. doi:10.1002/sim.4780040211",
            "[Fagerland 2015] Fagerland MW, Lydersen S, Laake P. Recommended confidence intervals for two independent "
            "binomial proportions. Stat Methods Med Res 2015;24(2):224-254. doi:10.1177/0962280211415469",
            "[Davison-Hinkley] Davison AC, Hinkley DV. Bootstrap methods and their application. Cambridge University "
            "Press; 1997. doi:10.1017/CBO9780511802843",
            "[North 2002] North BV, Curtis D, Sham PC. A note on the calculation of empirical P values from Monte "
            "Carlo procedures. Am J Hum Genet 2002;71(2):439-441. doi:10.1086/341527"):
        d.p(ref, after=2)




def main():
    FIGV.mkdir(parents=True, exist_ok=False)
    fig1, fig2 = FIGV / "manuscript_fig1_framework.png", FIGV / "manuscript_fig2_laterality.png"
    framework_figure(fig1)
    conditioning_figure(fig2)
    fig3, fig4 = presence_chart(FIGV), fusion_chart(FIGV)
    import manuscript_extra_figures as X
    import inspect
    flow_src = inspect.getsource(X.flow_figure).replace("Random 70/30 split", "Stratified 70/30 split")
    assert "Stratified 70/30 split" in flow_src
    ns = dict(vars(X))
    exec(flow_src, ns)
    ns["flow_figure"](FIGV / "manuscript_flow.png")
    laterality_schematic(FIGV / "manuscript_laterality_schematic.png")
    X.calibration_figure(FIGV / "manuscript_calibration.png")
    d = Doc()
    build(d, fig1, fig2, fig3, fig4)
    tidy_tables(d.d)
    out = ROOT / "logs" / f"manuscript_v18_{STAMP}.docx"
    if out.exists():
        raise SystemExit(f"{out} already exists")
    d.save(out)
    print(f"{d.n_fig} figures, {d.n_tab} tables -> {out}")


if __name__ == "__main__":
    if "--sharp-fig2" in sys.argv:  # only the laterality bar chart; nothing else is rebuilt or overwritten
        out = ROOT / "experiments" / "results" / "figures" / f"manuscript_fig2_laterality_sharp_{time.strftime('%Y%m%d-%H%M%S')}.png"
        conditioning_figure(out, dpi=300, extra_formats=(".pdf",))
        print(out, out.with_suffix(".pdf"))
    elif "--sharp-fig3" in sys.argv:  # only the presence-AUC chart; label column widened so counts clear the intervals
        import model_charts as MC
        figs = ROOT / "experiments" / "results" / "figures"
        name = f"manuscript_fig3_presence_auc_sharp_{time.strftime('%Y%m%d-%H%M%S')}.png"
        MC.chart_external(figs, "maira_vs_chexagent_all_conditions.md", name, scale=0.62,
                          dpi=300, extra_formats=(".pdf",), xmin=0.0)
        print(figs / name, (figs / name).with_suffix(".pdf"))
    else:
        main()
