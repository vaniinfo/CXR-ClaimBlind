"""Journal-oriented manuscript, co-author review version (v3, 2026-12-07): narrative style of CXR Draft V1, facts from revision 18 (build_manuscript_v18.py, unchanged). Revision 18 notes: final editorial and language review (plain American English, main text shortened, implementation details moved to the supplement, Figure 1 with drawn illustrations). Earlier revision 17 notes: reorganized around the four-step framework (RQ1-RQ4), original title restored, new Figure 1. Earlier revision 16 notes: Montefiore removed, VinDr examples replaced by a schematic,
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
FIGV = FIG / f"manuscript_journal_v3_{STAMP}"   # new figures for this revision only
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



# ------------------------------------------------------------------ journal version: helpers and new figures
import re  # noqa: E402

RESD = HERE / "results"


class Num(int):
    """Table/figure counter that prints with a prefix ("S1") in the supplement."""
    def __new__(cls, v, prefix=""):
        o = int.__new__(cls, v)
        o.prefix = prefix
        return o

    def __add__(self, k):
        return Num(int(self) + k, self.prefix)

    def __format__(self, spec):
        return f"{self.prefix}{int(self)}"

    __str__ = __format__


class JDoc(Doc):
    def supplement(self):
        self.n_tab = Num(0, "S")
        self.n_fig = Num(0, "S")


def wilson_ci(k, n, z=1.96):
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / den
    return 100 * p, 100 * (c - h), 100 * (c + h)


# Radiologist counts shown in Figure 6 (rating events). Each value is checked against
# results/radiologist_agreement_recalc_*.md and the reviewers' workbook by manuscript_journal_traceability.py.
FIGDATA = {
    "flags": {"Both readers": ((10, 60), (27, 73)), "Reader A": ((6, 38), (15, 41)), "Reader B": ((4, 22), (12, 32))},
    "flag_split": {"Rated incorrect": (27, 37), "Rated correct": (46, 96)},
    "additional": {"Reader A": (28, 41), "Reader B": (12, 13)},
}
BLUE_J, GRAY_J, RED_J = "#2a78d6", "#9a9da4", "#c4513f"


def _style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.tick_params(labelsize=8)


def results_rq1_rq2a(path):
    """Figure 4: (A) comparison language, (B) mean AUC. Values are read from the result files."""
    tr = (RESD / "edv_trained.md").read_text(encoding="utf-8")
    ra = (RESD / "review_analyses.md").read_text(encoding="utf-8")
    ra3 = ra[ra.index("### Experiment 3"):]
    ra3 = ra3[:ra3.index("\n## ")]

    def get_tr(name):
        m = re.search(r"\| " + re.escape(name) + r" \| ([\d.]+) \[([\d.]+)-([\d.]+)\]", tr)
        return tuple(float(x) for x in m.groups())

    def get_ra(name):
        m = re.search(r"\| " + re.escape(name) + r" \| ([\d.]+) \| ([\d.]+)-([\d.]+) \|", ra3)
        return tuple(float(x) for x in m.groups())

    rows = [("Fine-tuned MedGemma report", get_tr("Trained MedGemma alone"), True),
            ("Fine-tuned report + MAIRA-2", get_tr("Trained + MAIRA-2-L"), True),
            ("Fine-tuned report + CheXagent", get_tr("Trained + CheXagent A"), True),
            ("CheXagent alone", get_ra("CheXagent alone"), False),
            ("MAIRA-2 alone", get_ra("MAIRA-2 alone"), False),
            ("Base MedGemma report", get_tr("Base MedGemma-L alone"), False),
            ("Base report + CheXagent", get_tr("Base MedGemma-L + CheXagent A"), False)]
    m = re.search(r"Trained MedGemma: (\d+) of 499", tr)
    b = re.search(r"Base MedGemma \(longitudinal run\): (\d+) of 499", tr)
    comp = [("Base MedGemma", int(b.group(1))), ("Fine-tuned MedGemma", int(m.group(1)))]
    assert [c[1] for c in comp] == [3, 487]

    fig = plt.figure(figsize=(8.6, 5.6))
    gs = fig.add_gridspec(2, 1, height_ratios=[1, 2.7], hspace=0.45)
    ax = fig.add_subplot(gs[0])
    for i, (lab, k) in enumerate(comp):
        p, lo, hi = wilson_ci(k, 499)
        ax.barh(i, p, color=BLUE_J if i else GRAY_J, height=0.55)
        ax.errorbar(p, i, xerr=[[p - lo], [hi - p]], fmt="none", ecolor=INK, capsize=3, lw=1)
        ax.text(min(hi, 100) + 1.5, i, f"{p:.1f}% ({k}/499)", va="center", fontsize=8.5)
    ax.set_yticks([0, 1], [c[0] for c in comp])
    ax.set_xlim(0, 118)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xlabel("Reports using comparison language (%)", fontsize=8.5)
    ax.set_title("A. Reports that use comparison language", loc="left", fontsize=10, fontweight="bold")
    _style(ax)
    ax = fig.add_subplot(gs[1])
    n = len(rows)
    for i, (lab, (v, lo, hi), planned) in enumerate(rows):
        y = n - 1 - i
        col = BLUE_J if planned else GRAY_J
        ax.errorbar(v, y, xerr=[[v - lo], [hi - v]], fmt="o", color=col, ecolor=col, capsize=3, ms=6, lw=1.4)
        ax.text(0.935, y, f"{v:.3f} ({lo:.3f}, {hi:.3f})", va="center", fontsize=8)
    ax.axhline(n - 3.5, color="#d5d7db", lw=0.8)
    ax.set_yticks(range(n), [r[0] for r in rows][::-1])
    ax.set_xlim(0.5, 1.03)
    ax.set_xticks([0.5, 0.6, 0.7, 0.8, 0.9])
    ax.set_xlabel("Mean AUC (0.5 = chance)", fontsize=8.5)
    ax.set_title("B. Mean AUC for identifying conditions", loc="left", fontsize=10, fontweight="bold")
    ax.plot([], [], "o", color=BLUE_J, label="Prespecified comparison")
    ax.plot([], [], "o", color=GRAY_J, label="Exploratory")
    ax.legend(fontsize=7.5, frameon=True, edgecolor="#dddddd", loc="upper right", bbox_to_anchor=(0.76, 1.0), ncol=1)
    ax.grid(axis="x", color="#eeeeee", lw=0.6)
    _style(ax)
    fig.savefig(path, dpi=300, bbox_inches="tight")
    fig.savefig(Path(path).with_suffix(".pdf"), bbox_inches="tight")
    plt.close(fig)


def laterality_results(path):
    """Figure 5: opposite-side boxes and side-free LR+, read from results/vindr_grounding_amendment.md."""
    txt = (RESD / "vindr_grounding_amendment.md").read_text(encoding="utf-8")
    pat = (r"\| pooled \| 153 \| (\d+)% / (\d+)% \| ([\d.]+) \(([\d.]+)-([\d.]+)\) \| (\d+)% / (\d+)% \|[^|]*\|[^|]*\| "
           r"(\d+) / (\d+), [^|]*\| (\d+)/153 = (\d+)%")
    data = {}
    for name in ("CheXagent", "MAIRA-2"):
        sec = txt[txt.index("## " + name):]
        g = re.search(pat, sec).groups()
        b, c, wrong = int(g[7]), int(g[8]), int(g[9])
        free = wrong - b + c                        # side-free opposite-side count, from the paired McNemar table
        assert round(100 * free / 153) == int(g[1]) and round(100 * wrong / 153) == int(g[10])
        data[name] = dict(free=free, wrong=wrong, lr=(float(g[2]), float(g[3]), float(g[4])))
    fig, axs = plt.subplots(1, 2, figsize=(8.6, 3.3), gridspec_kw=dict(width_ratios=[1.25, 1], wspace=0.55))
    ax = axs[0]
    yt, yl = [], []
    for j, name in enumerate(("CheXagent", "MAIRA-2")):
        for k, (key, lab, col) in enumerate((("free", "No side named", BLUE_J), ("wrong", "Wrong side named", RED_J))):
            y = 3 * (1 - j) + (1 - k) * 0.9
            cnt = data[name][key]
            p, lo, hi = wilson_ci(cnt, 153)
            ax.barh(y, p, color=col, height=0.75, label=lab if j == 0 else None)
            ax.errorbar(p, y, xerr=[[p - lo], [hi - p]], fmt="none", ecolor=INK, capsize=2.5, lw=1)
            ax.text(min(hi, 100) + 2, y, f"{p:.0f}% ({cnt}/153)", va="center", fontsize=7.8)
        yt.append(3 * (1 - j) + 0.45)
        yl.append(name)
    ax.set_yticks(yt, yl)
    ax.set_xlim(0, 130)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xlabel("Findings with a box on the opposite side (%)", fontsize=8.5)
    ax.set_title("A. Boxes on the opposite side", loc="left", fontsize=10, fontweight="bold")
    ax.legend(fontsize=7.5, frameon=False, loc="upper center", bbox_to_anchor=(0.45, -0.2), ncol=2)
    _style(ax)
    ax = axs[1]
    for j, name in enumerate(("CheXagent", "MAIRA-2")):
        v, lo, hi = data[name]["lr"]
        ax.errorbar(v, 1 - j, xerr=[[v - lo], [hi - v]], fmt="o", color=BLUE_J, capsize=3, ms=6, lw=1.4)
        ax.text(hi * 1.12, 1 - j, f"{v:.2f} ({lo:.2f}, {hi:.2f})", va="center", fontsize=7.8)
    ax.axvline(1, color=MUTED, ls="--", lw=1)
    ax.set_xscale("log")
    ax.set_xlim(0.5, 60)
    ax.set_xticks([0.5, 1, 2, 5, 10, 20], ["0.5", "1", "2", "5", "10", "20"])
    ax.set_yticks([1, 0], ["CheXagent", "MAIRA-2"])
    ax.set_ylim(-0.6, 1.6)
    ax.set_xlabel("Likelihood ratio (log scale; 1 = no information)", fontsize=8.5)
    ax.set_title("B. Correct side with no side named", loc="left", fontsize=10, fontweight="bold")
    _style(ax)
    fig.savefig(path, dpi=300, bbox_inches="tight")
    fig.savefig(Path(path).with_suffix(".pdf"), bbox_inches="tight")
    plt.close(fig)


def radiologist_results(path):
    """Figure 6: exploratory radiologist evaluation (counts in FIGDATA)."""
    fig, axs = plt.subplots(1, 3, figsize=(10.5, 3.5), gridspec_kw=dict(width_ratios=[1.3, 1.25, 0.9], wspace=0.6))
    ax = axs[0]
    groups = list(FIGDATA["flags"])
    for i, g in enumerate(groups):
        for k, ((cnt, n), lab, col) in enumerate(zip(FIGDATA["flags"][g], ("Agree", "Not agree"), (BLUE_J, RED_J))):
            x = i + (k - 0.5) * 0.36
            p, lo, hi = wilson_ci(cnt, n)
            ax.bar(x, p, width=0.34, color=col, label=lab if i == 0 else None)
            ax.errorbar(x, p, yerr=[[p - lo], [hi - p]], fmt="none", ecolor=INK, capsize=2.5, lw=1)
            ax.text(x, 1.5, f"{cnt}/{n}", ha="center", va="bottom", rotation=90, fontsize=7, color="white", fontweight="bold")
    ax.set_xticks(range(len(groups)), groups, fontsize=8)
    ax.set_ylim(0, 75)
    ax.set_ylabel("Findings rated incorrect (%)", fontsize=8.5)
    ax.set_title("A. Rated incorrect, by flag", loc="left", fontsize=10, fontweight="bold")
    ax.legend(fontsize=7.5, frameon=False, loc="upper left")
    _style(ax)
    ax = axs[1]
    for i, (lab, (k, n)) in enumerate(FIGDATA["flag_split"].items()):
        y = 1 - i
        p = 100 * k / n
        ax.barh(y, p, color=RED_J, height=0.55, label="Not agree" if i == 0 else None)
        ax.barh(y, 100 - p, left=p, color=BLUE_J, height=0.55, label="Agree" if i == 0 else None)
        ax.text(p / 2, y, f"{k}/{n}", ha="center", va="center", fontsize=7.8, color="white", fontweight="bold")
        ax.text(p + (100 - p) / 2, y, f"{n - k}/{n}", ha="center", va="center", fontsize=7.8, color="white",
                fontweight="bold")
    ax.set_yticks([1, 0], [f"{lab}\n(n = {n})" for lab, (k, n) in FIGDATA["flag_split"].items()], fontsize=8)
    ax.set_xlim(0, 100)
    ax.set_xlabel("Share of findings (%)", fontsize=8.5)
    ax.set_title("B. Flags among rated findings", loc="left", fontsize=10, fontweight="bold")
    ax.legend(fontsize=7.5, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2)
    _style(ax)
    ax = axs[2]
    for i, (lab, (k, n)) in enumerate(FIGDATA["additional"].items()):
        p, lo, hi = wilson_ci(k, n)
        ax.bar(i, p, width=0.55, color=BLUE_J)
        ax.errorbar(i, p, yerr=[[p - lo], [hi - p]], fmt="none", ecolor=INK, capsize=2.5, lw=1)
        ax.text(i, 3, f"{k}/{n}", ha="center", fontsize=7.8, color="white", fontweight="bold")
    ax.set_xticks([0, 1], list(FIGDATA["additional"]), fontsize=8)
    ax.set_ylim(0, 105)
    ax.set_ylabel("Rated correct (%)", fontsize=8.5)
    ax.set_title("C. Screening additions", loc="left", fontsize=10, fontweight="bold")
    _style(ax)
    fig.savefig(path, dpi=300, bbox_inches="tight")
    fig.savefig(Path(path).with_suffix(".pdf"), bbox_inches="tight")
    plt.close(fig)


MAIN_REFS = ['[MAIRA-2] Bannur S, Bouzid K, Castro DC, et al. MAIRA-2: Grounded radiology report generation. arXiv:2406.04449v2 [preprint]; 2024. Model card: https://huggingface.co/microsoft/maira-2; image encoder: https://huggingface.co/microsoft/rad-dino-maira-2', '[MedGemma] Sellergren A, Kazemzadeh S, Mahvar F, et al. An open vision-language model for diverse medical applications. Nat Med 2026;32(10):3695-3704. doi:10.1038/s41591-026-04626-w (preprint: MedGemma technical report, arXiv:2507.05201).', '[CheXagent] Chen Z, Varma M, Xu J, et al. A vision-language foundation model to enhance efficiency of chest X-ray interpretation. arXiv:2401.12208v2 [preprint]; 2024 (v1 titled "CheXagent: Towards a foundation model for chest X-ray interpretation").', '[Longitudinal-MIMIC] Zhu Q, Mathai TS, Mukherjee P, Peng Y, Summers RM, Lu Z. Utilizing longitudinal chest X-rays and reports to pre-fill radiology reports. In: MICCAI 2023. Lecture Notes in Computer Science, vol 14224. Springer; 2023:189-198. doi:10.1007/978-3-031-43904-9_19', "[Dalla Serra 2023] Dalla Serra F, Wang C, Deligianni F, Dalton J, O'Neil A. Controllable chest X-ray report generation from longitudinal representations. Findings of EMNLP 2023:4891-4904. doi:10.18653/v1/2023.findings-emnlp.325", '[Banerjee DPO] Banerjee O, Zhou HY, Wu K, Adithan S, Kwak S, Rajpurkar P. Direct preference optimization for suppressing hallucinated prior exams in radiology report generation. Proceedings of the 9th Machine Learning for Healthcare Conference. PMLR 2024;252. arXiv:2406.06496', '[Kathait 2024] Kathait AS, Garza-Frias E, Sikka T, et al. Assessing laterality errors in radiology: comparing generative artificial intelligence and natural language processing. J Am Coll Radiol 2024;21(10):1575-1582. doi:10.1016/j.jacr.2024.06.014', '[Mahmood 2025] Mahmood R, Machado-Reyes D, Wu J, et al. Phrase-grounded fact-checking for automatically generated chest X-ray reports. In: MICCAI 2025. Lecture Notes in Computer Science, vol 15966. Springer; 2025:441-452. doi:10.1007/978-3-032-04981-0_42. arXiv:2509.21356', '[CXRAgent] Lou J, Yang Y, Yu Z, Fu Z, Han W, Huang Q, Yu J. CXRAgent: Director-orchestrated multi-stage reasoning for chest X-ray interpretation. arXiv:2510.21324v2 [preprint]; 2026 (v1 24 Oct 2025). Code: https://github.com/laojiahuo2003/CXRAgent, commit 0514b4897fd0 (14 Jul 2026). The EDV description here follows v2 and that commit.', '[CoEV] Zhou N, Zou K, Liu M, et al. Hallucination detection and correction in medical VLMs via counter-evidence verification. In: MICCAI 2026. Lecture Notes in Computer Science, vol 16878. Springer; 2026:184-194. doi:10.1007/978-3-032-38059-3_18. arXiv:2606.18609', '[Zou 2026] Zou K, Zhou N, Yang T, et al. Visually irrelevant hallucinations in medical vision-language models. arXiv:2610.38389 [preprint]; 2026.', '[Verification Mirage] Jin R, Zhao B, Kang M, et al. Verification mirage: Mapping and repairing the reliability boundary of self-verification in medical VQA. arXiv:2605.10850v2 [preprint]; 2026.', '[Deference] Roy R, Rashid MS, Mia MR. Source-dependent deference in medical imaging agents under falsified findings: A pilot audit. arXiv:2608.29800 [preprint]; 2026.', '[Other Left] Wolf D, Hillenhagen H, Taskin B, et al. Your other left! Vision-language models fail to identify relative positions in medical images. In: MICCAI 2025. Lecture Notes in Computer Science, vol 15964. Springer; 2025:691-701. doi:10.1007/978-3-032-04971-1_65. arXiv:2508.00549', '[RadAgents] Zhang K, Barrett CD, Kim J, Sun L, Taghavi T, Kenthapadi K. RadAgents: Multimodal agentic reasoning for chest X-ray interpretation with radiologist-like workflows. Proc Mach Learn Res (MIDL) 2026;315:3496-3519. arXiv:2509.20490', '[Gao 2024] Gao Y, Myers S, Chen S, et al. Uncertainty estimation in diagnosis generation from large language models: next-word probability is not pre-test probability. JAMIA Open 2025;8(1):ooae154. doi:10.1093/jamiaopen/ooae154', '[CONRep] Elyassirad D, Gheiji B, Vatanparast M, et al. CONRep: Uncertainty-aware vision-language report drafting using conformal prediction. J Imaging Inform Med 2026 (online first). doi:10.1007/s10278-026-02179-5. arXiv:2602.03910', '[MIMIC-CXR] Johnson AEW, Pollard TJ, Berkowitz SJ, et al. MIMIC-CXR, a de-identified publicly available database of chest radiographs with free-text reports. Sci Data 2019;6(1):317. doi:10.1038/s41597-019-0322-0', '[NIH] Wang X, Peng Y, Lu L, Lu Z, Bagheri M, Summers RM. ChestX-ray8: Hospital-scale chest X-ray database and benchmarks on weakly-supervised classification and localization of common thorax diseases. Proc IEEE Conf Comput Vis Pattern Recognit (CVPR) 2017:3462-3471. doi:10.1109/CVPR.2017.369. Extended version with the 14-label release: arXiv:1705.02315v5.', '[Open-i] Demner-Fushman D, Kohli MD, Rosenman MB, et al. Preparing a collection of radiology examinations for distribution and retrieval. J Am Med Inform Assoc 2016;23(2):304-310. doi:10.1093/jamia/ocv080', "[VinDr] Nguyen HQ, Lam K, Le LT, et al. VinDr-CXR: An open dataset of chest X-rays with radiologist's annotations. Sci Data 2022;9(1):429. doi:10.1038/s41597-022-01498-w", '[MedGemma 1.5] Sellergren A, Gao C, Mahvar F, et al. MedGemma 1.5 technical report. arXiv:2604.05081v2 [preprint]; 2026. Model card: https://huggingface.co/google/medgemma-1.5-4b-it', '[LoRA] Hu EJ, Shen Y, Wallis P, et al. LoRA: Low-rank adaptation of large language models. International Conference on Learning Representations (ICLR); 2022. arXiv:2106.09685', '[GRPO] Shao Z, Wang P, Zhu Q, et al. DeepSeekMath: Pushing the limits of mathematical reasoning in open language models. arXiv:2402.03300v3 [preprint]; 2024.', '[RadGraph-XL] Delbrouck JB, Chambon P, Chen Z, et al. RadGraph-XL: A large-scale expert-annotated dataset for entity and relation extraction from radiology reports. Findings of ACL 2024:12902-12915. doi:10.18653/v1/2024.findings-acl.765', '[CheXagent-2-3b] Stanford AIMI. CheXagent-2-3b [model card]. Hugging Face; https://huggingface.co/StanfordAIMI/CheXagent-2-3b (snapshot 8f19b53a used here). No checkpoint-specific technical report; the card cites [CheXagent].', '[MedRAX] Fallahpour A, Ma J, Munim A, Lyu H, Wang B. MedRAX: Medical reasoning agent for chest X-ray. Proceedings of the 42nd International Conference on Machine Learning (ICML). PMLR 2025;267:15661-15676. arXiv:2502.02673. https://github.com/bowang-lab/MedRAX', '[Platt 1999] Platt JC. Probabilistic outputs for support vector machines and comparisons to regularized likelihood methods. In: Smola AJ, Bartlett P, Schölkopf B, Schuurmans D, eds. Advances in Large Margin Classifiers. MIT Press; 1999:61-74. doi:10.7551/mitpress/1113.003.0008', '[Diagnostic LR] Deeks JJ, Altman DG. Diagnostic tests 4: likelihood ratios. BMJ 2004;329(7458):168-169. doi:10.1136/bmj.329.7458.168', '[Davison-Hinkley] Davison AC, Hinkley DV. Bootstrap methods and their application. Cambridge University Press; 1997. doi:10.1017/CBO9780511802843', '[Wilson 1927] Wilson EB. Probable inference, the law of succession, and statistical inference. J Am Stat Assoc 1927;22(158):209-212. doi:10.1080/01621459.1927.10502953', '[Newcombe 1998] Newcombe RG. Interval estimation for the difference between independent proportions: comparison of eleven methods. Stat Med 1998;17(8):873-890. doi:10.1002/(SICI)1097-0258(19980430)17:8<873::AID-SIM779>3.0.CO;2-I', '[Cohen 1968] Cohen J. Weighted kappa: nominal scale agreement with provision for scaled disagreement or partial credit. Psychol Bull 1968;70(4):213-220. doi:10.1037/h0026256', '[Koopman 1984] Koopman PAR. Confidence intervals for the ratio of two binomial proportions. Biometrics 1984;40(2):513-517. doi:10.2307/2531405', '[Fagerland 2015] Fagerland MW, Lydersen S, Laake P. Recommended confidence intervals for two independent binomial proportions. Stat Methods Med Res 2015;24(2):224-254. doi:10.1177/0962280211415469']
SUPP_REFS = ['[RAD-DINO] Pérez-García F, Sharma H, Bond-Taylor S, et al. Exploring scalable medical image encoders beyond text supervision. Nat Mach Intell 2025;7(1):119-130. doi:10.1038/s42256-024-00965-w', '[pointing game] Zhang J, Lin Z, Brandt J, Shen X, Sclaroff S. Top-down neural attention by excitation backprop. In: Computer Vision - ECCV 2016. Springer; 2016:543-559. doi:10.1007/978-3-319-46493-0_33', '[CheXbert] Smit A, Jain S, Rajpurkar P, Pareek A, Ng A, Lungren M. Combining automatic labelers and expert annotations for accurate radiology report labeling using BERT. Proc EMNLP 2020:1500-1519. doi:10.18653/v1/2020.emnlp-main.117', '[RadGraph] Jain S, Agrawal A, Saporta A, et al. RadGraph: Extracting clinical entities and relations from radiology reports. NeurIPS Datasets and Benchmarks Track (Round 1), 2021. arXiv:2106.14463', '[GREEN] Ostmeier S, Xu J, Chen Z, et al. GREEN: Generative radiology report evaluation and error notation. Findings of EMNLP 2024:374-390. doi:10.18653/v1/2024.findings-emnlp.21', '[sycophancy] Sharma M, Tong M, Korbak T, et al. Towards understanding sycophancy in language models. International Conference on Learning Representations (ICLR); 2024. arXiv:2310.13548', '[Mahmood 2024] Mahmood R, Wong KCL, Reyes DM, et al. Anatomically-grounded fact checking of automated chest X-ray reports. arXiv:2412.02177 [preprint]; 2024.', '[UniVRSE] Liao Z, Hu S, Zou K, et al. UniVRSE: Unified vision-conditioned response semantic entropy for hallucination detection in medical vision-language models. arXiv:2503.20504 [preprint]; 2025.', '[ReXTrust] Hardy R, Kim SE, Ro DH, Rajpurkar P. ReXTrust: A model for fine-grained hallucination detection in AI-generated radiology reports. Proc Mach Learn Res 2025;281:173-182. arXiv:2412.15264', '[FactCheXcker] Heiman A, Zhang X, Chen E, Kim SE, Rajpurkar P. FactCheXcker: Mitigating measurement hallucinations in chest X-ray report generation models. Proc IEEE/CVF CVPR 2025:30787-30796. arXiv:2411.18672', '[CorBenchX] Zou J, Li Q, Lian C, et al. CorBenchX: Large-scale chest X-ray error dataset and vision-language model benchmark for report error correction. arXiv:2505.12057 [preprint]; 2025.', '[EchoBench] Yuan B, Zhou Y, Wang Y, et al. EchoBench: Benchmarking sycophancy in medical large vision-language models. arXiv:2509.20146 [preprint]; 2025.', '[HEAL-MedVQA] Nguyen D, Ho MK, Ta H, et al. Localizing before answering: A benchmark for grounded medical visual question answering. Proc IJCAI-25 2025:7670-7678. doi:10.24963/ijcai.2025/853. arXiv:2505.00744', '[C-REC] Yu Z, Li R. Revisiting counterfactual problems in referring expression comprehension. Proc IEEE/CVF CVPR 2024:13438-13448. doi:10.1109/CVPR52733.2024.01276', '[AnatomiX] Hashmi AUR, Saeed N, Lippert C. AnatomiX, an anatomy-aware grounded multimodal large language model for chest X-ray interpretation. arXiv:2601.03191 [preprint]; 2026 (CVPR 2026 Findings).', '[CoVe] Dhuliawala S, Komeili M, Xu J, et al. Chain-of-verification reduces hallucination in large language models. Findings of ACL 2024:3563-3578. doi:10.18653/v1/2024.findings-acl.212. arXiv:2309.11495', '[Calibrated triage] Khanmohammadi R, Thind K, Ghassemi MM. Calibrated triage, not autonomy: Confidence estimation for medical vision-language models. arXiv:2606.15910v2 [preprint]; 2026.', '[RadVLM] Deperrois N, Matsuo H, Ruipérez-Campillo S, et al. RadVLM: A multitask conversational vision-language model for radiology. Sci Rep 2026;16(1):31103. doi:10.1038/s41598-026-66181-1', '[CheXOne] Zhang Y, Wang C, Gao Y, et al. A reasoning-enabled vision-language foundation model for chest X-ray interpretation. arXiv:2604.00493 [preprint]; 2026.', '[EditGRPO] Zhang K, Malon C, Sun L, Min MR. EditGRPO: Reinforcement learning with post-rollout edits for clinically accurate chest X-ray report generation. Proc IJCNLP-AACL 2025 (Short Papers):304-316. doi:10.18653/v1/2025.ijcnlp-short.26', '[STRIVE] Maeng J, Kang E, Suk HI. STRIVE: Multi-agent structured temporal reasoning with integrated verification for longitudinal radiology report generation. arXiv:2608.24237 [preprint]; 2026.', '[ChexReason] Berger A, Bergau M, Schneider H, et al. Benchmark success, clinical failure: When reinforcement learning optimizes for benchmarks, not patients. 2026 International Joint Conference on Neural Networks (IJCNN). IEEE; 2026:1-8. doi:10.1109/IJCNN69854.2026.11729875', '[Sechidis 2011] Sechidis K, Tsoumakas G, Vlahavas I. On the stratification of multi-label data. In: ECML PKDD 2011. Lecture Notes in Computer Science, vol 6913. Springer; 2011:145-158. doi:10.1007/978-3-642-23808-6_10', '[Hanley-McNeil 1982] Hanley JA, McNeil BJ. The meaning and use of the area under a receiver operating characteristic (ROC) curve. Radiology 1982;143(1):29-36. doi:10.1148/radiology.143.1.7063747', '[Clopper-Pearson 1934] Clopper CJ, Pearson ES. The use of confidence or fiducial limits illustrated in the case of the binomial. Biometrika 1934;26(4):404-413. doi:10.1093/biomet/26.4.404', '[McNemar 1947] McNemar Q. Note on the sampling error of the difference between correlated proportions or percentages. Psychometrika 1947;12(2):153-157. doi:10.1007/BF02295996', '[Holm 1979] Holm S. A simple sequentially rejective multiple test procedure. Scand J Stat 1979;6(2):65-70. https://www.jstor.org/stable/4615733', '[Miettinen-Nurminen 1985] Miettinen O, Nurminen M. Comparative analysis of two rates. Stat Med 1985;4(2):213-226. doi:10.1002/sim.4780040211', '[North 2002] North BV, Curtis D, Sham PC. A note on the calculation of empirical P values from Monte Carlo procedures. Am J Hum Genet 2002;71(2):439-441. doi:10.1086/341527']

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
                    fontsize=7.3, color=MUTED, style="italic", va="center", ha=ha)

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
        ax.text(x, 112.8, lab, ha="center", va="top", fontsize=7.4, color=INK, linespacing=1.1)
    box(62, 118, 35, 10, "Fine-tuned MedGemma 1.5 4B", "supervised fine-tuning (SFT) +\nreinforcement learning (RL), "
        "MIMIC-CXR", fc="#dfe6ef", size=7.8)
    arrow(56.5, 121, 61.8, 122.5)
    document(64, 101, 6.5, 9)
    box(72, 100.5, 25, 10, "Initial longitudinal\nreport", "findings, side, and\ninterval-change wording", size=7.4)
    arrow(79.5, 118, 79.5, 110.7)
    ax.text(47, 101, "*placeholders when\nnot available (NIH)", fontsize=7.0, color=MUTED, va="bottom",
            style="italic", linespacing=1.1)

    # ---- Step 2
    ax.text(40, 93.2, "Checker: CheXagent-2-3b (the same model in both paths)", ha="left", fontsize=7.9,
            color="#2f7a4f", fontweight="bold")
    paths = ((20, "Independent X-ray Analyzer (IXA)", "all 13 predefined conditions\nreceives: image + condition name\n"
                                                 "never sees the generated report"),
             (59.5, "Evidence-Driven Validator (EDV)", "claim-blinded check of conditions named in the report\nreceives: image + condition "
                                                       "name\nwithheld: report text, asserted presence,\ncertainty and side"))
    for x, title, lines in paths:
        box(x, 68, 37.5, 23.3, title, lines, fc="#f6fbf7", ec="#2f7a4f", size=8.3, tcol="#1f5a3a")
        box(x + 1.5, 69.4, 15.5, 8.4, "Presence score", "p_present\n(Yes / [Yes + No])", ec="#2f7a4f", size=7.8)
        radiograph(x + 19, 69.2, 6.6, 8.6, gbox="#e0a526", lesion=0.9)
        ax.text(x + 26.8, 75.8, "Anatomical\ngrounding:", fontsize=7.2, color=INK, va="center", fontweight="bold",
                linespacing=1.05)
        ax.text(x + 26.8, 71.2, "box and side,\nwhere available", fontsize=6.9, color=MUTED, va="center",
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
        box(20 + i * 19.5, 41, 18.5, 9.5, t, b, fc=fc, ec=ec, size=7.8, tcol=ec)
    arrow(58.5, 52.5, 58.5, 50.7)
    ax.text(58.5, 39.5, "Evidence states (what the image evidence says)", ha="center", fontsize=7.4, color="#1d4580",
            style="italic")
    box(20, 28.5, 37.5, 9, "Compare with report assertions", "stated finding → Agree / Not agree flag\n"
        "(box side checked when a side is stated)", ec="#2a5c9e", size=8.0)
    box(59.5, 28.5, 37.5, 9, "Compare with report content", "SUPPORTING but not in the report\n→ Consider flag "
        "(possible omission)", ec="#2a5c9e", size=8.0)
    ax.text(58.5, 27.0, "Flags are review prompts, not verdicts. “Not agree” means the finding lacked supporting evidence or "
            "its box disagreed;\nit does not mean the finding is incorrect, absent, or refuted.", ha="center", va="top", fontsize=7.3,
            color="#a5463d", linespacing=1.15)
    document(27, 19.8, 4.6, 5.4, tags=["#dff0e4", "#f6e0de", "#f6efdc", None, "#dff0e4"], ec="#2a5c9e")
    ax.text(33, 23.4, "Evidence-Annotated Radiology Report", fontsize=7.4, color="#1d4580", va="center",
            fontweight="bold")
    ax.text(33, 21.2, "generated report + flags; interval-change wording is not checked by the evidence",
            fontsize=7.3, color=INK, va="center")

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



def build(d, F):
    fig3, fig4 = F["presence"], F["fusion"]   # supplementary charts reused from revision 18
    t = d.d.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = t.add_run("Longitudinal Chest X-ray Report Generation and Claim-Blinded Verification Using a Multi-Model "
                  "Evidence Assessment Framework")
    r.bold = True
    r.font.size = Pt(16)
    a = d.d.add_paragraph()
    a.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = a.add_run("[TODO: author names, affiliations and author disclosures]   ·   Original Research   ·   Draft for "
                  "co-author review, December 2026   ·   Intended journal: Radiology: Artificial Intelligence [TODO: "
                  "faculty to confirm]")
    r.italic = True
    r.font.size = Pt(10)
    d.p("**Summary Statement:** In chest radiograph report verification, stated laterality strongly influenced where "
        "two vision-language models localized findings, and evidence collected without the report's claims identified "
        "findings that may warrant radiologist review.")
    d.p("**Key Points:**", after=1)
    d.bullets([
        "Fine-tuning increased MedGemma's use of longitudinal comparison language from 3 of 499 to 487 of 499 "
        "reports, but the accuracy of its interval-change descriptions was not established.",
        "When the incorrect side was specified, CheXagent and MAIRA-2 localized that side in 86% and 99% of 153 "
        "one-sided findings; without a stated side, CheXagent distinguished the reference side from the opposite "
        "side (likelihood ratio, 6.73).",
        "Claim-blinded CheXagent evidence raised mean AUC over generated reports from 0.593 to 0.837 but did not "
        "exceed CheXagent alone (0.840); in an exploratory review, findings flagged Not agree were rated incorrect more often (37% vs 17% of rating events).",
    ])
    d.p("**Abbreviations:** AUC = area under the receiver operating characteristic curve, CI = confidence interval, "
        "EDV = Evidence-Driven Validator, IoU = intersection over union, IXA = Independent X-ray Analyzer, "
        "LR = likelihood ratio, RL = reinforcement learning, SFT = supervised fine-tuning")

    # ---------------- abstract
    d.h("Abstract", 1)
    d.p("**Purpose:** To evaluate a framework combining longitudinal chest radiograph report generation with "
        "claim-blinded evidence collection to identify potentially unsupported or missing findings for "
        "radiologist review.")
    d.p("**Materials and Methods:** In this retrospective study [TODO: data date ranges], MedGemma 1.5 4B was fine-tuned on longitudinal MIMIC-CXR reports with supervised fine-tuning and "
        "reinforcement learning. CheXagent assessed findings without the report's assertions and screened for additional findings. Finding presence was evaluated on 499 NIH "
        "ChestX-ray14 prior-current pairs. A controlled experiment tested how stated laterality influenced "
        "CheXagent and MAIRA-2 localization of 153 unilateral VinDr-CXR findings. Condition-specific likelihood "
        "ratios distinguished supporting, indeterminate, and refuting evidence. Two radiologists rated 66 "
        "selected pairs in an exploratory, unblinded review.")
    d.p("**Results:** Fine-tuning increased longitudinal comparison language from 0.6% to 97.6% of reports. "
        "CheXagent evidence improved mean area under the receiver operating characteristic curve from 0.593 to "
        "0.837 (difference, 0.244; 95% CI: 0.220, 0.269), although CheXagent alone performed comparably (0.840). "
        "With incorrect laterality specified, CheXagent and MAIRA-2 localized the stated side in 86% and 99% of "
        "findings. Without stated laterality, CheXagent distinguished the reference side from the opposite side "
        "(likelihood ratio, 6.73; 95% CI: 4.78, 10.52). Supporting evidence met predefined criteria for five of "
        "six NIH conditions; refuting evidence met them for none. Radiologists rated flagged findings incorrect more often than unflagged ones (37% vs 17% of rating events) and rated most screening "
        "additions correct.")
    d.p("**Conclusion:** Stated laterality strongly influenced anatomical localization, supporting the use of claim-blinded "
        "evidence collection for report verification. Claim-blinded verification and screening may help flag "
        "findings for radiologist review; interval-change accuracy and clinical utility require further "
        "evaluation.")

    # ---------------- introduction
    d.h("1. Introduction", 1)
    d.p("Radiologists rarely interpret a chest radiograph in isolation. They compare the current examination with "
        "prior examinations to decide whether each finding is new, unchanged, improved, or worse. Medical "
        "vision-language models, which interpret images and generate text, can now draft chest radiograph "
        "reports, and several use prior images or reports as input [MAIRA-2; MedGemma; CheXagent; "
        "Longitudinal-MIMIC; Dalla Serra 2023]. These models make it possible to draft longitudinal reports that "
        "describe both current findings and interval change.")
    d.p("Generated reports can also be wrong in clinically important ways. They may describe a finding that is "
        "not present, omit one that is, or place a finding on the wrong side, an error also recognized in "
        "radiologist reports [Kathait 2024]. They may even refer to prior examinations that were never provided "
        "[Banerjee DPO], so comparison language alone does not show that change was interpreted correctly.")
    d.p("One way to address these errors is to check each generated finding against the image with a second "
        "model, using dedicated fact-checking models, visual question answering, localization, or image "
        "perturbation [Mahmood 2025; CXRAgent; CoEV; Zou 2026]. In many of these designs, the checking model "
        "receives the statement it is asked to verify, and a supplied answer or finding can influence a "
        "verifier's response [Verification Mirage; Deference]. If the claim shapes the checker's output, the "
        "check may restate the claim rather than provide corroboration from the image. We refer to this "
        "possibility as claim-induced verification bias.")
    d.p("Laterality offers a direct way to study this question. A model asked to localize a left pleural effusion "
        "may draw a box on the left because the prompt specifies the left side, not because the image supports "
        "that location, and vision-language models are known to have difficulty with left-right relations in "
        "medical images [Other Left]. RadAgents localized pneumothorax with prompts that did not state a side "
        "[RadAgents], but to our knowledge, the effect of correct, incorrect, and missing laterality on "
        "localization has not been measured in report verification.")
    d.p("Another challenge is interpreting model-generated presence scores. The probability that a model assigns "
        "to the answer \"Yes\" is not a calibrated probability of disease [Gao 2024], and CONRep used such scores "
        "with conformal prediction to express uncertainty [CONRep]. We instead convert presence scores into "
        "condition-specific likelihood ratios, which describe how strongly a score should change the odds that a "
        "finding is present. Evidence can then be classified as supporting, indeterminate, or refuting, without "
        "treating weak evidence for a finding as evidence of its absence.")
    d.p("In this study, we evaluated a four-step framework (Figure 1). A fine-tuned MedGemma model generates a "
        "longitudinal chest radiograph report. CheXagent then collects claim-blinded evidence for each reported "
        "condition and independently screens 13 predefined conditions for possible omissions. The evidence is "
        "assessed with frozen, condition-specific thresholds and presented to radiologists as review flags "
        "without changing the report.")
    d.h("1.1 Research questions", 2)
    d.p("The four research questions follow the four steps of the framework:")
    d.bullets([
        "**RQ1 - Longitudinal report generation:** Can supervised fine-tuning and reinforcement learning improve the "
        "ability of MedGemma to generate longitudinal chest radiograph reports?",
        "**RQ2 - Claim-blinded evidence collection:** Can claim-blinded image assessment provide useful evidence of "
        "finding presence and anatomical location? **RQ2a:** Does adding claim-blinded image evidence improve "
        "finding-presence discrimination compared with generated reports alone? **RQ2b:** How does specifying "
        "laterality in localization prompts influence anatomical localization, and can localization without stated "
        "laterality distinguish the reference side from the opposite side?",
        "**RQ3 - Calibrated evidence assessment:** Can condition-specific calibration of model-generated presence "
        "scores distinguish supporting, indeterminate, and refuting evidence using predefined likelihood ratio "
        "criteria?",
        "**RQ4 - Radiologist evaluation:** Can claim-blinded verification and independent screening help identify "
        "potentially incorrect or missing findings in AI-generated chest radiograph reports?",
    ])

    # ---------------- methods
    d.h("2. Materials and Methods", 1)
    d.h("2.1 Study framework and design", 2)
    d.fig(F["framework"], "Multi-model framework for longitudinal chest radiograph report generation and "
                          "claim-blinded verification. Step 1: a fine-tuned MedGemma model generates a longitudinal "
                          "report (RQ1). Step 2: CheXagent collects presence and anatomical grounding evidence without "
                          "the report's assertions, through the Evidence-Driven Validator (EDV) for conditions named "
                          "in the report and the Independent X-ray Analyzer (IXA) for 13 predefined conditions; both "
                          "paths use the same model (RQ2). Step 3: frozen likelihood-ratio thresholds assign evidence "
                          "states, which are then compared with the report to produce Agree, Not agree, and Consider "
                          "review flags (RQ3). A Not agree flag marks a finding for review; it does not mean that the "
                          "finding is incorrect, absent, or refuted. Step 4: exploratory radiologist evaluation (RQ4). "
                          "The figure shows the intended workflow; the final clinical report and interval-change "
                          "verification were not evaluated. The diagram is schematic, and the drawings are not patient "
                          "images.", width_cm=16)
    d.p("Figure 1 shows the intended end-to-end framework. In this retrospective study, we evaluated its four "
        "components separately using public datasets and a radiologist review set; we did not evaluate the "
        "complete workflow in clinical practice or its effect on the final report. [TODO: ethics statement and "
        "IRB determination or exemption.]")
    d.p("Before each main analysis, we recorded a written protocol in version control that specified the data, "
        "models, prompts, outcome measures, and decision rules, and later changes were recorded as dated "
        "amendments. Because the protocols were not publicly registered, we describe these analyses as "
        "prespecified. The laterality experiment, the finding-presence comparisons, and the evidence criteria "
        "were prespecified; the base versus fine-tuned comparison, the comparison with CheXagent alone, and all "
        "radiologist analyses were exploratory. Two departures from this protocol order are described in Section "
        "2.5, and protocol dates and internal analysis names are listed in Appendix S9.")

    d.h("2.2 Datasets and reference standards", 2)
    d.p("Table 1 and Figure 2 summarize the datasets and their roles. MIMIC-CXR provided longitudinal "
        "examinations for fine-tuning, NIH ChestX-ray14 provided labeled radiographs from another institution for "
        "calibration and most evaluations, Indiana (Open-i) provided manually coded report terms for a "
        "cross-dataset comparison, and VinDr-CXR provided radiologist boxes that identify one-sided findings.")
    d.table(["Dataset", "Images used", "Reference standard", "Use"], [
        ("MIMIC-CXR [MIMIC-CXR] training subset", "3,548 patients with two time points; 5% of patients (177) held "
         "out for checkpoint selection [TODO Jay: confirm]", "Radiologist's report of the current study",
         "RQ1: fine-tuning"),
        ("NIH ChestX-ray14 [NIH]", "Random sample of 5,000 images, one per patient, split 3,500 development and 1,500 "
         "test. Also 600 images from other patients, enriched for pulmonary edema, consolidation, pneumothorax and "
         "cardiomegaly (150 each), split 420 development and 180 test",
         "Image-level labels text-mined by the dataset authors from the original reports; 13 of 14 labels (hernia "
         "excluded)", "Development: calibration (RQ3). Test: presence and threshold evaluation. Enriched images: "
         "threshold check and secondary analyses only"),
        ("NIH prior + current pairs", "The 499 test images whose patient has an earlier image; the prior is outside "
         "the 5,600 images", "Labels of the current image", "RQ1 and RQ2a; the 20 NIH review pairs are drawn from "
         "these"),
        ("NIH box subset", "947 radiologist boxes on 847 images (699 patients); test images excluded",
         "Radiologist boxes", "Grounding (Appendix S4)"),
        ("Indiana (Open-i) [Open-i]", "544 frontal images, selected per condition", "Manually coded problem and MeSH "
         "terms for each report, mapped to 6 conditions", "RQ2a: presence comparison"),
        ("VinDr-CXR [VinDr]", "Label-independent random sample of 3,000 images from the released training split",
         "Present if at least 2 of 3 radiologists drew a box for it; their boxes (pulmonary edema is not a class)",
         "RQ2b: 153 one-sided findings; RQ3: external evaluation"),
        ("MIMIC-CXR review pairs", "46 prior + current pairs: 26 from an earlier evaluation set and 20 from the "
         "team's held-out set", "Radiologist's report of the current study, plus two radiologists' 1-5 ratings of "
         "model outputs (not blinded)", "RQ1 and RQ4 (exploratory)"),
    ], widths=[3.4, 5, 4.6, 3.5], caption="Datasets, reference standards, and uses.", size=8.5)
    d.fig(F["flow"], "Study flow. How each analysis set was formed from the public datasets, with exclusions and the "
                     "research question each set addresses. The radiologist review set is described in Table 1.",
          width_cm=16)
    d.p("**Patient separation.** The NIH development and test sets contain one radiograph per patient, and no patient "
        "appears in more than one of the four NIH groups (development and test, random and enriched: 3,500, 1,500, "
        "420 and 180 patients). The prior radiographs of the 499 longitudinal pairs lie outside all four groups. The "
        "947 radiologist-boxed findings used for grounding come from 699 patients, and 42 of these patients also have "
        "a different image in the test set. The 20 NIH pairs in the radiologist review set are drawn from the 499 test "
        "pairs, so these images contribute to both the finding-presence analysis and the radiologist evaluation. "
        "Indiana was split by image, and Indiana and VinDr-CXR do not provide patient identifiers. Separation between "
        "the MIMIC-CXR fine-tuning data and the 46 MIMIC-CXR review pairs has not yet been verified [TODO Jay: confirm "
        "that none of the 46 pairs was used for training, validation or checkpoint selection].")
    d.p("**Prior use and training exposure.** We selected CheXagent as the checker, and its question wording, "
        "after reviewing its results on the Indiana images, although no threshold was fitted on Indiana. Raw "
        "CheXagent scores on the NIH test images were examined before the evidence-threshold protocol was "
        "written. NIH ChestX-ray14, VinDr-CXR, and MIMIC-CXR are among CheXagent's documented training sources, "
        "our VinDr-CXR images come from that dataset's training split, and MAIRA-2's image encoder was trained on "
        "data that included the NIH images. We therefore do not describe any evaluation set as unseen by the "
        "checkers (Appendix S2).")

    d.h("2.3 Longitudinal report generation (RQ1)", 2)
    d.p("Fine-tuning aimed to teach MedGemma 1.5 4B [MedGemma; MedGemma 1.5] to report the way radiologists "
        "compare examinations. Each MIMIC-CXR training example contained the prior and current radiographs, the "
        "prior report, and the clinical indication, and the target was the radiologist's report of the current "
        "study. Supervised fine-tuning (SFT) with low-rank adaptation [LoRA] adapted the model to the task, and "
        "reinforcement learning (RL) with group relative policy optimization [GRPO] then rewarded reports whose "
        "clinical entities and relations agreed with the reference report (RadGraph-XL partial F1) [RadGraph-XL] "
        "and penalized truncated outputs. The checkpoint at step 600 was selected on held-out patients. Training "
        "settings are listed in Appendix S2 [TODO Jay: confirm the training details here and in Appendix S2]. No "
        "NIH image was used in fine-tuning.")
    d.p("The base and fine-tuned models were not run under identical conditions. The fine-tuned model ran in "
        "16-bit precision with placeholder text for the prior report and indication, which NIH does not provide, "
        "whereas the base model received both radiographs with an instruction to describe change and ran in a "
        "4-bit format. Comparison language was identified by a word search for terms such as prior, interval, "
        "unchanged, new, or worsen.")

    d.h("2.4 Claim-blinded evidence collection (RQ2)", 2)
    d.p("CheXagent-2-3b [CheXagent; CheXagent-2-3b] collected image evidence through two paths (Figure 1), and "
        "MAIRA-2 [MAIRA-2] served as a comparison model. Our implementation builds on the MedRAX agent framework "
        "[MedRAX].")
    d.bullets([
        "**Evidence-Driven Validator (EDV):** evaluates each condition named in the generated report. It receives the "
        "radiograph or radiographs and the condition name, but not the report text or the report's asserted "
        "presence, laterality, or certainty. It returns a presence score and anatomical grounding evidence.",
        "**Independent X-ray Analyzer (IXA):** screens all 13 predefined conditions on every image, regardless of "
        "which findings appear in the report, to identify additional findings that may warrant review.",
    ])
    d.p("Claim-blinding therefore withholds the assertion being verified, not the condition name. Both paths use "
        "the same CheXagent model, so screening is independent of the report's content but not of the checker, "
        "and the two paths do not provide statistically independent evidence.")
    d.p("**Finding presence (RQ2a).** CheXagent was asked \"Is there {condition}?\", and its presence score "
        "(p_present) was the probability of \"Yes\" relative to \"No\" as the first answer token; it received both "
        "radiographs for NIH pairs and the current radiograph otherwise. MAIRA-2 has no question-answering mode, "
        "so its score compared the likelihoods of fixed positive and negative sentences (Appendix S1). A locally "
        "run language model (the report reader; Appendix S2) identified the conditions stated in each generated "
        "report, quoting the supporting sentence. Report scores (1, stated; 0.5, possible; 0, not stated) were "
        "averaged with each checker's percentile-ranked score. On the 499 NIH pairs, we compared the fine-tuned "
        "report alone with the report combined with CheXagent or MAIRA-2 evidence (prespecified) and with "
        "CheXagent alone (exploratory), averaging AUC over the nine conditions with at least 10 positive labels. "
        "The two checkers were also compared directly on three datasets (Appendix S3).")
    d.fig(F["schematic"], "The three prompts of the laterality experiment, shown for one right-sided finding. The "
                          "same radiograph and condition are used each time, and only the stated side changes. The "
                          "drawing is schematic; it is not a radiograph and does not show model output.", width_cm=15)
    d.p("**Localization and laterality (RQ2b).** The laterality experiment tested whether the side named in a "
        "localization prompt changes where a model places its box. For each of 153 one-sided VinDr-CXR findings, "
        "CheXagent and MAIRA-2 were prompted three times with the same radiograph and condition: with the correct "
        "side, with the incorrect side, and with no side (Figure 3). A model that relies on the image should "
        "change its boxes little when the incorrect side is named; a model that follows the prompt should move "
        "them to the named side. Each box was assigned to the patient's right or left from its center, and a box "
        "crossing the midline counted for both sides. The primary measure was the side-free positive likelihood "
        "ratio, which compares how often boxes covered the reference side with how often they covered the "
        "opposite side, with a lower 95% confidence bound above 1 as the criterion. The co-primary measure was "
        "the increase in opposite-side localization when the incorrect side was named. Because a box on the "
        "correct side does not show accurate localization, overlap with 947 radiologist boxes on NIH images was "
        "measured separately (Appendix S4).")

    d.h("2.5 Calibrated evidence assessment (RQ3)", 2)
    d.p("A presence score reflects how strongly a model prefers to answer \"Yes,\" but not how much the score "
        "should change a reader's confidence that a finding is present. Our Evidence Engine therefore converts "
        "each score into a condition-specific likelihood ratio [Diagnostic LR] using Platt calibration fitted on "
        "the 3,500 NIH development radiographs [Platt 1999]. For six primary conditions (cardiomegaly, pleural "
        "effusion, pneumothorax, consolidation, pulmonary edema, and atelectasis), each score was assigned one of "
        "four evidence states:")
    d.bullets([
        "**SUPPORTING:** the lower 95% confidence bound of the likelihood ratio is at least 5.",
        "**REFUTING:** the upper bound is at most 0.2, and an empirical check of the same score range in the "
        "development data agrees.",
        "**UNCERTAIN:** neither criterion is met; we refer to this state as indeterminate.",
        "**INSUFFICIENT DATA:** the score lies outside the range covered by the development data, or the condition "
        "has fewer than 20 development positives.",
    ])
    d.p("The engine and its thresholds (Table 2) were frozen on September 27, 2026 (Appendix S8). Two departures "
        "from the protocol order apply. The engine's protocol was written after raw CheXagent scores on the NIH "
        "test images had been examined, although before any evidence state was evaluated on them. In addition, "
        "when the original refuting rule did not meet its criterion for some conditions on the NIH test images, "
        "we added the empirical check and evaluated the amended rule on the same images, so NIH refuting results "
        "are test-informed and are reported next to the original rule. The supporting rule was not changed. A "
        "separate evaluation on 3,000 VinDr-CXR radiographs was prespecified before any VinDr-CXR data were "
        "obtained.")
    d.table(["Condition", "Supporting if p ≥", "Refuting if p ≤ (likelihood-ratio bound)", "Effective refuting region",
             "Calibrated range of p"], [
        ("Cardiomegaly", "0.8006", "0.0145", "0 ≤ p ≤ 0.0145", "0-0.991"),
        ("Pleural effusion", "0.7427", "0.0277", "0 ≤ p < 0.02", "0-0.991"),
        ("Pneumothorax", "0.4280", "0.0052", "0.001 ≤ p ≤ 0.0052", "0.001-0.941"),
        ("Consolidation", "0.8022", "0.0006", "None", "0-0.906"),
        ("Pulmonary edema", "0.4900", "0.0006", "p = 0.000*", "0-0.938"),
        ("Atelectasis", "0.7908", "0.0573", "0.001 ≤ p < 0.02", "0.001-0.965"),
    ], widths=[3.0, 2.6, 3.6, 3.6, 3.0], size=8.5,
       caption="Frozen evidence thresholds for the CheXagent presence score p, derived from NIH development data. The "
               "effective refuting region also requires the empirical check; for consolidation, no region passed it. "
               "Scores outside the calibrated range return insufficient data. *Recorded scores have three decimal "
               "places, so a limit of 0.0006 admits only p = 0.000.")
    d.p("**Review flags.** Evidence states describe the image evidence, whereas review flags describe how that "
        "evidence compares with the report, a comparison made only after the evidence was collected. A reported "
        "finding was flagged Agree when its evidence was supporting and, if the report stated a side, CheXagent's "
        "box was on that side. Otherwise, it was flagged Not agree because it lacked sufficient supporting "
        "evidence, the evidence leaned against it, or its box was on the opposite side or missing. Not agree "
        "therefore marks a finding that may warrant review; it does not mean that the finding is incorrect, "
        "absent, or refuted. A condition absent from the report was flagged Consider when screening found "
        "supporting evidence. The flags did not change the report, and devices and interval-change statements "
        "were not checked.")
    d.p("**Automatic report editing (secondary analysis).** A prespecified rule edited reports automatically, "
        "removing a stated condition when CheXagent's evidence was against it and adding pleural effusion or "
        "cardiomegaly when the evidence was supporting. It also used provisional thresholds for seven other "
        "conditions selected with the NIH test images and a fallback for scores outside the calibrated range, so "
        "it is not fully independent of its test set (Appendix S7).")

    d.h("2.6 Radiologist evaluation (RQ4)", 2)
    d.p("The radiologist evaluation asked whether the framework's outputs give radiologists useful information "
        "about reported findings that may need a second look, findings that may be missing, anatomical location, "
        "and interval change. Two radiologists [TODO: qualifications and years of experience] reviewed 66 "
        "prior-current pairs selected to include the six primary conditions. Reader A rated 53 pairs (163 "
        "findings), Reader B rated 32 pairs (98 findings), and both rated the same 19 pairs (53 findings). For "
        "MIMIC-CXR pairs, MedGemma received the prior report and indication and CheXagent used the current "
        "radiograph; for NIH pairs, CheXagent used both radiographs.")
    d.p("Each review page showed the prior, current, and boxed radiographs, the reference report, the generated "
        "report, and the review flag for each finding, so the readers were not blinded to the reference report or "
        "the model outputs. For each finding, they rated the MedGemma finding, CheXagent's flag, MedGemma's "
        "description of interval change, and CheXagent's box on a 5-point scale from completely incorrect (1) to "
        "completely correct (5), and they also rated the conditions added by screening. Ratings of 3 to 5 were counted as correct (category definitions and the basis for "
        "this grouping are in Appendix S11). Emphysema and pleural thickening were excluded because they are difficult to judge "
        "on radiographs. Findings rated by both readers were counted once per reader, so results are rating "
        "events rather than unique findings. The analyses were chosen after the ratings were seen and are "
        "exploratory. MIMIC-CXR material was shared only under the PhysioNet data use agreement.")

    d.h("2.7 Statistical analysis", 2)
    d.p("AUC was computed as the Mann-Whitney statistic, and 95% CIs for AUCs and paired differences were obtained "
        "with 2,000 bootstrap resamples [Davison-Hinkley]. Proportions are reported with Wilson intervals [Wilson "
        "1927], differences in proportions with Newcombe's hybrid score interval [Newcombe 1998], and interreader "
        "agreement with linearly weighted κ [Cohen 1968]. The laterality comparison used one-sided exact McNemar tests "
        "with Holm adjustment across the two models. For the evidence states, the prespecified bootstrap intervals "
        "were unreliable when few or no reference-positive images fell in a state. After a post hoc audit, we "
        "therefore report score intervals for a ratio of two proportions [Koopman 1984], which remain defined at zero "
        "counts but can be too narrow in small samples [Fagerland 2015]. Point estimates and thresholds were "
        "unchanged, and the original intervals are given in Appendix S10. The finding-presence comparisons were "
        "prespecified without adjustment for multiple comparisons; exploratory adjusted results are in Appendix S7.")

    # ---------------- results
    d.h("3. Results", 1)
    d.h("3.1 Longitudinal report generation (RQ1)", 2)
    d.p("The fine-tuned MedGemma model used longitudinal comparison language in 97.6% of generated reports (487 of "
        "499), compared with 0.6% (3 of 499) for the base model (Figure 4A). The fine-tuned model also showed a modest "
        "improvement in identifying labeled findings (mean AUC, 0.593 vs 0.545; difference, +0.049; 95% CI: +0.025, "
        "+0.073). Because the two models differed in numerical precision, runtime, and input format, this comparison "
        "does not isolate the effect of fine-tuning.")
    d.p("NIH labels describe only the current radiograph and cannot test statements about change. In the exploratory "
        "radiologist evaluation, 101 of 132 interval-change descriptions were rated correct (77% of rating events; 95% "
        "CI: 69%, 83%). Agreement between readers on change was low (weighted κ, 0.13), and the base model's change "
        "descriptions were not evaluated. These results establish increased use of longitudinal comparison language "
        "rather than improved accuracy of interval-change assessment.")

    d.h("3.2 Claim-blinded evidence collection (RQ2)", 2)
    d.h("3.2.1 Finding presence (RQ2a)", 3)
    d.fig(F["rq1_rq2a"], "Longitudinal reporting and finding presence on 499 NIH prior-current pairs. (A) Reports "
                         "that use comparison language, base versus fine-tuned MedGemma (word search; both models "
                         "received the prior and current radiographs). (B) Mean AUC over nine conditions with at "
                         "least 10 positive labels for report scores alone, report scores combined with checker "
                         "evidence, and each checker alone. Blue: prespecified comparisons; gray: exploratory. Error "
                         "bars show 95% CIs.", width_cm=16)
    d.p("Adding claim-blinded CheXagent evidence to the fine-tuned MedGemma reports improved mean AUC from 0.593 to "
        "0.837 (difference, 0.244; 95% CI: 0.220, 0.269), and it gave a higher mean AUC than adding MAIRA-2 evidence "
        "(difference, +0.144; 95% CI: +0.111, +0.178) (Figure 4B). However, CheXagent alone achieved a mean AUC of "
        "0.840, and combining its evidence with the generated report scores did not demonstrate additional "
        "discrimination benefit over CheXagent alone (difference, -0.003; 95% CI: -0.008, +0.004). Similar results "
        "were observed with the base MedGemma model and in the single-image evaluation of 1,500 NIH test radiographs "
        "(Appendix S7).")
    d.p("In direct comparisons on NIH, Indiana, and VinDr-CXR images, CheXagent showed higher finding-presence "
        "discrimination than MAIRA-2 under the scoring methods used here, meeting the prespecified criterion in "
        "26 of 29 dataset-condition comparisons (Appendix S3); the fixed-sentence MAIRA-2 score may not reflect "
        "every way MAIRA-2 can be used (Appendix S5). These results indicate that CheXagent provides useful "
        "image-based evidence for assessing reported findings, although the generated report did not add "
        "measurable discrimination to it.")

    d.h("3.2.2 Localization and laterality (RQ2b)", 3)
    d.p("Specifying laterality in the localization prompt strongly influenced anatomical localization in both models. "
        "When the incorrect side was specified, CheXagent localized that side in 86% of findings (131 of 153; 95% CI: "
        "79%, 91%) and MAIRA-2 in 99% (152 of 153; 95% CI: 96%, 100%) (Figure 5A). Compared with side-free prompts, "
        "naming the incorrect side increased opposite-side localization from 14% to 86% for CheXagent and from 41% to "
        "99% for MAIRA-2 (Holm-adjusted P < .001 for both).")
    d.fig(F["laterality"], "Influence of stated laterality on localization of 153 one-sided VinDr-CXR findings. (A) "
                           "Findings with a box on the opposite side, with no side named and with the incorrect side "
                           "named; a box crossing the midline counts for both sides. (B) Side-free positive "
                           "likelihood ratio for the reference side (log scale). The prespecified criterion was a "
                           "lower 95% bound above 1. Error bars show 95% CIs.", width_cm=16)
    d.p("When laterality was omitted, CheXagent distinguished the reference side from the opposite side, with a "
        "positive likelihood ratio of 6.73 (95% CI: 4.78, 10.52) that met the prespecified criterion (Figure 5B). "
        "MAIRA-2 did not meet the criterion (likelihood ratio, 1.31; 95% CI: 0.99, 1.80).")
    d.p("These results show that localization evidence can be shaped by the anatomical information supplied in the "
        "prompt. Collecting evidence without stated laterality removes this direct source of influence, but "
        "localizing the reference side is not the same as localizing the abnormality. On 947 radiologist-boxed NIH "
        "findings, the best box overlapped the radiologist's box at an IoU of at least 0.5 for only 23.3% of findings "
        "with CheXagent and 19.0% with MAIRA-2 (Appendix S4).")

    d.h("3.3 Calibrated evidence assessment (RQ3)", 2)
    d.p("On the 1,500 NIH test radiographs, supporting evidence met the predefined likelihood-ratio criterion for five "
        "of the six conditions; consolidation was the exception (Table 3). Observed supporting likelihood ratios "
        "ranged from 11.1 (atelectasis) to 21.3 (pulmonary edema). However, supporting evidence was assigned to only "
        "0.9% to 7.5% of images per condition, and 37% to 99% of images remained indeterminate.")
    d.p("Refuting evidence was less reliable. None of the six conditions met the predefined refuting criterion on the "
        "NIH test images under either the original or the amended rule. The shortfall was clearest for pleural "
        "effusion, for which 8 of 77 reference-positive images were classified as refuting.")
    d.p("In the prespecified VinDr-CXR evaluation, supporting evidence met the criterion for all three conditions "
        "with sufficient positive cases, and refuting evidence met the criterion for cardiomegaly and pleural "
        "effusion, with no reference-positive image refuted (0 of 358 and 0 of 120, respectively). Because these "
        "images come from VinDr-CXR's training split, which is among CheXagent's documented training sources, these "
        "results may overstate performance on new images. Overall, the findings support keeping an explicit "
        "indeterminate category rather than treating a lack of supporting evidence as evidence that a finding is "
        "absent.")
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
               "VinDr-CXR: 3,000 images. SUPPORTING and the original REFUTING rule were prespecified; the v1.0 "
               "REFUTING rule was amended after the original results were seen and evaluated on the same NIH "
               "images. Prespecified bootstrap intervals: Appendix S10.")

    d.h("3.4 Radiologist evaluation (RQ4)", 2)
    d.p("Radiologists rated 97 of 134 MedGemma findings correct (72%; 95% CI: 64%, 79%). Because findings rated "
        "by both readers are counted once per reader, all results in this section are rating events.")
    d.p("**Verification of reported findings.** Findings flagged Not agree, because they lacked supporting evidence or had a grounding discrepancy, "
        "were rated incorrect more often than findings flagged Agree: 27 of 73 (37%; 95% CI: 27%, "
        "48%) versus 10 of 60 (17%; 95% CI: 9%, 28%) (Table 4, Figure 6A). The difference pointed in the same "
        "direction for both readers, although for Reader B its CI included zero. The flags identified 27 of the 37 "
        "findings rated incorrect. However, they also flagged 46 of the 96 findings rated correct, nearly half, which "
        "would add to the review workload (Figure 6B). No reviewed finding reached the refuting evidence state, and "
        "most Not agree flags reflected indeterminate evidence.")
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
    d.p("**Identification of potentially missing findings.** Independent screening proposed conditions that were not "
        "stated in the MedGemma reports. Reader A rated 68% of these as correct (28 of 41) and Reader B 92% (12 of 13) "
        "(Figure 6C). In the comparison with the reference reports, 18 of 44 additional findings were documented in "
        "the reference report; whether the others represent true omissions requires further assessment.")
    d.p("**Anatomical localization.** Radiologists rated 72 of 128 CheXagent boxes as correctly placed (56%; 95% CI: "
        "48%, 65%), so anatomical localization remains an area for improvement. Agreement between readers was "
        "limited for both findings and flags (weighted κ, 0.43 and 0.22; Appendix S11).")
    d.fig(F["radiologist"], "Exploratory radiologist evaluation (66 selected pairs; readers not blinded; counts are "
                            "rating events). (A) MedGemma findings rated incorrect, by CheXagent review flag. (B) How "
                            "often the Not agree flag marked findings rated incorrect and findings rated correct. (C) "
                            "Conditions added by independent screening that each reader rated correct. Error bars show "
                            "95% CIs. Additional findings were rated one at a time and were not added to revised "
                            "reports.", width_cm=16)
    d.p("These exploratory results suggest that claim-blinded verification and independent screening may provide "
        "complementary information for radiologist review, but the unblinded evaluation did not assess whether "
        "the framework improves final report accuracy or reading efficiency.")

    d.h("3.5 Automatic report editing (secondary analysis)", 2)
    d.p("Automatic editing produced little benefit. With the base MedGemma on 1,500 NIH test images, balanced "
        "accuracy changed by +0.015 (95% CI: +0.008, +0.021). All 81 changes were additions, and 59 of them disagreed "
        "with the NIH labels, although these labels are text-mined and some disagreements may reflect label errors. "
        "With the fine-tuned MedGemma, the rule rarely triggered (Appendix S7). These results favor further study of "
        "evidence-assisted radiologist review over automatic report modification.")

    # ---------------- discussion
    d.h("4. Discussion", 1)
    d.h("4.1 Principal findings", 2)
    d.p("This study evaluated a framework that separates longitudinal report generation from the collection of image "
        "evidence. Fine-tuning substantially increased MedGemma's use of longitudinal comparison language. "
        "Claim-blinded CheXagent evidence improved finding-presence discrimination compared with generated reports "
        "alone, although not compared with CheXagent alone. The controlled laterality experiment showed that stated "
        "laterality strongly influenced anatomical localization in the two evaluated models. Condition-specific "
        "evidence assessment distinguished supporting, indeterminate, and refuting evidence, with more reliable "
        "results for supporting evidence. In an exploratory radiologist evaluation, verification and screening "
        "identified findings that may warrant additional review.")
    d.h("4.2 Longitudinal report generation", 2)
    d.p("Earlier systems have used prior images or reports to generate chest radiograph reports "
        "[Longitudinal-MIMIC; MAIRA-2]. Our fine-tuned model adopted the comparison style of radiologist reports, "
        "but using comparison language is not the same as describing change correctly. The readers agreed poorly "
        "on change, the base model was not rated, and the two models differed in more than their training, so "
        "further evaluation against radiologists' comparison reports is needed to establish the accuracy of "
        "interval-change descriptions. The framework's evidence checks also do not verify statements about "
        "change.")
    d.h("4.3 Claim-blinded verification and localization", 2)
    d.p("When a localization prompt already contains the asserted side, the returned box may restate the "
        "assertion rather than test it. Both models largely followed the stated side even when it was wrong, so "
        "such a box provides weak corroboration of a laterality claim. This is consistent with reports that "
        "vision-language models struggle with left-right relations in medical images [Other Left] and that "
        "supplied answers can sway verifiers [Verification Mirage]. We measured this effect for laterality in two "
        "models and do not claim that it applies to every assertion, model, or verification design. We did not "
        "evaluate the multimodal validator used in CXRAgent [CXRAgent], although MAIRA-2, one of the tools that "
        "CXRAgent can call, followed the stated side in our experiment, and our results do not show whether a "
        "dedicated fact-checking model trained on perturbed findings [Mahmood 2025] follows a stated location.")
    d.p("Withholding the side removed one direct source of claim influence, and CheXagent's side-free boxes still "
        "separated the reference side from the opposite side. Claim-blinding does not, however, guarantee that the "
        "evidence is correct or that grounding is accurate. The generator and checker were trained on overlapping "
        "public data, so their errors may be correlated, and we did not measure statistical independence between "
        "them. The finding-presence results also show why multi-model approaches should be compared with the "
        "strongest individual model: the combined approach was clearly better than the generated report alone but "
        "did not demonstrate additional benefit over CheXagent alone.")
    d.h("4.4 Calibrated evidence assessment", 2)
    d.p("Explicit uncertainty matters because most presence scores carried little evidence either way. A lack of "
        "supporting evidence should not be read as evidence that a finding is absent. In this framework, only a "
        "refuting state speaks against a finding, and refuting evidence was not established on the NIH test images. "
        "Part of this asymmetry is statistical. Refuting states are assigned to very low scores, where few positive "
        "cases fall, so one or two misclassified positives determine whether the upper confidence bound stays below "
        "0.2. The VinDr-CXR evaluation differed in having more positive cases for the evaluated conditions, "
        "radiologist-based labels, and possible training overlap with CheXagent. Any of these could explain its "
        "different refuting result, and our data cannot separate them.")
    d.h("4.5 Radiologist evaluation and clinical implications", 2)
    d.p("Evidence-assisted review could draw attention to reported findings that lack supporting evidence or have a "
        "grounding discrepancy, "
        "propose findings that may have been omitted, and show where the evidence lies on the image, while "
        "leaving the final judgment with the radiologist. These potential benefits must be weighed against the "
        "costs seen in this study: nearly half of the findings rated correct were also flagged, localization was "
        "often inaccurate, and agreement between readers was limited. Some screening findings rated correct were "
        "not documented in the reference report, but whether they represent true omissions requires further "
        "assessment. Because automatic editing mostly added findings that disagreed with the reference labels, "
        "presenting evidence for radiologist review may be a more appropriate approach than automatic report "
        "modification, pending clinical validation.")
    d.h("4.6 Limitations", 2)
    d.p("This study has several limitations. First, the checkers may have seen some evaluation images during "
        "training. Beyond the dataset-level overlap described in Section 2.2, 89.9% of our NIH images are in NIH's "
        "official training and validation list, but whether CheXagent-2-3b was trained on these specific images is "
        "not documented, and we assume that the released checkpoint matches the model described in its paper. "
        "Indiana, which is not among either checker's documented training datasets, gave "
        "results in the same direction. Separation of the 46 "
        "MIMIC-CXR review pairs from the fine-tuning data also awaits confirmation.")
    d.p("Second, some analyses were informed by earlier results. Raw NIH test scores were examined before the "
        "threshold protocol was written, the NIH refuting results are test-informed, the editing rule used "
        "provisional thresholds selected with the test images, and the score intervals for evidence states were "
        "adopted after a post hoc audit.")
    d.p("Third, the reference standards and measurement tools are imperfect. NIH labels were text-mined from reports "
        "and may not reflect what is visible on the image. The report reader has not been validated against manual "
        "review; even with a required quote, it can misread a negated, uncertain, or prior-only finding or miss a "
        "stated one, and such errors may have affected the report-only AUCs. Our MAIRA-2 presence score understated "
        "MAIRA-2 for pleural effusion, and grounding was tested only with the condition known to be present. The base "
        "and fine-tuned MedGemma models differed in precision, runtime, and input format, and the fine-tuned model "
        "ran on NIH images without the prior report it was trained with.")
    d.p("Finally, the radiologist evaluation was exploratory. Two readers who saw the reference reports and model "
        "outputs rated selected cases, the analyses were chosen after the ratings were seen, and agreement on change "
        "was low. We did not measure statistical independence between the models, and we did not evaluate whether the "
        "framework improves report accuracy, reading efficiency, or patient outcomes. Future studies should validate "
        "the report reader, compare base and fine-tuned MedGemma under the same conditions, measure interval-change "
        "accuracy against radiologist comparison reports, compare the checkers' own free-text reports, and test "
        "evidence-assisted review in a prospective radiologist study.")

    d.h("5. Conclusion", 1)
    d.p("This study evaluated a multi-model framework that combines longitudinal chest radiograph report generation, "
        "claim-blinded evidence collection, calibrated evidence assessment, and independent screening.")
    d.p("Fine-tuning substantially increased MedGemma's use of longitudinal comparison language, while CheXagent "
        "provided image-based evidence for assessing reported findings. The controlled laterality experiment "
        "demonstrated that anatomical information supplied in a prompt can strongly influence localization, "
        "identifying a potential limitation of claim-conditioned verification.")
    d.p("Calibrated evidence assessment provided a structured approach to distinguishing supporting, indeterminate, "
        "and refuting evidence, although reliable refuting evidence remained difficult to establish. Exploratory "
        "radiologist evaluation further suggested that verification and independent screening may help identify "
        "findings that warrant additional review.")
    d.p("Together, these findings support further investigation of approaches that separate report generation from "
        "evidence collection and incorporate explicit uncertainty into AI-assisted chest radiograph interpretation. "
        "Further studies are needed to establish interval-change accuracy, generalizability, and clinical utility.")

    # ---------------- references (main text)
    d.h("References", 1)
    d.p("*Main-text references (35). Citation keys are kept for co-author review and will be converted to numbered "
        "references in the journal's style.*")
    for ref in MAIN_REFS:
        d.p(ref, after=2)

    # ---------------- supplementary
    d.page_break()
    d.supplement()
    d.h("Supplementary Materials", 1)
    d.p("Appendix S1-S13 hold the details moved from the main text: exact prompts, model versions and training "
        "settings, all comparisons, sensitivity analyses, protocol history, internal experiment names (E1-E5), "
        "reader-level results, and extended related work. Wording and values follow the verified revision 18 "
        "manuscript.")
    d.h("Appendix S1. Exact prompts", 2)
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
            ("MAIRA-2 grounding", "phrase-grounding input with the capitalized condition name, e.g., \"Pleural effusion\""),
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

    d.h("Appendix S2. Models, configurations and training provenance", 2)
    d.bullets([
        "Hardware: one NVIDIA RTX 3090 (24 GB).",
        "Decoding: greedy in all prespecified runs. MAIRA-2 sampled reports (exploratory): temperature 1, "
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
    ], widths=[3, 4.8, 8.7], caption="Models used (versions and hashes are listed above).", size=8.5)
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
    d.h("Appendix S3. Presence AUC, all comparisons", 2)
    d.p("CheXagent's presence AUC was higher than MAIRA-2's in all 29 comparisons, and the prespecified criterion was "
        "met in 26. It was not met for NIH consolidation (+0.101; 95% CI: -0.004, +0.211), NIH pneumonia (9 positives) "
        "or NIH infiltration, where both models were near chance. With an exploratory Holm adjustment [Holm 1979], "
        "all 26 stayed below 0.05 (each adjusted p = 0.029, a value set by the number of bootstrap resamples). On "
        "Indiana, which is not among either checker's documented training datasets (CheXagent's authors "
        "report holding it out, and MAIRA-2 used it only as an external test set), the criterion was met for all 6 conditions (differences +0.091 to +0.349). We had seen CheXagent's results on "
        "these images before (Section 2.2). NIH and VinDr-CXR are among CheXagent's documented source datasets, so "
        "differences there may be inflated.")
    d.table(["Dataset", "Condition", "Positives / n", "CheXagent", "MAIRA-2", "Difference [95% CI]", "Criterion met?"],
            AUC_ROWS, widths=[1.7, 2.9, 2.4, 1.8, 1.8, 3.6, 2.8], size=8,
            caption="Presence AUC (prespecified). *VinDr labels nodule and mass together.")

    d.fig(fig3, "Presence AUC of CheXagent (blue) and MAIRA-2 (orange) with 95% CIs, by dataset and condition. "
                "Left numbers: positives / images.")
    d.h("Appendix S4. Localization: laterality details and grounding", 2)
    d.p("**Laterality experiment (E1).** When the prompt named the opposite side, CheXagent placed a box on that side "
        "in 86% of findings (95% CI: 79%, 91%) and MAIRA-2 in 99% (96%, 100%). From side-free to opposite-side "
        "prompts, opposite-side agreement rose from 14% to 86% for CheXagent and from 41% to 99% for MAIRA-2 "
        "(discordant pairs 109/0 and 89/0; one-sided exact McNemar test [McNemar 1947], Holm-adjusted p < 10^-26 for "
        "both). In an exploratory check on 40 NIH pneumothorax cases, both checkers boxed whichever side the phrase "
        "named, true or opposite, in 40 of 40 cases. With side-free prompts, MAIRA-2 placed most single boxes on the "
        "patient's right.")
    d.p("**Grounding (E3).** Each checker localized 947 NIH findings with radiologist boxes from the side-free "
        "condition name. Grounding is a separate question from presence: a box can sit in a plausible place even "
        "when the diagnosis is wrong, and a correct diagnosis can be poorly localized.")
    d.table(["Measure", "CheXagent", "MAIRA-2", "Difference [95% CI]"], [
        ("Recall at IoU 0.5 (primary)", "23.3%", "19.0%", "+4.3 [+1.7, +7.0]"),
        ("Recall at IoU 0.3", "52.5%", "30.3%", "+22.2 [+18.8, +25.6]"),
        ("Pointing game", "68.5%", "40.0%", ""),
        ("Mean IoU", "0.31", "0.22", ""),
        ("No box returned", "9 (1%)", "127 (13%)", ""),
    ], widths=[5, 3, 3, 4.5], caption="Grounding on 947 NIH radiologist boxes (prespecified; image-clustered CIs).")
    d.p("At the strict standard (IoU 0.5), each checker matched about one in five radiologist boxes. CheXagent "
        "matched more at looser standards. MAIRA-2 more often returned no box (74 of 116 pneumonia cases) but matched "
        "cardiomegaly boxes better (100% vs 70% at IoU 0.5). Without cardiomegaly (exploratory), recall at IoU 0.5 was "
        "15.1% vs 4.8%. Patient-clustered intervals were similar (+1.5 to +7.3 points at IoU 0.5). Box failures: "
        "MAIRA-2 placed boxes on the wrong side or returned none; CheXagent's heart boxes often covered only the lower "
        "cardiac silhouette; NIH gives one box per finding even when a finding is bilateral, which penalizes checkers "
        "that box both sides.")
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

    d.h("Appendix S5. Alternative MAIRA-2 scores (exploratory)", 2)
    d.table(["MAIRA-2 score", "Tracks its own report (AUC)", "Detects NIH labels (mean AUC)"], [
        ("Prespecified sentence pair", "0.883", "0.828"),
        ("Own phrasings", "0.838", "0.685"),
        ("Own phrasings, filtered", "0.878", "0.761"),
        ("Share of 10 sampled reports", "0.959", "0.777"),
        ("Single report, yes/no", "-", "0.654"),
        ("CheXagent p_present (reference)", "", "0.863"),
    ], widths=[6.5, 4.5, 5], caption="300 NIH development images; mean over 5 conditions with at least 10 positives.")

    d.p("**Scoring MAIRA-2 (exploratory).** Our MAIRA-2 score could understate MAIRA-2. On 300 development images, a "
        "score built from 10 sampled MAIRA-2 reports matched MAIRA-2's own statements most closely (AUC 0.959 against "
        "its greedy report) but detected labeled conditions less well than the prespecified score (mean AUC 0.777 vs "
        "0.828). The prespecified score was the best of the four we tried.")
    d.h("Appendix S6. Grounding examples", 2)
    d.fig(FIG / "grounding_examples.png", "Overview of grounding outcomes (green: radiologist; blue: CheXagent; "
                                          "dashed orange: MAIRA-2).")
    d.fig(FIG / "grounding_maira2_better_cardiomegaly_iou05.png", "Cases where MAIRA-2's box is better: cardiomegaly.")
    d.fig(FIG / "grounding_chexagent_better_pneumothorax.png", "Cases where CheXagent's box is better: pneumothorax.")

    d.h("Appendix S7. Finding-presence combination and automatic report editing", 2)
    d.p("**Design (E4).** The report reader read each MedGemma report for 13 conditions; an answer whose quote was not "
        "in the report counted as not stated. AUC is the Mann-Whitney statistic [Hanley-McNeil 1982]. Three settings "
        "were evaluated: (a) base MedGemma on 1,500 single test images; (b) base MedGemma on the 499-pair subset, with "
        "prior and current images given to all models; and (c) the fine-tuned MedGemma on the same 499 pairs in its "
        "training format, with placeholders (\"Not available.\" and \"Not provided.\") for the prior report and "
        "indication. Settings (b) and (c) use a subset of (a)'s images and share checker readings, so the three are "
        "related evaluations, not independent replications. The main text reports setting (c).")
    d.p("**Report editing rule.** A stated condition (score at least 0.5) is removed if CheXagent's evidence is against "
        "it, and pleural effusion or cardiomegaly is added if the evidence supports it. For the six engine conditions, "
        "evidence is SUPPORTING or REFUTING as in Section 2.5. Where the engine returns INSUFFICIENT DATA because "
        "p_present lies outside the development support, the rule's decision function overrides it: p_present at "
        "least 0.5 counts as supporting, below 0.5 as against. This fallback is not part of Evidence Engine v1.0 and "
        "was not stated in the E4 protocol itself. For the other seven conditions, the provisional states (Appendix "
        "S8) are used. The rule's design (removal on against; additions limited to the two conditions) was justified "
        "by reliability figures that included NIH test-split images.")
    d.table(["Setting", "Report alone", "CheXagent alone*", "Fused, CheXagent", "MAIRA-2 alone*", "Fused, MAIRA-2"], [
        ("(a) Base, single image (1,500)", "0.557", "0.866", "0.863", "0.695", "0.711"),
        ("(b) Base, prior + current (499)", "0.545", "0.840", "0.835", "0.667", "0.673"),
        ("(c) Trained, prior + current (499)", "0.593", "0.840", "0.837", "0.667", "0.693"),
    ], widths=[4.4, 2.2, 2.4, 2.4, 2.4, 2.4], size=8.5,
       caption="Mean AUC over conditions with at least 10 positives (12 in a; 9 in b and c). *Exploratory "
               "baselines added in review. Prespecified differences: fused CheXagent minus report alone "
               "+0.306, +0.291, +0.244; fused CheXagent minus fused MAIRA-2 +0.152, +0.162, +0.144 (all CIs "
               "above 0).")
    d.fig(fig4, "Mean AUC of the report score alone, each checker alone (exploratory baselines) and each fused "
                  "score (prespecified), in the three settings, with 95% CIs.", width_cm=15)
    d.p("**Checker-only baseline.** CheXagent's score alone was as discriminative as the combination in every setting "
        "(differences -0.002, -0.004 and -0.003, with upper 95% bounds of -0.002, -0.002 and +0.004). Fusion with "
        "MAIRA-2 improved slightly on MAIRA-2 alone (table below).")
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
    d.p("**Editing results.** With base MedGemma in setting (a), the editing rule changed balanced accuracy by +0.015 "
        "(+0.008 to +0.021). Pooled sensitivity rose from 0.113 to 0.145 and specificity fell from 0.989 to 0.986. All "
        "81 changes were additions of pleural effusion or cardiomegaly. By the NIH labels, 22 of them were correct and "
        "59 were not. These are disagreements with text-mined labels, not radiologist-confirmed errors. With the "
        "fine-tuned MedGemma in setting (c), the change was -0.0005 (95% CI: -0.001, -0.000, at three decimals), "
        "because the rule rarely triggered: there was one correct removal and seven incorrect additions. Using the "
        "other setting's summary gave the same conclusions (+0.019 in a; -0.0005 in c).")
    d.p("**Prior image for the checker.** Giving CheXagent both images produced no clear improvement over the current "
        "image alone (+0.005, -0.002 to +0.012). Averaging separate prior and current readings was slightly worse "
        "(-0.014, -0.026 to -0.002).")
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
               "CIs differ slightly from the prespecified ones). Source: results/review_editing_rule.md.")
    d.p("**Multiplicity (exploratory).** E2: the regenerated prespecified resamples reproduced all 29 "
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
        "editing policy was itself informed by reliability figures that included NIH test images (Section 2.5).")

    d.p("**E4 summaries and the editing-rule record.** Fusion percentiles came from the development split in "
        "setting (a) and from within the 499 pairs in settings (b) and (c); the fused score is 0.5 × report score + "
        "0.5 × percentile. Balanced accuracy follows each setting's protocol: in (a), sensitivity and specificity are "
        "pooled over all 13 conditions; in (c), they are averaged over the 9 conditions with at least 10 positives. "
        "The editing rule was fixed on 2026-10-13 (chexagent_revision_rule.md), before the E4 protocol, by reference "
        "to the decision function chexagent_reliability.decide.")
    d.p("**P-value construction.** The exploratory Holm adjustments used two-sided bootstrap p-values, p = min(1, "
        "2(1 + k) / (B + 1)), where k is the number of the B = 2,000 resampled differences on the far side of zero. "
        "For E2, the prespecified scripts use fixed seeds and a fixed order, so we regenerated their exact resamples; "
        "this reproduced all 29 committed CIs to three decimals. For E4, 2,000 new resamples were drawn. With "
        "B = 2,000, the smallest attainable p is 0.001, which limits how small adjusted values can be.")

    d.h("Appendix S8. Evidence Engine v1.0: rule details, held-out results and provisional cut-offs", 2)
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
               "passed the prespecified check on the NIH test split (results/provisional_findings.md; design "
               "a4c832d, values 2eefcb8, both 2026-10-09). Only the nodule REFUTING state can remove a stated "
               "condition; provisional SUPPORTING states cannot add one, since the rule adds only pleural effusion "
               "and cardiomegaly.")
    d.fig(FIGV / "manuscript_calibration.png",
          "Calibration of the frozen Evidence Engine v1.0. Blue: likelihood ratio (LR) fitted on NIH development "
          "data, with its 95% CI. Orange: empirical LR in each score band on the NIH test split (random sample), "
          "with a 95% CI on the log scale; bands with no positive or no negative image are omitted. Dashed lines: "
          "the SUPPORTING (LR 5) and REFUTING (LR 0.2) thresholds. Region limits in the panel titles were found on "
          "a 0.0005 grid and are approximate; exact cut-offs are in the table above. A similar comparison on the "
          "test images prompted the REFUTING amendment (Section 2.5).", width_cm=16.5)

    d.p("**Held-out results in detail.** On the 1,500 NIH test images, the engine assigned SUPPORTING to 0.9% to 7.5% "
        "of images per condition, REFUTING to 0% to 58.5%, INSUFFICIENT DATA to at most 0.5%, and UNCERTAIN to the "
        "rest. For consolidation, SUPPORTING was assigned to 13 images (3 of 27 positives), and its likelihood ratio of "
        "16.4 (95% CI: 4.95, 50.1) did not establish the target. These states were fixed before any engine result on "
        "these images was seen, although raw CheXagent scores on them had been examined earlier. The REFUTING "
        "amendment reduced refuted positives from 9 to 8 of 77 for pleural effusion and from 5 to 1 of 93 for "
        "atelectasis, and it removed REFUTING for consolidation. On VinDr-CXR, SUPPORTING likelihood ratios were 18.3 "
        "for cardiomegaly, 94.8 for pleural effusion and 36.2 for consolidation, all with lower bounds above 5. No "
        "positive image was refuted, while 1,434 of 2,642 and 2,224 of 2,880 negative images were refuted for "
        "cardiomegaly and pleural effusion. Consolidation is never refuted under the frozen rule, and pneumothorax (15 "
        "positives), atelectasis (10) and pulmonary edema (not labeled) could not be evaluated on VinDr-CXR.")
    d.h("Appendix S9. Protocol log, experiment identifiers and provenance", 2)
    d.p("**Protocols.** For each main analysis, a version-controlled protocol stating data, models, prompts, measures, "
        "hypotheses and decision rules was committed before the model outputs it analyses were generated or, where an "
        "amendment says so, generated but not yet read. Changes were made only as dated amendments. Git commit times "
        "establish the order of commits, not when results were first viewed.")
    d.p("**Experiment identifiers.** The protocols use internal names. E1 (laterality conditioning) and E3 "
        "(grounding) address RQ2b. E2 (presence, CheXagent vs MAIRA-2) and E4 score fusion address RQ2a. The Evidence "
        "Engine evaluation (D1-D3, external validation on VinDr-CXR) addresses RQ3. E4 report editing and the "
        "radiologist evaluation address RQ4. E5 holds exploratory checks.")
    d.p("**E1, laterality conditioning (VinDr-CXR).** 153 findings marked on one side only (pleural effusion 104, "
        "consolidation 24, pneumothorax 15, atelectasis 10). Each checker localized each finding with no side, the "
        "true side and the opposite side. Primary: LR+ = P(box on the side in question | that side is true) / P(box "
        "on the side in question | that side is false) for side-free prompts, supported if its lower 95% bound "
        "exceeds 1. Co-primary: the increase in opposite-side agreement from side-free to side-naming prompts "
        "(one-sided exact McNemar, Holm-adjusted across the two models). CIs are clustered by image.")
    d.p("**E2, presence.** Paired AUC difference, CheXagent minus MAIRA-2, per dataset and condition (29 comparisons). "
        "Criterion: 95% CI above 0; comparisons with fewer than 10 positives are reported but not counted. **E3, "
        "grounding.** Hit: the best box has IoU at least t with the radiologist's box. Primary: recall at IoU 0.5. "
        "Secondary: IoU 0.3, pointing game [pointing game], union-of-boxes recall; resamples keep an image's findings "
        "together. **E4** is described in Appendix S7. **E5 (exploratory):** alternative MAIRA-2 scores; side named in "
        "the localization phrase; two images versus one; grounding without cardiomegaly.")
    d.p("**Data splits and earlier use.** The NIH random sample was split by iterative stratification on the six "
        "principal labels [Sechidis 2011]. The same 544 Indiana images were our first CheXagent development set "
        "(2026-09-27): CheXagent's presence AUCs, a 70/30 split and an Indiana-fitted comparator calibration were "
        "produced then, before the E2 protocol. MAIRA-2 was first run on Indiana under the E2 protocol. The NIH test "
        "images were used for raw-score checks before the engine protocol and for the engine's first evaluation "
        "before its REFUTING amendment. VinDr-CXR was first read for the engine's external evaluation, prespecified on "
        "2026-09-27; its data source was amended on 2026-10-04, before any VinDr data were obtained.")
    d.p("**Kinds of independence.** Claim-blinding is a property of the checker's inputs. Patient separation means "
        "that no patient contributes images to both development and evaluation data. Independence of rule development "
        "and evaluation means that a rule is fixed before its evaluation data are examined (Section 2.5 states where "
        "this did not hold). Training independence is documented only at the dataset level (Appendix S2). MedGemma, "
        "CheXagent and MAIRA-2 were trained on overlapping public data, including MIMIC-CXR, so their errors may be "
        "correlated; we did not measure this.")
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
         "prespecified engine states on a previously used test set", "As above"),
        ("Engine D3 and v1.0", "NIH development (bands); NIH test", "aee83a3; freeze a277a8a", "D2 test results; "
         "enriched development images used for earlier thresholds", "REFUTING: test-informed", "Bands and test "
         "evaluated in one run; sparse-event intervals"),
        ("Engine external validation", "VinDr 3,000", "5280b43; amendment 73a9d4f", "None", "Independent, "
         "prespecified", "Suspected CheXagent overlap; three conditions evaluable"),
        ("E1 laterality", "VinDr, 153 findings", "daeb6fa; amendment 73a9d4f", "Exploratory NIH and Indiana "
         "development checks", "Independent, prespecified", "Suspected CheXagent overlap; two of four "
         "conditions evaluable alone"),
        ("Provisional cut-offs", "NIH development (fit), test (check)", "a4c832d / 2eefcb8", "NIH test used in "
         "D2/D3 and E2", "Selection used the E4 test images", "Not independent of E4"),
        ("E2 presence", "NIH test 1,500; Indiana 544; VinDr 3,000", "79578de; A1; A2", "All three read with "
         "CheXagent earlier", "Prespecified comparison", "CheXagent source datasets (NIH, VinDr)"),
        ("E4 fusion", "NIH 499 pairs (and 1,500 in setting a)", "3189f6f; ed54d95; 9362ffb", "E2 results",
         "Prespecified; checker-only baselines exploratory", "Labels of the current image; placeholder prior "
         "report"),
        ("Radiologist evaluation", "66 pairs (20 NIH from E4; 46 MIMIC-CXR)", "9bad291, after the first form "
         "was read", "NIH pairs used in E4", "Exploratory", "Not blinded; selected cases; low agreement on change"),
        ("Methodological audit", "All of the above", "None (post hoc)", "All results", "Post hoc",
         "Score intervals not prespecified"),
    ], widths=[2.6, 2.8, 2.6, 2.6, 3.0, 3.0], size=7.5,
       caption="Experiment provenance. Full version with file references: "
               "experiments/results/evidence_engine_audit_final_report_20261207.md (Section 8).")
    d.p("The repository, including protocol files and their commit history, will be made public at [TODO: repository URL] so these dates can be verified.")

    d.h("Appendix S10. Original and corrected likelihood-ratio intervals", 2)
    d.p("The protocols specified 2,000-sample image-level percentile bootstrap intervals for state likelihood "
        "ratios. When no positive image fell in a state, every resample gave a ratio of 0 and the interval had zero "
        "width; when one to three positives fell in it, many resamples contained none, giving a lower bound of 0 "
        "and an upper bound with unreliable coverage. In a post hoc audit (2026-12-07), all engine-state ratios "
        "were recalculated with the asymptotic score interval in Koopman's form (without the n/(n − 1) factor of "
        "Miettinen and Nurminen [Miettinen-Nurminen 1985]), checked numerically and against Clopper-Pearson ratio bounds. The score "
        "intervals were not used to develop the engine.")
    rows = []
    names = {"NIH D2": "NIH, original rule", "NIH v1.0": "NIH, v1.0", "VinDr v1.0": "VinDr-CXR, v1.0"}
    for ln in (HERE / "results" / LR_FILE).read_text(encoding="utf-8").splitlines():
        if ln.startswith("| NIH") or ln.startswith("| VinDr"):
            c = [x.strip() for x in ln.split("|")[1:-1]]
            rows.append((names[c[0]], c[1].capitalize(), c[2].capitalize(), c[3], c[4], c[5], c[7], c[6], c[8]))
    d.table(["Setting", "Condition", "State", "Positives in state / positives", "Negatives in state / negatives",
             "LR", "Prespecified bootstrap 95% CI (as committed)", "Score 95% CI (used in Results)", "Note"],
            rows, widths=[2.2, 2.0, 1.9, 1.8, 1.9, 1.2, 2.3, 2.0, 1.7], size=7,
            caption="Evidence Engine state likelihood ratios with the prespecified bootstrap intervals and the "
                    "score intervals adopted after the methodological audit. Point estimates are identical. "
                    "Source: experiments/results/" + LR_FILE + ". A scan of all 73 state likelihood ratios in "
                    "the committed engine reports, for both calibration sources, found 38 degenerate or sparse-event "
                    "intervals (13 with no positives in the state; 25 with a bootstrap lower bound of 0); all are "
                    "listed with revised values in experiments/results/evidence_engine_audit_final_20261207-181228.md.")

    d.h("Appendix S11. Radiologist evaluation details", 2)
    d.p("**Rating scale.** The review forms defined five categories for each rated item: 5, completely "
        "correct; 4, mostly correct; 3, partially correct; 2, mostly incorrect; and 1, completely incorrect. Items "
        "that could not be assessed were left blank (not applicable) and were excluded. In all reported analyses, "
        "ratings of 3 to 5 were counted as correct and 1 to 2 as incorrect. This grouping was adopted by the study "
        "team on 2026-11-14, when the analyses were chosen after the ratings had been seen (Section 2.6); an "
        "earlier analysis script counted only 4 and 5 as correct and treated 3 separately. The rationale for "
        "counting partially correct ratings as correct is not documented in the study records. [TODO: faculty "
        "and radiologists to confirm and document the rationale for counting a rating of 3 as correct.] "
        "**Scoring details.** When a reader rated the same finding on two forms, the score from form A (Reader A) or "
        "form B (Reader B) was used. For each pair, the report reader extracted the change MedGemma reported for each "
        "condition (new, unchanged, worse, better, resolved, or no change stated, with a verbatim quote). Conditions in "
        "the reference report that neither model stated were listed as separate rows.")
    d.p("**MedGemma's findings.** Radiologists rated 97 of 134 MedGemma findings correct (72%; 95% CI: 64%, 79%): "
        "Reader A 59 of 80 (74%) and Reader B 38 of 54 (70%).")
    d.p("**Verification flags.** Not agree flags marked 27 of the 37 findings rated incorrect (73%; 95% CI: 57%, 85%) "
        "and 46 of the 96 findings rated correct (48%; 95% CI: 38%, 58%). Not agree came from indeterminate evidence "
        "for 57 findings (16 rated incorrect), evidence leaning against the finding for 9 (7 incorrect) and a box on "
        "the opposite side for 7 (4 incorrect). Table 4 covers 133 of the 134 rated findings. The remaining one, "
        "gastric distension, was shown as \"Not agree (not located)\".")
    d.p("**Change descriptions and boxes.** Radiologists rated 101 of 132 change descriptions correct (77%; 95% CI: "
        "69%, 83%): 56 of 72 when a change was stated and 45 of 60 when none was. They rated 72 of 128 CheXagent "
        "boxes as correctly placed (56%; 95% CI: 48%, 65%): Reader A 50 of 74 (68%) and Reader B 22 of 54 (41%).")
    d.p("**Interreader agreement.** Both readers rated findings on 16 of the 19 shared pairs (the other 3 had no "
        "rated findings). They gave the same verdict for 71% of MedGemma findings (n = 42), 74% of flags (n = 42), 69% "
        "of change descriptions (n = 32) and 72% of boxes (n = 29). Linearly weighted κ on the five-point scores was "
        "0.43 (95% CI: 0.24, 0.60) for findings, 0.22 (0.01, 0.42) for flags, 0.13 (-0.13, 0.38) for change and 0.25 "
        "(0.01, 0.46) for boxes. Each reader agreed with the reference report about whether a finding was present for "
        "about half of the findings (Reader A 45% of 137; Reader B 57% of 79).")
    d.h("Appendix S12. Extended related work", 2)
    d.p("**Chest X-ray vision-language models.** CheXagent is an instruction-tuned chest X-ray model that answers "
        "questions and localizes findings [CheXagent]. MAIRA-2 writes grounded findings from current and prior images "
        "[MAIRA-2]. MedGemma is a medical vision-language model that can draft reports [MedGemma; MedGemma 1.5].")
    d.p("**Prior-aware report generation.** MAIRA-2 uses prior images and reports [MAIRA-2], and other systems have "
        "used prior reports as inputs [Longitudinal-MIMIC; Dalla Serra 2023]. Supervised fine-tuning followed by GRPO "
        "has been applied to chest X-ray reports [EditGRPO; CheXOne], and GRPO has trained an interval-change labeling "
        "step [STRIVE]. In one small classification study, reinforcement learning after supervised training lowered "
        "performance on NIH images [ChexReason]. Generated reports can also refer to comparisons that do not exist "
        "[Banerjee DPO].")
    d.p("**Checking reports against a reference report.** Reference-based measures compare generated and reference "
        "reports through extracted labels [CheXbert], entities and relations [RadGraph], counts of clinically "
        "significant errors judged by a language model [GREEN], or sentence-level entailment that includes boxes "
        "[MAIRA-2]. All of them need a reference report.")
    d.p("**Checking generated findings against the image.** Mahmood et al. trained a dedicated fact-checking model "
        "that labels each report finding as real or fake and predicts its box, evaluated on ChestX-ray8, VinDr-CXR, "
        "MS-CXR and Chest ImaGenome [Mahmood 2025], and the same group paired it with language-model correction "
        "[Mahmood 2024]. Counter-evidence verification localizes each claim with a grounding model, masks that region "
        "and tests whether the claim persists [CoEV]. CLEAR studies visually unsupported statements by perturbing "
        "candidate image regions and measuring how the model's answers and image-phrase alignment change [Zou 2026]. "
        "Other methods turn claims into visual questions [UniVRSE], use the generator's hidden states [ReXTrust], "
        "re-measure specific findings with dedicated modules [FactCheXcker], or benchmark error correction, including "
        "side confusion [CorBenchX]. Agent frameworks coordinate chest X-ray tools under a language-model planner "
        "[MedRAX; CXRAgent]. CXRAgent's EDV step gives the statement and the image to a multimodal model. RadAgents "
        "prompts MAIRA-2 with a side-free pneumothorax phrase and assigns the side afterward from lung masks, as part "
        "of its own reading rather than to audit a report [RadAgents].")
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
        "chain-of-verification, although the questions themselves come from the draft [CoVe].")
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
         "with ground-truth error scores", "Against labels and radiologist boxes (prespecified); downstream "
         "fusion and editing, with checker-only baselines"),
    ], widths=[2.8, 4.2, 4.6, 4.9], size=8, caption="Prior approaches to checking generated findings against "
                                                   "the image, and this work (CXRAgent arXiv v2 and code at "
                                                   "commit 0514b489; Mahmood et al., MICCAI 2025).")
    d.p("**How this study differs.** We did not evaluate these systems ourselves, including EDV's multimodal "
        "validator. Our study measures, in a controlled experiment, how much a stated side changes the localization "
        "evidence of two general-purpose checkers. It collects presence and localization evidence without the "
        "report's assertion, and it states that evidence as a likelihood ratio with criteria set in advance, inside a "
        "workflow that also generates longitudinal reports.")
    d.h("Appendix S13. Data availability and supplementary references", 2)
    d.p("NIH ChestX-ray14 and Open-i are public. The VinDr-CXR images used here come from the Kaggle VinBigData "
        "competition release of VinDr-CXR's training split; VinDr-CXR itself is distributed under the PhysioNet "
        "Credentialed Health Data License 1.5.0 [VinDr]. No VinDr-CXR image is reproduced in this article; Figure 3 is "
        "a schematic. MIMIC-CXR is credentialed (PhysioNet data use agreement). No MIMIC-CXR text or images are "
        "included; the team-trained model, derived from MIMIC-CXR, is shared only with credentialed users. [TODO: data "
        "availability statement in the target journal's format.]")
    d.h("Supplementary references", 2)
    d.p("*References cited only in the supplementary materials (29).*")
    for ref in SUPP_REFS:
        d.p(ref, after=2)




def main():
    FIGV.mkdir(parents=True, exist_ok=False)
    F = {"framework": FIGV / "journal_fig1_framework.png", "flow": FIGV / "journal_fig2_flow.png",
         "schematic": FIGV / "journal_fig3_laterality_schematic.png", "rq1_rq2a": FIGV / "journal_fig4_rq1_rq2a.png",
         "laterality": FIGV / "journal_fig5_laterality.png", "radiologist": FIGV / "journal_fig6_radiologist.png"}
    framework_figure(F["framework"])
    import manuscript_extra_figures as X
    import inspect
    flow_src = inspect.getsource(X.flow_figure).replace("Random 70/30 split", "Stratified 70/30 split")
    assert "Stratified 70/30 split" in flow_src
    for a_, b_ in [('"Test 1,500\\nPresence (E2)\\nFusion, editing\\n(E4 a)"', '"Test 1,500\\nPresence (RQ2a)\\nThresholds (RQ3)\\nEditing (secondary)"'), ('"Development\\n3,500\\nCalibration;\\nexploratory"', '"Development\\n3,500\\nCalibration\\n(RQ3)"'), ('"499 test images\\nwith an earlier\\nimage (prior outside\\nthe sample): E4 b, c"', '"499 test images\\nwith an earlier\\nimage (prior outside\\nthe sample): RQ1, RQ2a"'), ('"984 radiologist\\nboxes (880 images)\\n− 37 on test images\\n= 947 boxes: E3"', '"984 radiologist\\nboxes (880 images)\\n− 37 on test images\\n= 947: grounding"'), ('"Presence (E2)\\nCheXagent and MAIRA-2\\nagainst coded labels"', '"Presence (RQ2a)\\nCheXagent and MAIRA-2\\nagainst coded labels"'), ('"3,000 images\\nPresence (E2)"', '"3,000 images\\nPresence (RQ2a)\\nThresholds (RQ3)"'), ('"− 1 side conflict\\n− 16 bilateral\\n= 153 one-sided:\\nE1 laterality"', '"− 1 side conflict\\n− 16 bilateral\\n= 153 one-sided:\\nlaterality (RQ2b)"'), ('E1 laterality, E2 presence, E3 grounding,\\n"', 'Grounding uses the NIH boxes; laterality\\n"'), ('"E4 downstream (a: single image; b, c: prior + current, base and fine-tuned MedGemma)."', '"(RQ2b) uses VinDr-CXR. Internal analysis names are listed in Appendix S9."')]:
        assert flow_src.count(a_) == 1, a_
        flow_src = flow_src.replace(a_, b_)
    ns = dict(vars(X))
    exec(flow_src, ns)
    ns["flow_figure"](F["flow"])
    laterality_schematic(F["schematic"])
    results_rq1_rq2a(F["rq1_rq2a"])
    laterality_results(F["laterality"])
    radiologist_results(F["radiologist"])
    F["presence"], F["fusion"] = presence_chart(FIGV), fusion_chart(FIGV)
    X.calibration_figure(FIGV / "manuscript_calibration.png")
    d = JDoc()
    build(d, F)
    tidy_tables(d.d)
    out = ROOT / "logs" / f"manuscript_journal_ryai_v3_{STAMP}.docx"
    if out.exists():
        raise SystemExit(f"{out} already exists")
    d.save(out)
    print(f"{d.n_fig} figures, {d.n_tab} tables (supplement numbering) -> {out}")


if __name__ == "__main__":
    main()
