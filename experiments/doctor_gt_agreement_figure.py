"""Per-condition agreement of each radiologist with the reference report (GT), from the Summary tab of
doctor_responses.xlsx (section 4, columns 'GT vs Dr. F' and 'GT vs Dr. S').

Read-only on the workbook. Writes a new time-stamped PNG (300 dpi) + PDF to experiments/results/figures.
Dots = % of findings where the radiologist's verdict (present/absent, from scores 3-5 = correct,
1-2 = incorrect) matched the reference report; lines = 95% Wilson interval; n = findings compared.

    python -I experiments/doctor_gt_agreement_figure.py [--anon]
"""
import sys as _sys, pathlib as _pathlib  # noqa: E401
_root = str(_pathlib.Path(__file__).resolve().parents[1])  # repository root, for medrax.paths
_root in _sys.path or _sys.path.append(_root)
from medrax import paths as cxr_paths  # noqa: E402  machine-specific locations (see .env.example)
import math
import re
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import openpyxl

WORKBOOK = Path((cxr_paths.DATA + "/doctor_response/doctor_responses.xlsx"))
FIGS = Path(__file__).resolve().parent / "results" / "figures"
DOCS = [("GT vs Dr. F", "Dr. Franco", "#2f6db5", "o"), ("GT vs Dr. S", "Dr. Siddarth", "#d9822b", "s")]
ANON = "--anon" in sys.argv   # --anon: label the readers "Radiologist 1/2" instead of their names
if ANON:
    DOCS = [(k, n, c, m) for (k, _, c, m), n in zip(DOCS, ("Radiologist 1", "Radiologist 2"))]
SHORT = {"Consolidation / opacity / infiltrate": "Consolidation / opacity /\ninfiltrate"}


def read_table():
    ws = openpyxl.load_workbook(WORKBOOK, read_only=True, data_only=True)["Summary"]
    rows, head = [], None
    for r in ws.iter_rows(values_only=True):
        if r[0] == "Disorders":
            head = list(r)
            continue
        if head is not None:
            if not r[0] or str(r[0]).startswith("'-'"):
                break
            rows.append(dict(zip(head, r)))
    return head, rows


def parse(cell):
    m = re.match(r"(\d+)% \(of (\d+)\)", str(cell or ""))
    if not m:
        return None
    n = int(m.group(2))
    return round(int(m.group(1)) / 100 * n), n


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0, c - h), min(1, c + h)


def main():
    head, rows = read_table()
    cols = {key: next(h for h in head if h and h.startswith(key)) for key, *_ in DOCS}
    data = []
    for r in rows:
        vals = {key: parse(r[cols[key]]) for key, *_ in DOCS}
        data.append((r["Disorders"], vals))
    total = [d for d in data if d[0] == "All disorders"]
    per = [d for d in data if d[0] != "All disorders"]
    per.sort(key=lambda d: -sum(v[1] for v in d[1].values() if v))   # most findings first
    order = per + [("", {})] + total

    fig, ax = plt.subplots(figsize=(8.6, 7.0))
    ys = list(range(len(order)))[::-1]
    for y, (name, vals) in zip(ys, order):
        if not name:
            continue
        if name == "All disorders":
            ax.axhspan(y - 0.45, y + 0.45, color="#eef1f5", zorder=0)
        for j, (key, label, col, mk) in enumerate(DOCS):
            v = vals.get(key)
            yy = y + (0.17 if j == 0 else -0.17)
            if not v:
                ax.text(0.01, yy, "not scored", fontsize=7.5, color="#888", va="center")
                continue
            k, n = v
            lo, hi = wilson(k, n)
            ax.plot([lo, hi], [yy, yy], color=col, lw=2, alpha=0.55, solid_capstyle="round", zorder=2)
            ax.scatter([k / n], [yy], s=58 if name != "All disorders" else 80, color=col, marker=mk,
                       edgecolor="white", linewidth=1.5, zorder=3, clip_on=False)
            ax.text(1.03, yy, f"{k}/{n}", fontsize=8, color="#333", va="center",
                    transform=ax.get_yaxis_transform())
    ax.axvline(0.5, color="#999", lw=1, ls=":", zorder=1)
    ax.set_yticks(ys)
    labels = []
    for name, vals in order:
        t = SHORT.get(name, name if len(name) < 40 else "Other (4 findings)")
        labels.append(t)
    ax.set_yticks(ys, labels, fontsize=9)
    for t, (name, _) in zip(ax.get_yticklabels(), order):
        if name == "All disorders":
            t.set_fontweight("bold")
    ax.set_xlim(-0.025, 1.025)
    ax.set_xticks([0, .25, .5, .75, 1], ["0%", "25%", "50%", "75%", "100%"])
    ax.set_xlabel("Agreement with the reference report (% of findings with the same present/absent verdict)")
    ax.text(1.03, ys[0] + 0.55, "agreed / n", fontsize=8, color="#555", transform=ax.get_yaxis_transform())
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color="#e5e5e5", lw=0.8, zorder=0)
    ax.set_ylim(-0.7, len(order) - 0.3)
    hs = [plt.Line2D([], [], color=c, marker=m, lw=2, alpha=0.9, ms=7, markeredgecolor="white")
          for _, _, c, m in DOCS]
    ax.legend(hs, [l for _, l, _, _ in DOCS], loc="lower center", bbox_to_anchor=(0.45, 1.005), ncol=2,
              frameon=False, fontsize=9.5)
    fig.suptitle("Radiologist agreement with the reference report, per condition", fontsize=12.5,
                 fontweight="bold", x=0.02, ha="left", y=0.975)
    fig.text(0.02, 0.012,
             "Dot = % agreement; line = 95% Wilson interval; dotted line = 50%. A radiologist's verdict comes from their "
             "score of the model's statement\n(3-5 = present as stated, 1-2 = not). Few findings per condition: wide "
             "intervals, treat as rough. Emphysema and pleural thickening excluded.\nSource: doctor_responses.xlsx, "
             "Summary tab, section 4. The reference report is not a perfect truth.",
             fontsize=7.5, color="#555", va="bottom")
    fig.subplots_adjust(left=0.215, right=0.86, top=0.885, bottom=0.165)
    FIGS.mkdir(parents=True, exist_ok=True)
    stem = FIGS / f"doctor_gt_agreement_per_condition{'_anon' if ANON else ''}_{time.strftime('%Y%m%d-%H%M%S')}"
    for ext in (".png", ".pdf"):
        fig.savefig(stem.with_suffix(ext), dpi=300)
    print(stem)
    for name, vals in order:
        if name:
            print(f"  {name[:40]:40s}", {DOCS[i][1]: vals.get(k) for i, (k, *_) in enumerate(DOCS)})


if __name__ == "__main__":
    main()
