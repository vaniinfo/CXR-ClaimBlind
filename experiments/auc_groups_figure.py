"""Grouped AUC figure: trained MedGemma alone vs trained MedGemma + CheXagent (NIH, 499 pairs).

Companion to the radiologist-score group figure. All numbers are parsed from
experiments/results/edv_trained.md and maira_vs_chexagent_all_conditions.md (frozen results);
nothing is recomputed. Output: new time-stamped PNG + PDF in experiments/results/figures/.

Usage: .venv/Scripts/python.exe experiments/auc_groups_figure.py
"""
import re
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

RES = Path(__file__).parent / "results"
SRC = RES / "edv_trained.md"
SRC_EXT = RES / "maira_vs_chexagent_all_conditions.md"


def parse_per_condition():
    rows = {}
    txt = SRC.read_text(encoding="utf-8").split("## Per condition (AUC)")[1]
    for line in txt.splitlines():
        if not line.startswith("| ") or line.startswith("| condition"):
            continue
        c = [x.strip() for x in line.strip("|").split("|")]
        name = re.sub(r"\s*\(fewer than 10 positives\)", "", c[0])
        pos, n = [int(x) for x in c[1].split("/")]
        rows[name] = dict(pos=pos, n=n, mg=float(c[2]), cx=float(c[3]), maira=float(c[6]))
    return rows


def parse_summary():
    t = SRC.read_text(encoding="utf-8")
    g = lambda pat: re.search(pat, t).groups()
    mg = g(r"\| Trained MedGemma alone \| ([\d.]+) \[([\d.]+)-([\d.]+)\]")
    cx = g(r"\| Trained \+ CheXagent A \| ([\d.]+) \[([\d.]+)-([\d.]+)\]")
    ma = g(r"\| Trained \+ MAIRA-2-L \| ([\d.]+) \[([\d.]+)-([\d.]+)\]")
    h3 = g(r"H3 \(primary\)[^|]*\| ([+\-][\d.]+) \[([+\-][\d.]+) to ([+\-][\d.]+)\] \| (\w+)")
    h3b = g(r"H3b[^|]*\| ([+\-][\d.]+) \[([+\-][\d.]+) to ([+\-][\d.]+)\] \| (\w+)")
    e = SRC_EXT.read_text(encoding="utf-8")
    ext = re.search(r"All conditions: (\d+) comparisons, supported (\d+)", e).groups()
    return mg, cx, ma, h3, h3b, ext


COL = {
    1: dict(dark="#1e9b73", light="#a6dcc8", bg="#e6f5ef"),
    2: dict(dark="#5048b8", light="#b7b3e6", bg="#ecebfa"),
    3: dict(dark="#b87318", light="#e8c99a", bg="#f9eedd"),
}
GROUPS = [
    (1, "Conditions generally assessable\non chest radiographs", "Radiologists largely agreed in our reader study",
     [("pulmonary edema", "Pulmonary edema", ""), ("atelectasis", "Atelectasis", ""),
      ("pleural effusion", "Pleural effusion", "MedGemma already strong"),
      ("consolidation", "Consolidation", ""), ("nodule", "Nodule", ""), ("mass", "Mass", ""),
      ("fibrosis", "Fibrosis", "")]),
    (2, "Conditions with important\nradiographic limitations", "CT is often more sensitive",
     [("emphysema", "Emphysema", "MedGemma never stated it"),
      ("pleural thickening", "Pleural thickening", "MedGemma never stated it")]),
    (3, "Conditions with substantial interpretive\nor technical variability", "Radiologists often disagreed in our reader study",
     [("cardiomegaly", "Cardiomegaly", ""), ("pneumothorax", "Pneumothorax", ""),
      ("infiltration", "Infiltration", "Vague NIH label"),
      ("pneumonia", "Pneumonia", "Needs clinical history"),
      (None, "Low lung volumes", "Not labelled in NIH; no AUC")]),
]


def main():
    rows = parse_per_condition()
    mg, cx, ma, h3, h3b, ext = parse_summary()

    W, H = 20.0, 11.45
    fig = plt.figure(figsize=(W, H), dpi=110)
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(H, 0); ax.axis("off")
    F = "DejaVu Sans"

    pw, gap, x0, top, ph = 6.3, 0.25, 0.25, 0.25, 7.2
    rh = 0.72
    for gi, (g, title, sub, conds) in enumerate(GROUPS):
        c = COL[g]; px = x0 + gi * (pw + gap)
        ax.add_patch(FancyBboxPatch((px, top), pw, ph, boxstyle="round,pad=0,rounding_size=0.15",
                                    fc=c["bg"], ec=c["dark"], lw=2))
        ax.add_patch(FancyBboxPatch((px, top), pw, 1.45, boxstyle="round,pad=0,rounding_size=0.15",
                                    fc=c["dark"], ec=c["dark"], lw=2))
        ax.add_patch(Rectangle((px, top + 1.2), pw, 0.25, fc=c["dark"], ec="none"))
        ax.text(px + 0.2, top + 0.25, f"Group {g}", color="white", fontsize=11, weight="bold", family=F, va="center")
        ax.text(px + 0.2, top + 0.72, title, color="white", fontsize=14.5, weight="bold", family=F, va="center", linespacing=1.25)
        ax.text(px + 0.2, top + 1.25, sub, color="white", fontsize=11, family=F, va="center")
        hy = top + 1.75
        bx, bw = px + 3.55, 1.85
        ax.text(px + 0.2, hy, "Condition (NIH positives)", fontsize=10, color="#444", family=F, va="center")
        ax.text(px + 2.62, hy, "Change", fontsize=10, color="#444", family=F, va="center")
        ax.add_patch(Rectangle((bx, hy - 0.07), 0.14, 0.14, fc=c["dark"]))
        ax.text(bx + 0.2, hy, "MedGemma", fontsize=10, color="#444", family=F, va="center")
        ax.add_patch(Rectangle((bx + 1.2, hy - 0.07), 0.14, 0.14, fc=c["light"]))
        ax.text(bx + 1.4, hy, "+ CheXagent", fontsize=10, color="#444", family=F, va="center")
        for ri, (key, label, note) in enumerate(conds):
            y = hy + 0.35 + ri * rh
            if key is None:
                ax.text(px + 0.2, y + 0.18, label, fontsize=14, family=F, va="center", color="#777")
                ax.text(px + 0.2, y + 0.47, note, fontsize=9.5, family=F, va="center", color="#777")
                continue
            r = rows[key]; d = r["cx"] - r["mg"]
            few = r["pos"] < 10
            if d >= 0.10:
                ax.add_patch(FancyBboxPatch((px + 0.1, y + 0.02), pw - 0.2, rh - 0.08,
                                            boxstyle="round,pad=0,rounding_size=0.08", fc="white", ec=c["dark"], lw=1.6))
            ax.text(px + 0.2, y + 0.2, f"{label} ({r['pos']})", fontsize=13, family=F, va="center")
            n2 = "; ".join(x for x in [("Few cases" if few else ""), note] if x)
            if n2:
                ax.text(px + 0.2, y + 0.48, n2, fontsize=9.5, family=F, va="center", color="#555")
            badge = f"{d:+.2f}"
            ax.add_patch(FancyBboxPatch((px + 2.62, y + 0.1), 0.8, 0.27, boxstyle="round,pad=0,rounding_size=0.13",
                                        fc="white", ec=c["dark"] if d > 0 else "#999", lw=1.4,
                                        ls="-" if d > 0 else "--"))
            ax.text(px + 3.02, y + 0.235, badge, fontsize=10.5, weight="bold", family=F, ha="center", va="center",
                    color=c["dark"] if d > 0 else "#777")
            for k, (v, fc) in enumerate([(r["mg"], c["dark"]), (r["cx"], c["light"])]):
                yy = y + 0.1 + k * 0.27
                ax.add_patch(Rectangle((bx, yy), bw, 0.19, fc="white", ec="#ccc", lw=0.8))
                ax.add_patch(Rectangle((bx, yy), bw * v, 0.19, fc=fc, ec="none"))
                ax.text(bx + bw + 0.12, yy + 0.095, f"{v:.2f}", fontsize=12, family=F, va="center",
                        weight="bold" if k == 0 else "normal")
            ax.plot([bx + bw * 0.5] * 2, [y + 0.06, y + 0.6], ls=(0, (2, 2)), color="#222", lw=1)
            if d >= 0.10:
                ax.text(px + pw - 0.25, y + 0.47, "▲", fontsize=10, color=c["dark"], ha="center", va="center")
        if g == 2:
            ax.text(px + 0.2, hy + 0.35 + 2 * rh + 0.3,
                    "CheXagent ranked NIH-labelled cases well here, but NIH labels\n"
                    "come from reports that may draw on CT or history. In our reader\n"
                    "study, radiologists rated these findings lower. AUC against\n"
                    "report labels does not show that the X-ray alone is sufficient.",
                    fontsize=10.5, color=c["dark"], family=F, va="top", linespacing=1.4)

    # summary box
    by = top + ph + 0.25
    ax.add_patch(FancyBboxPatch((0.25, by), W - 0.5, 2.2, boxstyle="round,pad=0,rounding_size=0.15",
                                fc="#f2efe9", ec="#999", lw=1.2))
    ax.text(0.5, by + 0.32, "Automated check against NIH labels: does adding CheXagent raise MedGemma's AUC?",
            fontsize=15, weight="bold", family=F, va="center")
    lines = [
        ("Overall:", "#222",
         f"mean AUC {mg[0]} → {cx[0]} (+{float(h3[0][1:]):.3f}, 95% CI {h3[1]} to {h3[2]}); pre-specified primary hypothesis {h3[3]}. "
         f"499 NIH pairs, 9 conditions with ≥10 positives."),
        ("Vs MAIRA-2:", "#222",
         f"CheXagent was the better checker: MedGemma + MAIRA-2 mean AUC {ma[0]}; difference {h3b[0]} (95% CI {h3b[1]} to {h3b[2]}), {h3b[3]}."),
        ("Standalone:", "#222",
         f"on NIH (1,500), Indiana (544) and VinDr (3,000), CheXagent's AUC was higher than MAIRA-2's in {ext[1]} of {ext[0]} "
         f"pre-specified comparisons; none favoured MAIRA-2."),
        ("No gain:", "#222",
         "pneumonia (4 positives) fell 0.72 → 0.67; edema and effusion changed little because MedGemma was already strong."),
    ]
    for i, (lab, col, txt) in enumerate(lines):
        yy = by + 0.78 + i * 0.37
        ax.text(0.5, yy, lab, fontsize=12, weight="bold", family=F, va="center", color=col)
        ax.text(2.0, yy, txt, fontsize=12, family=F, va="center")

    fy = by + 2.45
    foot = [
        "AUC = how often a score ranks an image with the condition above one without it (0.5 = chance, dashed line; 1.0 = perfect). Change = (+ CheXagent) minus MedGemma alone. Outlined rows with ▲ = gain of at least 0.10.",
        "MedGemma alone is scored from its report text (stated / possible / not stated), which limits its AUC. '+ CheXagent' = average of the MedGemma score and CheXagent's percentile (pre-specified). Few cases = fewer than 10 NIH positives; treat with caution.",
        "Limitations: NIH labels are text-mined from reports, not radiologist reads; CheXagent probably saw NIH images in training, which may inflate its results; prior report and indication were placeholders on NIH.",
    ]
    for i, t in enumerate(foot):
        ax.text(0.25, fy + i * 0.28, t, fontsize=9.6, family=F, va="center", color="#333")
    ax.text(0.25, fy + 3 * 0.28, "Groups are carried over from the radiologist-score figure for comparison; they are an exploratory interpretation, "
            "not a ranking of chest radiograph diagnostic reliability.", fontsize=9.6, weight="bold", family=F, va="center")

    out = RES / "figures"; out.mkdir(exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    for ext_ in ("png", "pdf"):
        p = out / f"auc_groups_medgemma_chexagent_nih_{stamp}.{ext_}"
        fig.savefig(p, dpi=110 if ext_ == "png" else None)
        print(p)


if __name__ == "__main__":
    main()
