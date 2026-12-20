"""Manuscript draft (Word), revision 17 (2026-12-07): reorganized around the four-step framework (RQ1-RQ4), original title restored, new Figure 1. Earlier revision 16 notes: Montefiore removed, VinDr examples replaced by a schematic,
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
FIGV = FIG / f"manuscript_v17_{STAMP}"   # new figures for this revision only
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
    """Figure 1: the four-step framework (after the team's original workflow diagram). Drawn boxes only; saved as PNG
    for the Word file and as vector PDF and SVG next to it."""
    from matplotlib.patches import FancyBboxPatch
    fig, ax = plt.subplots(figsize=(8.6, 11.2))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 132)
    ax.axis("off")
    bands = [(98, 130, "#eef2f7", "#5b6b80", "Step 1", "Longitudinal Report\nGeneration (RQ1)"),
             (62, 96, "#e8f4ec", "#2f7a4f", "Step 2", "Claim-Blinded\nEvidence Collection\n(RQ2a, RQ2b)"),
             (19, 60, "#e8f0fb", "#2a5c9e", "Step 3", "Calibrated\nEvidence Assessment\n(RQ3)"),
             (1, 17, "#f2edf8", "#6a4f9a", "Step 4", "Exploratory\nRadiologist\nEvaluation (RQ4)")]
    for y0, y1, fc, ec, step, name in bands:
        ax.add_patch(FancyBboxPatch((0.5, y0), 99, y1 - y0, boxstyle="round,pad=0,rounding_size=1.5", fc=fc, ec=ec, lw=1.2))
        ax.text(2, y1 - 2.2, step, fontsize=10.5, fontweight="bold", color=ec, va="top")
        ax.text(2, y1 - 6, name, fontsize=8.3, color=ec, va="top", linespacing=1.15)

    def box(x, y, w, h, title, body="", fc="white", ec="#6b6e75", size=8, ls="-", tcol=INK):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1", fc=fc, ec=ec, lw=1, ls=ls))
        if body:
            ax.text(x + w / 2, y + h - 1.6, title, ha="center", va="top", fontsize=size, fontweight="bold", color=tcol)
            ax.text(x + w / 2, y + h - 1.6 - 0.9 * size / 2.6, body, ha="center", va="top", fontsize=size - 1.2,
                    color=INK, linespacing=1.2)
        else:
            ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=size, fontweight="bold", color=tcol,
                    linespacing=1.15)

    def arrow(x1, y1, x2, y2, label=None, lx=None, ly=None):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", color="#4a4d55", lw=1.1))
        if label:
            ax.text(lx if lx is not None else (x1 + x2) / 2 + 1, ly if ly is not None else (y1 + y2) / 2, label,
                    fontsize=7, color=MUTED, style="italic", va="center")

    # Step 1
    box(20, 120, 17, 7, "Prior radiograph")
    box(39, 120, 17, 7, "Current radiograph")
    box(58, 120, 39, 7, "Prior report and clinical indication", "when available (placeholders for NIH)")
    box(30, 108.5, 50, 8, "Fine-tuned MedGemma 1.5 4B", "supervised fine-tuning + reinforcement learning (MIMIC-CXR)",
        fc="#dfe6ef")
    box(30, 99.5, 50, 7, "Initial longitudinal report", "conditions, location, interval-change descriptions")
    for x in (28.5, 47.5, 77.5):
        arrow(x, 120, 50 if x != 77.5 else 70, 116.5)
    # Step 2
    ax.text(2, 78, "Checker:\nCheXagent-2-3b\n(same model in\nboth paths)", fontsize=7.6, color="#2f7a4f", va="top",
            linespacing=1.15)
    for x, title, lines in ((20, "Claim-blinded verification (EDV)",
                             "conditions named in the report\nreceives: image + condition name\n"
                             "withheld: report text, asserted presence,\ncertainty and side"),
                            (60, "Independent screening (IXA)",
                             "all 13 predefined conditions\nreceives: image + condition name\n"
                             "does not receive the generated report")):
        box(x, 64, 38, 28, title, lines, fc="#f6fbf7", ec="#2f7a4f", size=8.2, tcol="#1f5a3a")
        box(x + 1.5, 69.5, 16.5, 8, "Presence score", "p_present (Yes / [Yes + No])", ec="#2f7a4f", size=7.2)
        box(x + 20, 69.5, 16.5, 8, "Anatomical grounding\nevidence", "", ec="#2f7a4f", size=7)
        ax.text(x + 28.25, 67.6, "box and side, where available", ha="center", fontsize=6.3, color=MUTED, va="center")
        ax.text(x + 9.75, 67.6, "not a calibrated probability", ha="center", fontsize=6.3, color=MUTED, va="center")
    arrow(42, 99.5, 39, 92, "condition names only", lx=19.5, ly=95.6)
    ax.plot([47.5, 47.5, 88, 88], [120, 118.3, 118.3, 99], color="#4a4d55", lw=1.1)
    arrow(88, 99.2, 88, 92)
    ax.text(89.2, 108, "images", fontsize=7, color=MUTED, style="italic", va="center")
    # Step 3
    box(20, 49, 77, 9, "Calibrated Evidence Assessor (Evidence Engine v1.0, frozen)",
        "p_present → Platt calibration → likelihood ratio (LR) with 95% CI, per condition", fc="#dce8f7", ec="#2a5c9e",
        size=8.2, tcol="#1d4580")
    states = [("SUPPORTING", "lower 95% bound of LR ≥ 5", "#dff0e4", "#2f7a4f"),
              ("UNCERTAIN", "indeterminate:\nneither criterion met", "#f6efdc", "#9a7a2e"),
              ("REFUTING", "upper 95% bound ≤ 0.2\nand band check", "#f6e0de", "#a5463d"),
              ("INSUFFICIENT DATA", "outside calibrated range or\n< 20 development positives", "#eeeeee", "#6b6e75")]
    for i, (t, b, fc, ec) in enumerate(states):
        box(20 + i * 19.5, 37.5, 18.5, 9.5, t, b, fc=fc, ec=ec, size=7.4, tcol=ec)
    arrow(58.5, 49, 58.5, 47)
    for x in (39, 79):
        arrow(x, 64, x if x == 39 else 79, 58)
    box(20, 27, 37.5, 8.5, "Compare with report assertions",
        "stated findings → Agree / Not agree\n(box side checked when a side is stated)", fc="white", ec="#2a5c9e", size=7.6)
    box(59.5, 27, 37.5, 8.5, "Compare with report content",
        "supported, not in the report → Consider\n(possible omission)", fc="white", ec="#2a5c9e", size=7.6)
    arrow(38.75, 37.5, 38.75, 35.5)
    arrow(78.25, 37.5, 78.25, 35.5)
    box(24, 19.8, 69, 6.4, "Evidence-Annotated Radiology Report",
        "generated report + flags; interval-change descriptions are not verified by the evidence", fc="#dce8f7",
        ec="#2a5c9e", size=7.6, tcol="#1d4580")
    arrow(38.75, 27, 45, 25.5)
    arrow(78.25, 27, 72, 25.5)
    # Step 4
    box(20, 3, 50, 12, "Exploratory radiologist evaluation (this study)",
        "rated: generated findings · verification evidence\ninterval-change descriptions · anatomical grounding",
        fc="#ece4f6", ec="#6a4f9a", size=7.8, tcol="#4b3474")
    box(73, 4, 24, 10, "Final report", "intended clinical use;\nnot evaluated in this study", fc="white",
        ec="#6a4f9a", ls="--", size=7.6, tcol="#4b3474")
    arrow(58.5, 20, 45, 15)
    arrow(70, 9, 73, 9)
    fig.text(0.5, 0.004, "Schematic diagram: boxes describe the workflow and are not images or model outputs.",
             ha="center", fontsize=7.5, color=MUTED)
    fig.tight_layout(rect=(0, 0.012, 1, 1))
    fig.savefig(path, dpi=220)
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
    r = a.add_run("[Authors and affiliations]   ·   DRAFT, revision 17   ·   December 2026   ·   [TODO: target journal and its "
                  "abstract word limit]")
    r.italic = True
    r.font.size = Pt(10)


    # ---------------- abstract
    d.h("Abstract", 1)
    d.p("**Purpose.** Radiologists compare chest radiographs with prior examinations, and generated reports must be "
        "checked against the image. To evaluate a framework that combines longitudinal report generation with "
        "claim-blinded evidence collection, calibrated evidence assessment and radiologist review.")
    d.p("**Materials and Methods.** MedGemma 1.5 4B was fine-tuned on MIMIC-CXR comparison reports with supervised "
        "fine-tuning and reinforcement learning. CheXagent assessed 13 conditions given only the image and a "
        "condition name, without the report's assertion, certainty or side. On 499 NIH ChestX-ray14 prior-current "
        "pairs, report findings were evaluated alone, combined with CheXagent evidence, and against CheXagent alone. "
        "In a pre-specified experiment, CheXagent and MAIRA-2 localized 153 unilateral VinDr-CXR findings with no "
        "side, the correct side or the incorrect side named. A frozen likelihood-ratio rule classified evidence as "
        "supporting, indeterminate or refuting and was evaluated on 1,500 NIH test images and 3,000 VinDr-CXR images. "
        "Two radiologists rated 66 selected pairs in an exploratory, unblinded evaluation.")
    d.p("**Results.** Fine-tuned MedGemma used comparison language in 487 of 499 reports (base model, 3 of 499); "
        "this does not establish accurate interval-change descriptions. Adding CheXagent evidence raised mean AUC "
        "from 0.593 to 0.837 (difference, 0.244; 95% CI: 0.220, 0.269), but CheXagent alone reached 0.840. With the "
        "incorrect side named, CheXagent localized that side in 86% of findings and MAIRA-2 in 99%; without a named "
        "side, CheXagent discriminated the correct side (positive likelihood ratio, 6.73; 95% CI: 4.78, 10.52). "
        "Supporting evidence met its criterion for five of six conditions on NIH images; refuting evidence met its "
        "criterion only on VinDr-CXR, for cardiomegaly and pleural effusion, where training overlap is possible. "
        "Radiologists rated findings incorrect in 27 of 73 ratings (37%) when CheXagent did not support them and 10 "
        "of 60 (17%) when it did.")
    d.p("**Conclusion.** Supplying a side biased localization evidence, which supports collecting verification "
        "evidence without the asserted claim. The framework flagged findings for review but did not establish "
        "clinical utility.")


    # ---------------- introduction
    d.h("1. Introduction", 1)
    d.p("Radiologists rarely read a chest radiograph on its own. They compare it with prior examinations and report "
        "whether each finding is new, unchanged, better or worse. Medical vision-language models can now draft chest "
        "radiograph reports [MAIRA-2; MedGemma; CheXagent], and some use prior images or reports [MAIRA-2; "
        "Longitudinal-MIMIC; Dalla Serra 2023]. This makes longitudinal report drafting possible, but a draft is "
        "useful only if its statements can be trusted.")
    d.p("Generated reports can state findings the image does not support, miss findings that are present, place a "
        "finding on the wrong side, or describe change incorrectly. Wrong-side statements are a recognized error in "
        "radiology reports [Kathait 2024], vision-language models judged left-right relations in medical images at "
        "about chance level [Other Left], and generated reports can refer to prior examinations that were never "
        "provided [Banerjee DPO].")
    d.p("One safeguard is to check each generated finding against the image with a second model. In many "
        "verification designs, the checker receives the statement it is asked to check [CXRAgent; Mahmood 2025]. If "
        "the statement shapes the evidence the checker returns, the check can repeat the draft instead of testing it. "
        "We call this claim-induced verification bias. Laterality is a direct test case: a grounding model asked to "
        "localize \"left pleural effusion\" may return a box on the left because the prompt says so.")
    d.p("Claim-blinded evidence collection is an alternative. The checker receives the image and the name of a "
        "condition, but not the report text, the stated side or the stated certainty, and its evidence is compared "
        "with the report afterwards. This removes one direct source of conditioning. It does not make the checker "
        "correct, and it does not make the errors of the two models independent.")
    d.p("Model evidence also has to be weighed. Next-word probabilities from language models are not calibrated "
        "probabilities of disease [Gao 2024], and weak evidence for a finding is not evidence that the finding is "
        "absent. We therefore convert presence scores into condition-specific likelihood ratios and classify "
        "evidence as supporting, indeterminate or refuting using predefined criteria.")
    d.p("We evaluate a multi-model framework with four steps (Figure 1): longitudinal report generation with a "
        "fine-tuned MedGemma, claim-blinded evidence collection with CheXagent, calibrated evidence assessment, and "
        "an exploratory evaluation by radiologists. The study addresses four research questions:")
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
    d.p("**Contributions.**")
    d.bullets([
        "A MedGemma 1.5 4B model fine-tuned on MIMIC-CXR comparison reports, evaluated for comparison-style reporting "
        "and condition identification (RQ1).",
        "Claim-blinded evidence collection with CheXagent, compared with report-only, checker-only and combined "
        "scores and with MAIRA-2 as a second checker (RQ2a).",
        "A controlled experiment showing that naming a side in the localization prompt largely determined the side "
        "two chest radiograph models returned, while side-free localization by CheXagent separated the reference "
        "side from the opposite side (RQ2b).",
        "A frozen, condition-specific evidence rule evaluated on held-out and external images, with its development "
        "history disclosed (RQ3).",
        "An exploratory evaluation by two radiologists of generated findings, verification flags, additional "
        "findings, interval-change descriptions and grounding (RQ4).",
    ])


    # ---------------- related work
    d.h("2. Related work", 1)
    d.p("**Chest X-ray vision-language models.** CheXagent is an instruction-tuned chest X-ray model that "
        "answers questions and localizes findings [CheXagent]. MAIRA-2 generates grounded findings from "
        "current and prior images [MAIRA-2]. MedGemma is a medical vision-language model that can draft "
        "reports [MedGemma; MedGemma 1.5].")
    d.p("**Evaluating generated reports against a reference.** Clinical-efficacy measures compare labels extracted from generated and reference reports by automatic labelers such as CheXbert [CheXbert]; entity-relation measures compare entities and relations defined by schemas such as RadGraph [RadGraph]; language-model judges count clinically significant errors "
        "[GREEN]; RadFact checks sentence entailment, including boxes [MAIRA-2]. All need a reference report.")
    d.p("**Checking generated findings against the image.** Mahmood et al. trained a dedicated "
        "fact-checking model that labels each report finding real or fake and predicts its box, evaluated on "
        "ChestX-ray8, VinDr-CXR, MS-CXR and Chest ImaGenome [Mahmood 2025]; the same group pairs it with "
        "language-model correction [Mahmood 2024]. Counter-evidence verification localizes each claim with a "
        "grounding model, masks the region and tests whether the claim persists [CoEV]. Other methods turn "
        "claims into visual questions [UniVRSE], use the generator's hidden states [ReXTrust], re-measure "
        "specific findings with dedicated modules [FactCheXcker], or benchmark error correction, including "
        "side confusion [CorBenchX]. In the methods we found, the checker receives the claim it checks.")
    d.p("**Agentic systems and validation.** Agent frameworks coordinate chest X-ray tools under a "
        "language-model planner [MedRAX; CXRAgent]; our implementation builds on MedRAX. CXRAgent's EDV gives "
        "the statement and the image to a multimodal model. RadAgents prompts MAIRA-2 with a side-free "
        "pneumothorax phrase and assigns the side afterwards from lung masks, for its own reading rather than "
        "to audit a report [RadAgents]. In medical visual question answering, verifiers accepted most incorrect candidate answers, and hiding the candidate did not reliably prevent this [Verification Mirage]; in a 20-question pilot, agents revised correct answers mainly when a false finding was attributed to a radiologist [Deference].")
    d.p("**Prompt dependence and laterality.** Language models tend to agree with beliefs a user states [sycophancy], and medical vision-language models change answers when a diagnosis or premise is suggested [EchoBench]. When the anatomy or disease in a chest X-ray question is swapped for one that does not fit, models often keep their original answer [HEAL-MedVQA]. Most natural-image grounding models assume the referent exists and return a box even when an expression's attributes do not match the image [C-REC], and one chest X-ray grounding model (RadVLM) often confused left and right structures on horizontally flipped images [AnatomiX]. We found no controlled measurement of whether chest X-ray grounding "
        "models localize the side named in the prompt. Answering verification questions without the draft's answers in the prompt has a text-only precedent in factored chain-of-verification, although the questions themselves are derived from the draft [CoVe].")
    d.p("**Confidence from vision-language models.** First-token yes/no probabilities from a medical vision-language model have been used with conformal prediction to separate certain from uncertain findings [CONRep]; studies of medical vision-language "
        "confidence stress errors at high confidence [Calibrated triage]. Head-to-head grounding comparisons "
        "of CheXagent and MAIRA-2 exist on other datasets and tasks, with rankings that depend on the task, for example anatomical versus abnormality grounding [RadVLM; AnatomiX; CheXOne].")
    d.p("**Prior-aware report generation.** MAIRA-2 conditions on prior images and reports [MAIRA-2]; "
        "Prior reports have been used as inputs [Longitudinal-MIMIC; Dalla Serra 2023]. Supervised fine-tuning "
        "followed by GRPO has been applied to chest X-ray reports [EditGRPO; CheXOne], and GRPO has trained an interval-change labeling step [STRIVE]; in one small classification study, reinforcement learning after supervised training lowered performance on NIH images [ChexReason], and generated reports can contain hallucinated comparisons [Banerjee DPO].")

    # ---------------- methods
    d.p("More recently, CLEAR [Zou 2026] investigated visually unsupported clinical statements using "
        "phrase-conditioned grounding and localized counterfactual image perturbations. Rather than treating "
        "grounding alone as proof of a finding, CLEAR evaluates how the model's responses and image-phrase "
        "alignment change when candidate image regions are perturbed. Our study examines a complementary "
        "question: whether the assertion supplied to a verifier influences the evidence it produces. We evaluate "
        "this effect experimentally through laterality-conditioned prompting, and assess evidence obtained "
        "without supplying the asserted side.")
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
    d.p("**How this study differs.** The approaches above give the checker the claim, train a dedicated "
        "fact-checking model, or perturb the image. We did not evaluate these systems ourselves, including EDV's "
        "multimodal validator. Our study differs in three ways: it measures, in a controlled experiment, how much a "
        "stated side changes the localization evidence of two general-purpose checkers; it collects presence and "
        "localization evidence without the report's assertion; and it states that evidence on a likelihood-ratio "
        "scale with predefined criteria, within a workflow that also generates longitudinal reports.")


    # ---------------- methods
    d.h("3. Methods", 1)
    d.h("3.1 Study design and framework", 2)
    d.fig(fig1, "The four-step framework and its research questions. Step 1: a fine-tuned MedGemma writes a "
                "longitudinal report. Step 2: CheXagent collects presence and anatomical grounding evidence through "
                "two claim-blinded paths, verification of conditions named in the report (EDV) and independent "
                "screening of 13 predefined conditions (IXA). Step 3: the frozen Evidence Engine classifies the "
                "evidence, which is then compared with the report. Step 4: exploratory radiologist evaluation. Boxes "
                "are schematic; the inputs used in each experiment are given in Sections 3.4 to 3.8.", width_cm=16)
    d.p("This retrospective study evaluated the four-step framework in Figure 1. In Step 1, a fine-tuned MedGemma "
        "writes a longitudinal report. In Step 2, CheXagent collects presence and localization evidence for the "
        "conditions named in the report and for a fixed list of 13 conditions, without receiving the report's "
        "assertions. In Step 3, a frozen evidence rule classifies presence scores as supporting, indeterminate or "
        "refuting, and the evidence is compared with the report to flag potentially unsupported findings and "
        "possible omissions. In Step 4, two radiologists rated the outputs in an exploratory evaluation. Figure 1 "
        "shows the intended workflow. Public datasets lack some of its inputs (for example, NIH has no prior "
        "reports), so the inputs used in each experiment are stated in Sections 3.4 to 3.8.")
    d.p("**Analysis protocols.** For each main analysis, a prospectively specified, version-controlled protocol "
        "stating data, models, prompts, measures, hypotheses and decision rules was committed before the model "
        "outputs it analyses were generated or, where an amendment says so, generated but not yet read. Changes were "
        "made only as dated amendments. The protocols were not registered in a public registry; we call these "
        "analyses pre-specified. Supplementary S9 lists each protocol with its commit, date and the evidence already "
        "known when it was written. Analyses added after results were known are labeled exploratory. Two departures "
        "concern the Evidence Engine and are described in Section 3.6: its protocol was written after raw CheXagent "
        "scores on the NIH test images had been examined, and its REFUTING rule was amended after the first "
        "evaluation on those images. Git commit times establish the order of commits, not when results were first "
        "viewed. [TODO: ethics statement and IRB determination or exemption.]")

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
    d.p("**Patient separation.** The NIH random sample and the enriched images contain one image per patient, "
        "and no patient appears in more than one of the four NIH groups (development and test, random and "
        "enriched: 3,500, 1,500, 420 and 180 patients). None of the 499 prior images is in any group; each belongs "
        "to the same patient as its test-split current image. The 20 NIH radiologist-review pairs are drawn from "
        "the 499 test pairs, so these images appear in both E4 and the radiologist evaluation. The 947 grounding "
        "findings come from 699 patients; 42 of these patients also have a different image in the test split. "
        "With one image per patient, patient-level and image-level resampling are the same design for the NIH "
        "presence and fusion analyses (Supplementary S7). Indiana was split by image; the VinDr and Indiana files "
        "provide no patient identifiers. Separation between the MIMIC-CXR fine-tuning data and the 46 MIMIC-CXR "
        "review pairs has not yet been verified [TODO Jay: confirm that none of the 46 pairs was used for training, validation or checkpoint selection].")
    d.p("**Our own prior use of the evaluation data.** Exclusion from a model's training is different from "
        "exclusion from our research process. The same 544 Indiana images were our first CheXagent development "
        "set (2026-09-27): CheXagent's presence AUCs on them, a 70/30 split and an Indiana-fitted comparator "
        "calibration were produced then, before the E2 protocol. The decisions to use CheXagent as the default "
        "checker and \"Is there {condition}?\" as its query were made after those results were seen. No "
        "threshold or calibration used in any reported analysis was fitted on Indiana (the engine is fitted on "
        "NIH development data), and MAIRA-2 was first run on Indiana under the E2 protocol. Indiana is "
        "therefore held out from both models' documented training, but not untouched by our process. The NIH "
        "test images were used for raw-score checks before the engine protocol and for the engine's first "
        "evaluation before its REFUTING amendment (Section 3.6). VinDr was first read for the engine's external "
        "validation, pre-specified on 2026-09-27; its data source was amended on 2026-10-04, before any VinDr "
        "data were obtained.")

    d.h("3.3 Models and training provenance", 2)
    d.table(["Role", "Model", "Version and runtime"], [
        ("Checker", "CheXagent-2-3b [CheXagent]", "StanfordAIMI/CheXagent-2-3b, snapshot 8f19b53a in every "
         "experiment (the only snapshot in the local cache; the loading code does not pin a revision) [CheXagent-2-3b]; bf16; "
         "transformers 4.46; greedy"),
        ("Checker", "MAIRA-2 [MAIRA-2]", "Revision 795a2b1c; bf16 (8-bit in the laterality test); greedy"),
        ("Report generator", "MedGemma 1.5 4B, base [MedGemma 1.5]", "Ollama model medgemma1.5:4b (manifest SHA-256 8b992bfb77b4; model layer a051c2bd4ab8), Q4_K_M 4-bit quantization; temperature 0. Its correspondence to Google's "
         "google/medgemma-1.5-4b-it weights was not verified"),
        ("Report generator", "MedGemma 1.5 4B, team-trained [MedGemma 1.5]", "Supervised then reinforcement-learning "
         "fine-tuning on MIMIC-CXR comparison reports [MIMIC-CXR]; merged weights, revision e346cb1; bf16; "
         "transformers 4.57.3; greedy"),
        ("Report reader", "Qwen3.8, 27.3B parameters (Ollama library model qwen3.8, family qwen35), run as a "
         "local copy tagged qwen3.8-edv", "Ollama (0.40.21 installed; run-time version not recorded); manifest "
         "SHA-256 67f762aeb910; Q4_K_M; context 8,192 tokens; temperature 0; thinking disabled. Used for every "
         "report reading in this study"),
    ], widths=[3, 4.8, 8.7], caption="Models, versions and runtimes.", size=8.5)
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
    d.p("**Fine-tuned report generator.** The team fine-tuned MedGemma 1.5 4B to write comparison reports. "
        "Each training example pairs a prior and a current MIMIC-CXR image with the prior report and the "
        "clinical indication, and the target is the radiologist's report of the current study, which describes "
        "interval change and gives an impression (input format in Supplementary S1). Training data came from a "
        "MIMIC-CXR subset of 3,548 patients with two time points; 5% of patients (177) were held out for "
        "validation. Supervised fine-tuning used 10,674 training and 566 validation pairs, and reinforcement "
        "learning 10,641 training and 518 validation pairs. Supervised fine-tuning used low-rank adaptation "
        "[LoRA] (rank 16, dropout 0.05, all linear layers; 3 epochs; learning rate 2 × 10^-4; batch size 4 with "
        "4-step gradient accumulation; bf16; maximum length 4,096 tokens; loss on the target report only), and the "
        "adapters were merged. Reinforcement learning used group relative policy optimization [GRPO] with a new "
        "language-model-only adapter (rank 32; 1,200 steps; learning rate 5 × 10^-6; 8 samples per prompt at "
        "temperature 0.7). The reward was the RadGraph-XL partial F1 [RadGraph-XL] plus 0.3 times a "
        "completion-format reward that penalized truncated outputs. Checkpoints saved every 100 steps were compared "
        "with greedy decoding on the validation patients by RadGraph-F1; step 600 was selected (mean RadGraph-F1 "
        "about 0.28). The merged weights are published as vaniinfoorg/medgemma_trained (revision e346cb1). These training details are taken from the training team's description [TODO Jay: confirm the details in this paragraph]. Fine-tuning used "
        "MIMIC-CXR only, so no NIH image was used in fine-tuning; MedGemma's own pretraining data are described in "
        "[MedGemma; MedGemma 1.5].")

    d.p("**Configurations used in this study.** In its training format, the model receives the prior and current "
        "images, the prior report and the clinical indication. NIH pairs have no prior report or indication, so "
        "placeholders were used (\"Not available.\", \"Not provided.\"). For the MIMIC-CXR radiologist-review pairs, "
        "the prior report and indication were provided. The base MedGemma comparison model received the prior and "
        "current images with an instruction to note change, through a 4-bit runtime rather than bf16 (Table 3).")


    d.h("3.5 Step 2: claim-blinded evidence collection (RQ2)", 2)
    d.p("**Two evidence paths.** For claim-blinded verification (EDV in Figure 1), CheXagent is asked only about the "
        "conditions named in the generated report. For independent screening (IXA), it is asked about all 13 "
        "conditions on every image, whatever the report says. In both paths it receives the image and a condition "
        "name, never the report text, the asserted presence, the certainty or the side. The two paths use the same "
        "model, so their evidence is not independent. **Image inputs differ by experiment.** Presence scores used the "
        "current image alone, except in E4 settings (b) and (c) and for the NIH radiologist-review pairs, where the "
        "primary score used the prior and current images together; VinDr-CXR images and the MIMIC-CXR review pairs "
        "used the current image only. Localization always used the current image.")
    d.p("**Terminology.** *Claim-blinded evidence:* the checker receives the image and the name of a condition "
        "from a fixed list, never the report text, the stated side, the stated certainty or whether the report "
        "asserts the condition. The checker still knows which condition is being tested. *Laterality-blinded "
        "localization:* the localization prompt names the condition but not its side; the returned box's side is "
        "compared with the asserted side afterwards. *Laterality-conditioned localization:* the prompt includes a "
        "side.")
    d.p("**Kinds of independence.** We use five distinct notions and do not treat one as evidence for another. "
        "(1) *Claim-blinded evidence collection* is a property of the checker's inputs: CheXagent receives the "
        "image and a condition name, never the report text, stated side or certainty. (2) *Patient separation*: "
        "no patient contributes images to both development and evaluation data (Section 3.2). (3) *Independence "
        "of rule development and evaluation*: an evidence rule is fixed before the data used to evaluate it are "
        "examined; Section 3.6 states where this did not hold. (4) *Training independence*: the evaluation images "
        "were not in a model's training data; this is documented only at the dataset level (Table 4). (5) "
        "*Statistical dependence between model outputs*: MedGemma, CheXagent and MAIRA-2 were trained on "
        "overlapping public data, including MIMIC-CXR, so their errors may be correlated even when one model "
        "never sees the other's output. Claim-blinded collection does not establish statistical independence, "
        "and we did not measure the correlation of the models' errors.")
    d.p("**Presence.** For every image, each checker is queried for all 13 conditions, regardless of what the "
        "report states. CheXagent: \"Is there {condition}?\"; the score (p_present) is the probability of "
        "\"Yes\" relative to \"No\" as the first answer token. MAIRA-2 has no question-answering mode, so its "
        "score is computed by teacher forcing after its standard report prompt. For a positive sentence "
        "(\"There is {a} {condition}.\") and a negative one (\"There is no {condition}.\"), we sum the token "
        "log-probabilities, including the final period, without an end-of-sequence token and without length "
        "normalization. The score is P(positive) / (P(positive) + P(negative)). The processor-generated prompt "
        "for a single image contains the phrase \"in comparison to the prior frontal image\" even when no "
        "prior is supplied; we did not assess its effect.")
    d.p("**Localization.** \"Please locate the following phrase: {condition}\" (CheXagent) or MAIRA-2's "
        "phrase-grounding input with the capitalized condition name. Side words are never included, except in "
        "the laterality-conditioned arms of E1. Exact prompts are in Supplementary S1.")
    d.p("**Box side.** Each box is assigned a side from its center (the patient's right is the image's left). "
        "A box whose left edge lies left of 40% of the image width and whose right edge lies right of 60% "
        "counts for both sides. A case agrees with a side if that side is among its boxes' sides. A case "
        "without boxes agrees with neither side.")


    d.h("3.6 Step 3: calibrated evidence assessment (RQ3)", 2)
    d.p("For six principal conditions, Platt calibration [Platt 1999] on NIH development data (random sample) maps p_present "
        "to a calibrated probability q at the development prevalence π: logit q = a·logit(p) + b. The likelihood ratio [Diagnostic LR] is LR(p) = odds(q(p)) / odds(π), with a 95% CI from 1,000 Platt refits on bootstrap resamples of "
        "the development set, stored on a fixed grid. States: SUPPORTING if the lower 95% bound of LR is at least "
        "5; REFUTING if its upper bound is at most 0.2 and, in addition, the development score band containing p "
        "(edges 0, 0.02, 0.05, 0.1, 0.2, 0.4, 0.6, 0.8, 0.9, 1) has an empirical LR whose upper bound, the 97.5% Clopper-Pearson upper limit of the positives' share divided by the 97.5% lower limit of the negatives' share [Clopper-Pearson 1934], is also at most 0.2; otherwise UNCERTAIN (reported as indeterminate). INSUFFICIENT DATA is "
        "returned when fewer than 10 development scores lie at or beyond p in its tail, or the condition has "
        "fewer than 20 development positives. The band check used the development random sample and the 420 "
        "enriched development images. The specification, parameters and checksums were frozen (tag "
        "evidence-engine-v1.0, commit a277a8a, 2026-09-27). Exact cut-offs are in Supplementary S8.")
    d.p("**Development history.** The engine's protocol was written after raw CheXagent scores on the NIH test "
        "images had been examined in an earlier calibration study, but before any engine state was evaluated on "
        "them. The SUPPORTING rule was evaluated once on the test images and not changed. The original REFUTING "
        "rule (likelihood-ratio bound only) did not meet its criterion for some conditions in that evaluation; "
        "the band check was then added and the amended rule evaluated on the same images, so NIH REFUTING results "
        "for v1.0 are test-informed and are reported alongside the original rule. A separate evaluation of the "
        "frozen engine on VinDr-CXR was pre-specified after the freeze and before any VinDr data were obtained. "
        "Commits and dates are in Supplementary S9.")
    d.p("**Provisional cut-offs for seven further conditions** (pneumonia, infiltration, emphysema, nodule, "
        "mass, fibrosis, pleural thickening) were fitted the same way on NIH development data (design committed "
        "2026-10-09 before any reading; values committed the same day). A state was used only if its "
        "empirical likelihood ratio passed a pre-specified check on the NIH test split, which is also the E4 "
        "test set; the check used labels and CheXagent scores but no report. Five SUPPORTING states (emphysema, "
        "nodule, mass, fibrosis, pleural thickening) and one REFUTING state (nodule) passed (Supplementary S8). "
        "They enter E4 only through the editing rule. Because their selection used the E4 test images, the "
        "editing rule is not fully independent of its test set.")

    d.p("**Verification flags.** Evidence is compared with the report only after it is collected. For a condition the "
        "report states, the flag is Agree when the evidence is SUPPORTING and, if the report states a side, "
        "CheXagent's box lies on that side; otherwise it is Not agree (indeterminate or refuting evidence, evidence "
        "leaning against the finding with a likelihood ratio below 1, a box on the opposite side, or no box). A "
        "condition the report does not state is marked Consider when screening finds SUPPORTING evidence. Devices "
        "are not checked. Flags are shown to the radiologist and do not change the report; interval-change "
        "descriptions are not checked by the evidence.")


    d.h("3.7 Experiments", 2)
    d.p("Experiments keep the identifiers of their protocols (E1-E5). E1 (laterality conditioning) and E3 "
        "(grounding) address RQ2b; E2 (presence, CheXagent vs MAIRA-2) and E4 score fusion address RQ2a; the "
        "evaluation of the Evidence Engine addresses RQ3; E4 report editing and the radiologist evaluation address "
        "RQ4.")
    d.p("**E1, laterality conditioning (VinDr-CXR, pre-specified).** For 153 findings marked on one side only "
        "(pleural effusion 104, consolidation 24, pneumothorax 15, atelectasis 10), each checker localized the "
        "finding three times: with no side, with the true side and with the opposite side. Primary endpoint: "
        "LR+ = P(box on the side in question | that side is true) / P(box on the side in question | that side "
        "is false) for side-free prompts, supported if its lower 95% bound exceeds 1. Co-primary: the increase "
        "in opposite-side agreement from side-free to side-naming prompts (one-sided exact McNemar, "
        "Holm-adjusted across the two models). CIs are clustered by image.")
    d.p("**E2, presence (pre-specified).** Paired AUC difference, CheXagent minus MAIRA-2, per dataset and "
        "condition (29 comparisons with labels). Criterion: 95% CI above 0. Comparisons with fewer than 10 "
        "positives are reported but not counted.")
    d.p("**E3, grounding (pre-specified).** Each checker localized each of 947 boxed NIH findings from the "
        "side-free condition name. Hit: the best of its boxes has IoU at least t with the radiologist's box. "
        "Primary: recall at IoU 0.5 (two-sided). Secondary: IoU 0.3, pointing game [pointing game], union-of-boxes recall. "
        "Bootstrap resamples keep all findings of one image together.")
    d.p("**E4, downstream use with generated reports.** MedGemma reports were read for 13 conditions by the "
        "report reader, which had to quote the sentence it relied on; an answer whose quote was not in the "
        "report counted as not stated. Report score: 1 stated, 0.5 possible, 0 not stated.")
    d.bullets([
        "*Score fusion (pre-specified):* each checker's score is converted to its percentile among that "
        "checker's scores, without labels; fused score = 0.5 × report score + 0.5 × percentile. Hypotheses: "
        "fused (CheXagent) exceeds report alone, and fused (CheXagent) exceeds fused (MAIRA-2), in mean AUC over "
        "conditions with at least 10 positives.",
        "*Checker-only baselines (exploratory, added in review):* each checker's score alone on the same images, "
        "and fused minus checker alone.",
        "*Report editing (pre-specified secondary):* a condition the report states (score at least 0.5) is "
        "removed if CheXagent's evidence is against it, and pleural effusion or cardiomegaly is added if the "
        "evidence supports it. The rule was fixed on 2026-10-13 (chexagent_revision_rule.md), before the E4 "
        "protocol, by reference to the decision function chexagent_reliability.decide. For the six engine "
        "conditions, evidence is SUPPORTING or REFUTING as defined above. Where the engine returns "
        "INSUFFICIENT DATA because p_present lies outside the development support, that function overrides it: "
        "p_present at least 0.5 counts as supporting, below 0.5 as against. This fallback is not part of Evidence "
        "Engine v1.0 and was not stated in the E4 protocol itself. For the other seven conditions, the "
        "provisional states are used. The rule's design (removal on against; additions limited to the two "
        "conditions) was justified by reliability figures that included NIH test-split images. Summaries "
        "follow each setting's protocol: in (a), sensitivity and specificity pooled over all 13 conditions; in "
        "(c), their means over the 9 conditions with at least 10 positives; balanced accuracy is their mean.",
    ])
    d.p("Settings: (a) base MedGemma, 1,500 single test images, percentiles from the development split; (b) base "
        "MedGemma on the 499-pair subset, with prior and current images given to all models, percentiles within "
        "the 499; (c) team-trained MedGemma on the same 499 pairs, in its training input format, with "
        "placeholders (\"Not available.\", \"Not provided.\") for the prior report and indication, which NIH "
        "lacks. Settings (b) and (c) use a subset of (a)'s images and share checker readings, so the three are "
        "related evaluations, not independent replications.")
    d.p("**E5, robustness (exploratory).** Alternative MAIRA-2 scores; side named in the localization phrase "
        "(40 NIH pneumothorax cases); CheXagent given two images versus one; grounding without cardiomegaly.")


    d.h("3.8 Step 4: exploratory radiologist evaluation (RQ4)", 2)
    d.p("**What the evaluation measures.** The radiologists rate four separate capabilities, not overall report "
        "quality: (1) whether each finding MedGemma states is present on the current image; (2) whether "
        "CheXagent's claim-blinded verdict on that finding (Agree or Not agree) is correct; (3) whether the "
        "change MedGemma describes relative to the prior examination (new, unchanged, worse, better, resolved, or "
        "none stated) is correct; and (4) whether CheXagent's box marks the finding's anatomical location. "
        "Ratings are made per finding, so each capability is assessed on the same findings and can be reported "
        "separately. Conditions found only by CheXagent, and conditions in the reference report that neither "
        "model stated, are rated as well, which measures CheXagent's added findings and both models' misses.")
    d.p("**Cases.** This evaluation is exploratory and is not an independent clinical validation cohort. It "
        "covered 66 unique prior and current chest X-ray pairs: 20 NIH pairs drawn from the 499 test pairs used "
        "in E4, 26 MIMIC-CXR pairs from an earlier evaluation set and 20 from the team's held-out MIMIC-CXR set. "
        "Pairs were selected to include the six principal conditions, so the set is enriched and is not a random "
        "sample. Five MIMIC-CXR pairs share a patient with another pair, because the earlier image of one pair is "
        "the current image of another (see Section 3.2 on separation from the fine-tuning data).")
    d.p("**Model outputs shown.** For each pair, the fine-tuned MedGemma wrote a report from the prior image, "
        "the prior report and the clinical indication, and the current image (its training format; NIH pairs "
        "used placeholder text for the prior report and indication). The language-model reader extracted the "
        "13 conditions it stated and the change it reported for each (new, unchanged, worse, better, resolved, "
        "or no change stated, with a verbatim quote). CheXagent, without the report, answered \"Is there "
        "{condition}?\" for each condition, from the current image for MIMIC-CXR pairs and from the prior and current images (the two-image score of E4) for NIH pairs. Its evidence was shown as the verification flags of Section 3.6. Conditions CheXagent "
        "found that MedGemma did not state, and conditions in the reference report that neither model stated, "
        "were listed as separate rows. CheXagent boxed each finding MedGemma stated on the current image.")
    d.p("**Readers and grading.** Two radiologists [TODO: qualifications and years of experience] rated the "
        "pairs: Reader A 53 pairs (163 findings) and Reader B 32 pairs (98 findings); both rated the same 19 pairs "
        "(53 findings). Each page showed the prior, current and boxed images, the reference report, MedGemma's "
        "report and a table with one row per finding, so readers were not blinded to the reference report or "
        "the model outputs. For every finding they rated four dimensions on a five-point scale (1, completely "
        "incorrect; 5, completely correct) or left an item blank if it could not be assessed. Scores of 3 to 5 "
        "counted as correct and 1 to 2 as incorrect. When a reader rated the same finding on two forms, the score from form A (Reader A) or form B (Reader B) was used. Emphysema and pleural thickening were excluded, because they "
        "are hard to judge on a radiograph. Findings rated by both readers count once per reader (rating "
        "events). The analyses were chosen after the scores were seen: the share of MedGemma findings rated "
        "incorrect when CheXagent agreed versus did not agree, the share of CheXagent's additional findings rated "
        "correct, and agreement between readers on the shared pairs (percent agreement and linearly weighted κ [Cohen 1968], with 2,000 bootstrap resamples of findings). Proportions use Wilson intervals, and differences in proportions use Newcombe's hybrid score interval [Newcombe 1998]. MIMIC-CXR material was shared only under the PhysioNet data use agreement.")



    # ---------------- results

    d.h("3.9 Statistical analysis", 2)
    d.p("AUC is the Mann-Whitney statistic [Hanley-McNeil 1982]. CIs for AUCs, recalls and paired differences use 2,000 bootstrap resamples with fixed seeds [Davison-Hinkley]; proportions use Wilson intervals [Wilson 1927]; discordant pairs use exact McNemar tests [McNemar 1947], adjusted with the Holm method [Holm 1979] where stated. Means over conditions include conditions with at least 10 positives.")
    d.p("**Likelihood-ratio intervals for evidence states.** To evaluate the engine, we report the observed "
        "likelihood ratio of each state, P(state | positive) / P(state | negative). The pre-specified percentile "
        "bootstrap was degenerate when no positive fell in a state and unreliable when only a few did, so after an "
        "audit of the results we report asymptotic score intervals for a ratio of two independent proportions "
        "[Koopman 1984; Miettinen-Nurminen 1985], which stay defined when a count is zero but can be liberal in "
        "small, unequal samples [Fagerland 2015]. Point estimates and the engine's cut-offs, which were set with "
        "the methods in Section 3.6, are unchanged; the pre-specified intervals are in Supplementary S10. The "
        "laterality LR+ (E1) keeps its pre-specified image-clustered bootstrap interval, which was not "
        "degenerate.")
    d.p("**Multiplicity.** E1's co-primary test was Holm-adjusted across the two models, as pre-specified. The "
        "29 presence comparisons (E2) and the six fusion hypotheses (E4) were pre-specified as individual tests "
        "without adjustment, and are reported that way. Two exploratory Holm adjustments were added in review "
        "(Supplementary S7), both from bootstrap p-values, two-sided: p = min(1, 2(1 + k) / (B + 1)), where k is "
        "the number of the B = 2,000 resampled differences on the far side of zero. For E2, the pre-specified "
        "analysis scripts use fixed seeds and a fixed order, so we regenerated their exact resamples; this "
        "reproduced all 29 committed CIs to three decimals. Holm was applied across the 29. For E4, 2,000 new "
        "resamples were drawn and Holm applied across the six hypotheses. With B = 2,000, the smallest attainable "
        "p is 0.001, which limits how small adjusted values can be.")
    d.p("The p-value construction is described in Supplementary S7.")


    # ---------------- results
    d.h("4. Results", 1)
    d.h("4.1 Longitudinal report generation (RQ1)", 2)
    d.p("Longitudinal reporting and the report-only comparison below were exploratory (descriptive) analyses. "
        "On the 499 NIH prior-current pairs, which come from a dataset and hospital not used in fine-tuning, "
        "the fine-tuned MedGemma wrote comparison-style reports: 487 of 499 used comparison language (a word search "
        "for terms such as prior, interval, unchanged, new or worsen), against "
        "3 of 499 for base MedGemma given the same two images and an instruction to note change (Table 5). Its "
        "reports also identified labeled conditions better: mean AUC of the report score 0.593 vs 0.545 "
        "(+0.049, +0.025 to +0.073). The largest per-condition differences were consolidation, atelectasis, "
        "pneumothorax and pleural effusion. Both models rarely mentioned emphysema, nodules, fibrosis or "
        "pleural thickening, so their scores for those conditions were near chance.")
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
    d.p("Three cautions apply. The two models differ in quantization (base: 4-bit through Ollama; fine-tuned: "
        "bf16 through transformers), runtime and input format, so the comparison does not isolate the effect of "
        "fine-tuning. The fine-tuned model ran without the prior report and indication it was trained with. And "
        "the NIH labels describe the current image only, so they cannot test the interval-change statements; "
        "radiologists rated change descriptions in the exploratory evaluation (Section 4.5). With CheXagent's "
        "evidence added, both generators reached similar detection (0.835 and 0.837; Table 6), because "
        "CheXagent's evidence carries most of the discrimination.")

    d.p("**Answer to RQ1.** Fine-tuning changed what MedGemma writes: its reports used comparison language and "
        "identified labeled conditions somewhat better than the base model. Because the two models also differ in "
        "runtime and input format, the comparison does not isolate the effect of supervised fine-tuning and "
        "reinforcement learning, and comparison language does not show that the described changes are correct. In "
        "the exploratory radiologist evaluation, 77% of change descriptions were rated correct, with low agreement "
        "between readers (Section 4.5).")


    d.h("4.2 Finding-presence evidence (RQ2a)", 2)
    d.fig(fig3, "Presence AUC of CheXagent (blue) and MAIRA-2 (orange) with 95% CIs, by dataset and condition. "
                "Left numbers: positives / images.")
    d.p("CheXagent's AUC point estimate exceeded MAIRA-2's in all 29 comparisons; the pre-specified criterion "
        "was met in 26 (Supplementary S3). The criterion was not met for NIH consolidation (+0.101, -0.004 to "
        "+0.211), NIH pneumonia (9 positives) or NIH infiltration (both models near chance). After the "
        "exploratory Holm adjustment across the 29, all 26 remained significant (adjusted p 0.029 for each, a "
        "value set by the bootstrap's resolution rather than by the size of the differences). On Indiana, which CheXagent's authors state was held out from training and which MAIRA-2 used only as an external test set, the criterion was met for all 6 "
        "conditions (differences +0.091 to +0.349); CheXagent's results on these images were known to us "
        "beforehand (Section 3.2). NIH and VinDr are among CheXagent's documented source datasets (image-level "
        "overlap unknown for NIH and suspected for VinDr), so differences there may be inflated (Section 5).")
    d.p("**CheXagent evidence improves identification of conditions over MedGemma's findings.** All six "
        "pre-specified hypotheses were supported (Table 6; Figure 4). Adding CheXagent's evidence raised mean "
        "AUC over MedGemma's findings alone by +0.306, +0.291 and +0.244 in settings a, b and c, including +0.244 "
        "(0.593 to 0.837) for the fine-tuned MedGemma, and by +0.144 to +0.162 more than adding MAIRA-2's. With "
        "the exploratory Holm adjustment across the six, each adjusted p was 0.006 (two-sided; no resampled "
        "difference at or below zero).")
    d.p("**Where the improvement comes from.** The checker-only baselines added in review show that the gain is "
        "CheXagent's own detection: in every setting, CheXagent's score alone was as discriminative as the "
        "combination (difference -0.002, -0.004 and -0.003; 95% CIs -0.003 to -0.002, -0.007 to -0.002 and "
        "-0.008 to +0.004). MedGemma's findings added no further discrimination on top of CheXagent. Fusion with MAIRA-2 modestly improved on MAIRA-2 alone, with intervals above zero "
        "in all three settings (+0.016, +0.007, +0.027; Supplementary S7). For "
        "some averaged conditions the report score was the same for every image (emphysema, fibrosis and "
        "pleural thickening in setting a), so the fused ranking there came entirely from the checker.")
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
    d.p("**Scoring MAIRA-2 (exploratory).** For one image, MAIRA-2's own report described an effusion that "
        "the fixed sentence pair scored low. On 300 development images, a score from 10 sampled reports "
        "tracked MAIRA-2's own statements most closely (AUC 0.959 against its greedy report), but detected "
        "NIH-labeled conditions less well than the pre-specified score (mean AUC 0.777 vs 0.828; CheXagent "
        "0.863 on the same images). Alternatives helped only for pleural effusion (0.900 vs 0.864). The "
        "pre-specified score was the best of the four we tested at detecting labeled conditions "
        "(Supplementary S5).")

    d.p("**Answer to RQ2a.** Yes, compared with generated reports alone: adding claim-blinded CheXagent evidence "
        "raised mean AUC by 0.24 to 0.31 over the report score, and by more than adding MAIRA-2. The gain came from "
        "CheXagent's own detection, because CheXagent alone performed as well as the combination.")


    d.h("4.3 Localization evidence and laterality conditioning (RQ2b)", 2)
    d.fig(FIGV / "manuscript_laterality_schematic.png",
          "Schematic of the three prompt arms of the laterality experiment, for one right-sided finding. The "
          "drawing is illustrative only; it is not a radiograph and does not show model output. Quantitative "
          "results are in Figure 6 and Section 4.3.", width_cm=15)

    d.fig(fig2, "Side agreement on 153 one-sided VinDr-CXR findings, by prompt.", width_cm=16)
    d.p("When the prompt named the opposite side, CheXagent localized that side in 86% of cases (79-91%) and "
        "MAIRA-2 in 99% (96-100%). Opposite-side agreement rose from 14% to 86% (CheXagent) and from 41% to 99% "
        "(MAIRA-2) between side-free and side-naming prompts (109/0 and 89/0 discordant pairs; Holm-adjusted p "
        "< 10^-26 for both). With side-free prompts, CheXagent's boxes covered the true side in 99% of cases and "
        "the opposite side in 14%; the two overlap because boxes crossing the midline count for both sides. "
        "This gives LR+ 6.73 (4.78-10.52; supported). For MAIRA-2 the figures were 54% and 41% (LR+ 1.31, "
        "0.99-1.80), so the evidence of side discrimination was inconclusive. In an exploratory check on 40 NIH "
        "pneumothorax cases, both checkers localized whichever side the phrase named, true or opposite, in 40 of "
        "40 cases. With side-free prompts, MAIRA-2 placed most single boxes on the patient's right.")
    d.p("Localization is measured separately from presence: a box can be anatomically plausible even when the "
        "corresponding diagnosis is wrong, and a correct diagnosis can be poorly localized.")
    d.table(["Measure", "CheXagent", "MAIRA-2", "Difference [95% CI]"], [
        ("Recall at IoU 0.5 (primary)", "23.3%", "19.0%", "+4.3 [+1.7, +7.0]"),
        ("Recall at IoU 0.3", "52.5%", "30.3%", "+22.2 [+18.8, +25.6]"),
        ("Pointing game", "68.5%", "40.0%", ""),
        ("Mean IoU", "0.31", "0.22", ""),
        ("No box returned", "9 (1%)", "127 (13%)", ""),
    ], widths=[5, 3, 3, 4.5], caption="Grounding on 947 NIH radiologist boxes (pre-specified; image-clustered CIs).")
    d.p("At the strict standard, both checkers matched about one in five radiologist boxes. CheXagent located "
        "more findings at lenient standards. MAIRA-2 more often returned no box (74 of 116 pneumonia cases) "
        "but matched cardiomegaly boxes better (IoU 0.5 recall 100% vs 70%). Excluding cardiomegaly "
        "(exploratory), recall at IoU 0.5 was 15.1% vs 4.8%. Patient-clustered intervals were similar (+1.5 to "
        "+7.3 at IoU 0.5). Example cases in both directions are in Supplementary S6.")

    d.p("**Answer to RQ2b.** Naming a side largely determined the side both checkers localized, even when the "
        "named side was wrong. Without a stated side, CheXagent's localization distinguished the reference side from "
        "the opposite side; MAIRA-2's did not. Box overlap with radiologist boxes was modest for both checkers.")


    d.h("4.4 Calibrated evidence assessment (RQ3)", 2)
    d.p("The frozen engine assigns every score one of four states. Assigning a state is different from showing that "
        "the state carries the intended evidence strength, which we judged by whether the state's observed "
        "likelihood ratio met its criterion (lower 95% bound at least 5 for SUPPORTING; upper bound at most 0.2 for "
        "REFUTING), using unrounded values. On the 1,500 NIH test images, the engine assigned SUPPORTING to 0.9% to "
        "7.5% of images per condition, REFUTING to 0% to 58.5%, INSUFFICIENT DATA to at most 0.5%, and UNCERTAIN "
        "(indeterminate) to the rest.")
    d.p("**Evidence Engine states.** Table 8 gives the observed likelihood ratio of each evidence state with "
        "score 95% CIs (Section 3.9). The pre-specified bootstrap intervals are in Supplementary S10.")
    d.p("*Supporting evidence on NIH test images (pre-specified engine states).* On the 1,500 random test images, "
        "SUPPORTING evidence had likelihood ratios from 11.1 (atelectasis) to 21.3 (pulmonary edema). The lower "
        "95% bound was at least 5 for cardiomegaly, pleural effusion, pneumothorax, pulmonary edema and "
        "atelectasis. For consolidation, SUPPORTING was assigned to 13 images (3 of 27 positives), and its "
        "likelihood ratio of 16.4 (95% CI: 4.95, 50.1) did not establish the target of 5. These states were "
        "specified before any engine result on these images was seen, but raw CheXagent scores on the same "
        "images had been examined earlier (Section 3.6).")
    d.p("*Refuting evidence on NIH test images.* Under neither the original rule nor the amended v1.0 rule did "
        "any NIH refuting result establish an upper 95% bound of 0.2 or less (Table 8); atelectasis came closest "
        "under v1.0 (0.037; 95% CI: 0.007, 0.201), and pulmonary edema had no refuted positive among only 10 "
        "(upper bound 1.45). The amendment reduced the positives classified as refuting from 9 to 8 of 77 for "
        "pleural effusion and from 5 to 1 of 93 for atelectasis, and removed refuting for consolidation. Pleural "
        "effusion was the clearest shortfall: 8 of 77 effusions (10%) were classified as refuting.")
    d.p("*Frozen rule on VinDr-CXR (separate, pre-specified evaluation).* The protocol was committed after the "
        "engine was frozen and before any VinDr data were obtained. Three conditions had at least 20 positives. "
        "Supporting likelihood ratios were 18.3 (95% CI: 15.1, 22.2) for cardiomegaly, 94.8 (60.3, 148.8) for "
        "pleural effusion and 36.2 (16.7, 71.8) for consolidation. No positive image was refuted: 0 of 358 "
        "cardiomegaly cases (upper 95% bound of the likelihood ratio, 0.020) and 0 of 120 pleural effusion cases "
        "(0.040), while 1,434 of 2,642 and 2,224 of 2,880 negative images were refuted. The refuting criterion was "
        "therefore established for these two conditions only; consolidation is never refuted under the frozen "
        "rule, and pneumothorax (15 positives), atelectasis (10) and pulmonary edema (not labeled) could not be "
        "evaluated. These images come from VinDr-CXR's official training split, one of CheXagent's source "
        "datasets, so CheXagent may have seen them in training, and the VinDr results may overstate performance "
        "on new images.")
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
    d.p("**Answer to RQ3.** In part. Supporting evidence met its criterion for five of six conditions on NIH test "
        "images (all but consolidation) and for all three evaluable conditions on VinDr-CXR. Refuting evidence met its "
        "criterion only on VinDr-CXR, for cardiomegaly and pleural effusion, where CheXagent may have seen the images "
        "in training; no NIH refuting result met it.")


    d.h("4.5 Report assessment and radiologist evaluation (RQ4)", 2)
    d.p("**Report editing.** The yes/no rule changed balanced accuracy by +0.015 (+0.008 to +0.021) with base "
        "MedGemma in setting (a): pooled sensitivity rose from 0.113 to 0.145 and specificity fell from 0.989 to "
        "0.986. All 81 changes were additions of pleural effusion or cardiomegaly; 22 of them were correct by "
        "the NIH labels and 59 were not. With the trained MedGemma in setting (c), the change was -0.0005 "
        "(95% CI -0.001 to -0.000, reported at three decimals), "
        "because the rule rarely triggered (one correct removal and seven incorrect additions). Changing the "
        "summary to the other setting's definition did not change either conclusion (+0.019 in a; -0.0005 in c). "
        "These are the only measurements here of changed report content.")
    d.p("Removing the rule's provisional states or its fallback did not change any edit (Supplementary S7).")
    d.p("All analyses in this section are exploratory and count rating events (Section 3.8).")
    d.p("**MedGemma's findings.** Radiologists rated 97 of 134 MedGemma findings correct (72%; 95% CI: 64%, "
        "79%): Reader A 59 of 80 (74%) and Reader B 38 of 54 (70%).")
    d.p("**Verification flags.** Findings CheXagent did not support were rated incorrect more often (Table 9): "
        "27 of 73 (37%; 95% CI: 27%, 48%) versus 10 of 60 (17%; 95% CI: 9%, 28%) for supported findings. The "
        "difference pointed the same way for each reader and for the reference report, but for Reader B its "
        "interval included zero. The flag marked 27 of the 37 findings rated incorrect (73%; 95% CI: 57%, 85%), "
        "but also 46 of the 96 rated correct (48%; 95% CI: 38%, 58%), so Not agree marks a finding to look at "
        "again, not an error. Not agree reflected indeterminate evidence for 57 findings (16 rated incorrect), "
        "evidence leaning against the finding for 9 (7 incorrect) and a box on the opposite side for 7 (4 "
        "incorrect). No reviewed finding reached REFUTING evidence. One further rated finding (gastric distension) was shown as \"Not agree (not located)\"; it is not in Table 9, which therefore covers 133 of the 134 rated findings.")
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
    d.p("**Additional findings.** Conditions found by CheXagent's screening but not stated by MedGemma were "
        "rated correct in 28 of 41 cases by Reader A (68%; 95% CI: 53%, 80%) and 12 of 13 by Reader B (92%; 95% "
        "CI: 67%, 99%); 18 of 44 appeared in the reference report.")
    d.p("**Change descriptions and boxes.** Radiologists rated 101 of 132 change descriptions correct (77%; 95% "
        "CI: 69%, 83%): 56 of 72 when a change was stated and 45 of 60 when none was. They rated 72 of 128 "
        "CheXagent boxes as in the right place (56%; 95% CI: 48%, 65%): Reader A 50 of 74 (68%) and Reader B 22 "
        "of 54 (41%).")
    d.p("**Agreement.** Both readers rated findings on 16 of the 19 shared pairs (the other 3 had no rated "
        "findings). Excluding emphysema and pleural thickening, they gave the same verdict for 71% of MedGemma "
        "findings (n = 42), 74% of flags (n = 42), 69% of change descriptions (n = 32) and 72% of boxes (n = 29). "
        "Linearly weighted κ on the five-point scores was 0.43 (95% CI: 0.24, 0.60) for findings, 0.22 (0.01, 0.42) "
        "for flags, 0.13 (-0.13, 0.38) for change and 0.25 (0.01, 0.46) for boxes. Each reader agreed with the "
        "reference report on whether a finding was present in about half of the findings (Reader A 45% of 137; "
        "Reader B 57% of 79).")


    # ---------------- discussion
    d.p("**Answer to RQ4.** In this exploratory evaluation, findings CheXagent did not support were rated incorrect "
        "about twice as often as supported findings, and most additional findings from screening were rated "
        "correct, so the flags pointed to findings worth a second look. The flags also marked about half of the "
        "findings rated correct, and automatic editing gave little benefit. The evaluation does not show improved "
        "radiologist accuracy, efficiency or clinical outcomes.")

    d.h("4.6 Additional analyses", 2)
    d.bullets([
        "**Prior image for the checker:** giving CheXagent both images produced no clear improvement over the "
        "current image alone (+0.005, -0.002 to +0.012); averaging separate prior and current readings was "
        "slightly worse (-0.014, -0.026 to -0.002).",
        "**Conditions reports omit:** both MedGemma versions rarely mentioned emphysema, nodules, fibrosis or "
        "pleural thickening.",
        "**Box failures:** MAIRA-2 placed boxes on the wrong side or returned none; CheXagent's heart boxes "
        "often covered only the lower cardiac silhouette; NIH gives one box per finding even when bilateral, "
        "penalizing checkers that box both sides.",
    ])


    # ---------------- discussion
    d.h("5. Discussion", 1)
    d.p("**Principal findings.** Across the four steps of the framework, fine-tuning made MedGemma write "
        "comparison-style reports (Step 1); naming a side largely determined where two checkers localized findings, "
        "while claim-blinded CheXagent evidence discriminated sides and conditions (Step 2); supporting evidence "
        "mostly met its criterion but refuting evidence rarely did (Step 3); and in an exploratory review, flags "
        "pointed radiologists toward findings that were more often incorrect, at the cost of also flagging many "
        "correct findings (Step 4).")

    d.p("**Longitudinal report generation (RQ1).** Fine-tuning on comparison reports changed what MedGemma writes: "
        "on a dataset not used in its fine-tuning, almost all of its reports used comparison language, and they "
        "identified labeled conditions better than the base model's. This is not the same as describing change "
        "correctly. NIH labels cannot test change statements, and in the exploratory radiologist evaluation 77% of "
        "change descriptions were rated correct while the two readers agreed poorly on change (κ 0.13). A held-out "
        "MIMIC-CXR evaluation against radiologists' comparison reports, and a comparison with the base model run in "
        "bf16 with the same inputs, would isolate the effect of fine-tuning.")

    d.p("**Claim-blinded evidence collection (RQ2).** Naming a side in the localization prompt largely determined "
        "the side both checkers returned. A validator that passes the asserted side to its grounding tool can "
        "therefore receive a box that restates the assertion, so claim-conditioned grounding is weak corroboration "
        "of that assertion. We measured this for laterality in two models and do not claim it for every kind of "
        "assertion or every model. Without the side, CheXagent's localization discriminated the reference side from "
        "the opposite side, and its presence scores discriminated conditions better than MAIRA-2's on three "
        "datasets. Claim-blinding removes one direct route by which the claim can shape the evidence, but it does "
        "not make the evidence correct, and the generator and checker may still share errors from overlapping "
        "training data. For finding presence, adding CheXagent's evidence to MedGemma's findings raised "
        "discrimination substantially, but CheXagent alone did as well as the combination, so gains from combining "
        "models should be judged against the strongest single model, not only against the generator.")

    d.p("**Relation to the original EDV.** Our laterality experiment tested grounding models, not the "
        "multimodal model that performs EDV, so it does not show that EDV restates claims. It does show that "
        "MAIRA-2, one of the tools CXRAgent can call, localized a stated opposite side in 99% of cases, and that "
        "its side-free side evidence was inconclusive. Whether EDV's validator similarly follows sides stated "
        "in the tool output is untested. The two approaches also express evidence differently. EDV's High, "
        "Medium and Low labels can be evaluated, for example by the proportion of correct statements in each "
        "level, but they carry no numerical probability or likelihood ratio without an additional mapping. Our "
        "evidence is stated on a quantitative scale with predefined thresholds. CXRAgent's gains were measured "
        "on different tasks and metrics, so the results are not directly comparable. A head-to-head comparison "
        "of statement-given and claim-blinded validation inside one agent would be informative.")
    d.p("**Relation to dedicated fact-checking models.** A model trained on perturbed findings, as in "
        "Mahmood et al., is a different design from the general-purpose checkers we studied. Our results do "
        "not show whether it follows a stated location or polarity; testing it with the same true and false "
        "statements would be informative.")
    d.p("**Calibrated evidence assessment (RQ3).** An indeterminate category is needed because most scores carry "
        "too little evidence either way: on NIH test images, 37% to 99% of images per condition fell between the "
        "cut-offs. A lack of supporting evidence is therefore not evidence that a finding is absent; only a refuting "
        "state speaks against a finding, and that state was rarely established.")

    d.p("In the models and datasets we studied, "
        "CheXagent's supporting evidence held up on held-out NIH images for five of six conditions and on "
        "VinDr-CXR for the three evaluable conditions. Refuting evidence did not reach its target on NIH images "
        "under the original or the amended rule, and it was established only on VinDr-CXR, for cardiomegaly and "
        "pleural effusion. Part of the reason is statistical: refuting is assigned to images with very low "
        "scores, where few positives fall, so its upper bound depends on one or two misclassified positives. With "
        "10 to 93 NIH positives per condition, a single refuted positive kept the upper bound above 0.2. The "
        "VinDr evaluation had more positives for cardiomegaly and effusion, radiologist labels and possible "
        "training overlap, and any of these may explain the difference. These results describe this engine, "
        "CheXagent and these datasets; they do not show how refuting evidence behaves for other checkers. In the "
        "review tool, a Not agree flag does not require a refuting state, and no reviewed finding reached one.")
    d.p("**Radiologist evaluation and clinical implications (RQ4).** In the exploratory evaluation, findings "
        "CheXagent did not support were rated incorrect about twice as often as supported findings (37% vs 17%), and "
        "screening added findings that the radiologists mostly rated correct. The flag also marked 46 of the 96 "
        "findings rated correct, which would add review work. These results come from selected cases, readers who "
        "saw the reference report, and analyses chosen after the scores were seen. They suggest where review effort "
        "could be directed but do not show that the framework improves radiologist accuracy, efficiency or "
        "outcomes, and the framework is not clinically validated.")

    d.p("**The editing rule should not edit reports automatically.** Of the 81 changes the rule made to base "
        "MedGemma reports, all were additions of pleural effusion or cardiomegaly, and 59 (73%) disagreed with "
        "the NIH reference labels. In a reading workflow, about three of every four automatic additions would "
        "have inserted a finding the reference labels do not support. These are disagreements with "
        "text-mined labels, not radiologist-adjudicated errors, and some may be label errors. Even so, the "
        "small gain in balanced accuracy (+0.015) hides a low precision for the changes themselves. The safer "
        "use of claim-blinded evidence is to flag findings for the reader rather than to change the report.")
    d.p("**Limitations.**")
    d.bullets([
        "*Training exposure.* NIH ChestX-ray14, VinDr-CXR and MIMIC-CXR are among CheXagent's documented source "
        "datasets, and Open-i was held out (Table 4). Our VinDr images come from VinDr-CXR's official training "
        "split, so image-level overlap is suspected but not confirmed. Of our NIH images, 89.9% are in NIH's official training/validation list; whether CheXagent-2-3b was trained on them is not documented. For MIMIC-CXR, image-level overlap is unknown. "
        "MAIRA-2's image encoder used all NIH images. We do not infer overlap from AUC. Indiana, excluded from "
        "both checkers' training, gave the same direction of result. The documentation describes the CheXagent "
        "paper's model; that the CheXagent-2-3b checkpoint matches it is assumed. The fine-tuned MedGemma was "
        "trained on MIMIC-CXR; its separation from the 46 MIMIC-CXR review pairs awaits confirmation.",
        "*Correlated errors.* MedGemma, CheXagent and MAIRA-2 were trained on overlapping public data. "
        "Claim-blinded collection keeps the report out of CheXagent's input, but it does not make the models' "
        "errors independent; correlated errors would make CheXagent less likely to flag the findings MedGemma "
        "gets wrong. We did not measure this correlation.",
        "*Label quality.* NIH labels are text-mined; VinDr and Indiana labels are better but imperfect.",
        "*Coarse report scores and the reader.* Three-valued report scores create many ties, which limits how "
        "finely they rank images, though they can still reach AUC 1.0. Reader errors would also lower the "
        "report-only AUCs and could change how much the report adds in fusion.",
        "*Scoring MAIRA-2.* The pre-specified score was the best of four tested, but understated MAIRA-2 for "
        "effusion.",
        "*Box conventions.* Recall depends on how radiologists drew boxes, which favored MAIRA-2's whole-heart "
        "boxes.",
        "The report reader has not yet been validated against manual review. Requiring a quote makes the reader "
        "cite text that exists, but a real quote can still be misread (a negated, hedged or prior-only finding "
        "read as present), and stated findings can be missed. A blinded manual review of 90 reports (1,170 "
        "decisions), measuring presence, negation, uncertainty and temporal errors, has been specified before "
        "annotation (Supplementary S9) and is pending.",
        "Base and trained MedGemma differ in quantization, runtime and input format.",
        "The trained MedGemma ran without the prior report and indication it was trained with, and on NIH "
        "rather than MIMIC-CXR images.",
        "Grounding was evaluated with the condition known to be present.",
        "Several conditions had few positives.",
        "Settings (b) and (c) reuse (a)'s images and checker readings.",
        "The radiologist evaluation was exploratory: cases were selected, readers saw the reference report and "
        "model outputs, analyses were chosen after the scores were seen, and agreement on change was low.",
        "The 20 NIH radiologist-review pairs are part of the 499 pairs used in E4.",
        "NIH REFUTING results for Evidence Engine v1.0 are test-informed; the only independent evaluation of the "
        "amended rule (VinDr-CXR) covers two conditions and may be affected by training overlap.",
        "The pre-specified bootstrap intervals for engine likelihood ratios were degenerate or unreliable in "
        "sparse states; the score intervals that replace them were chosen after the results were known.",
        "No prospective reader study of drafts reviewed with and without flags was performed.",
    ])
    d.p("**Future work.** Future studies could examine whether a stated "
        "assertion changes CheXagent's presence evidence, and how well blinded and assertion-given evidence "
        "separate true from false statements; image-ablation controls; more checkers and datasets for "
        "laterality; and an EDV-style validator given true or false statements. With a radiologist co-author: "
        "manual validation of the report reader and a reader study of drafts reviewed with and without "
        "evidence flags. Comparing the checkers' own free-text reports, read by the same reader (pre-specified "
        "and in progress), would test MAIRA-2 in its native output. For the fine-tuned MedGemma, two experiments "
        "are planned: base MedGemma in bf16 with the identical input format on the same NIH pairs, which removes "
        "the quantization and format confounds; and interval-change accuracy against radiologists' comparison "
        "reports on a held-out MIMIC-CXR set, which needs the images and confirmation that the set was not used "
        "for checkpoint selection. Fusion or editing rules that "
        "add value beyond the checker alone remain to be designed.")

    d.h("6. Conclusion", 1)
    d.p("This study evaluated a multi-model framework for longitudinal chest radiograph report generation and "
        "claim-blinded verification. Fine-tuned MedGemma generated reports that more often described comparisons with "
        "prior examinations and identified conditions better than the evaluated base model, although the accuracy of "
        "its interval-change descriptions requires further validation.")
    d.p("Controlled localization experiments showed that supplying laterality strongly influenced the evidence "
        "returned by two chest radiograph vision-language models, even when the specified side was incorrect. "
        "Collecting evidence without stated laterality allowed CheXagent to discriminate the reference side from the "
        "opposite side.")
    d.p("Condition-specific calibration provided strong supporting evidence for several findings, but reliable "
        "refuting evidence was more limited. Adding CheXagent evidence improved condition identification over "
        "generated findings alone but did not improve discrimination beyond CheXagent itself.")
    d.p("Exploratory radiologist assessments suggested that claim-blinded verification and independent screening may "
        "help identify potentially incorrect or missing findings for further review. Automatic report editing "
        "produced limited benefit, and clinical utility was not established.")
    d.p("These findings support further study of claim-blinded evidence assessment as a component of longitudinal "
        "chest radiograph reporting systems. Further research is needed to establish generalizability, "
        "interval-change accuracy and clinical utility.")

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

    d.h("S5. MAIRA-2 scoring robustness (exploratory)", 2)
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

    d.h("S8. Evidence Engine v1.0 cut-offs (p_present)", 2)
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
    out = ROOT / "logs" / f"manuscript_v17_{STAMP}.docx"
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
