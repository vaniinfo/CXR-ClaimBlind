"""Score confidence intervals for every Evidence Engine v1.0 state likelihood ratio reported in the manuscript.

Read-only recalculation from committed readings; no model is run and no threshold is changed. States come from
the frozen runtime engine (NIH test v1.0 and VinDr) or from D3's own code (NIH test, original Platt-only rule of
D2). The pre-specified bootstrap intervals are copied from the committed reports for side-by-side display.
Interval method: asymptotic score interval for a ratio of two independent proportions (Koopman 1984;
Miettinen-Nurminen 1985 without the n/(n-1) factor), implemented and checked in evidence_engine_audit.py.

    .venv/Scripts/python -I experiments/engine_lr_intervals.py   -> results/engine_lr_score_intervals_<time>.md
"""
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
from medrax.evidence import EvidenceEngine  # noqa: E402
import evidence_engine_d3 as D3  # noqa: E402
from evidence_engine_audit import score_ratio  # noqa: E402

RES = HERE / "results"
OUT = RES / f"engine_lr_score_intervals_{time.strftime('%Y%m%d-%H%M%S')}.md"
SIX = ["cardiomegaly", "pleural effusion", "pneumothorax", "consolidation", "pulmonary edema", "atelectasis"]
# pre-specified bootstrap values as committed (point [lo-hi])
BOOT = {
    ("NIH D2", "SUPPORTING"): {"cardiomegaly": "15.1 [9.62–22.6]", "pleural effusion": "14.7 [11.1–19.8]",
                               "pneumothorax": "20.6 [9.02–36.3]", "consolidation": "16.4 [0.00–49.0]",
                               "pulmonary edema": "21.3 [7.27–41.4]", "atelectasis": "11.1 [7.77–15.8]"},
    ("NIH D2", "REFUTING"): {"cardiomegaly": "0.05 [0.00–0.16]", "pleural effusion": "0.19 [0.09–0.32]",
                             "pneumothorax": "0.33 [0.00–1.18]", "consolidation": "0.83 [0.00–2.79]",
                             "pulmonary edema": "0.00 [0.00–0.00]", "atelectasis": "0.12 [0.03–0.24]"},
    ("NIH v1.0", "REFUTING"): {"cardiomegaly": "0.05 [0.00–0.17]", "pleural effusion": "0.19 [0.08–0.32]",
                               "pneumothorax": "0.33 [0.00–1.15]", "consolidation": "not assigned",
                               "pulmonary edema": "0.00 [0.00–0.00]", "atelectasis": "0.04 [0.00–0.12]"},
    ("VinDr v1.0", "SUPPORTING"): {"cardiomegaly": "18.3 [15.3–22.5]", "pleural effusion": "94.8 [63.2–158.4]",
                                   "consolidation": "36.2 [14.2–74.0]"},
    ("VinDr v1.0", "REFUTING"): {"cardiomegaly": "0.00 [0.00–0.00]", "pleural effusion": "0.00 [0.00–0.00]",
                                 "consolidation": "not assigned"},
}


def fmt(x):
    if math.isinf(x):
        return "∞"
    return f"{x:.3f}" if x < 1 else (f"{x:.2f}" if x < 10 else f"{x:.1f}")


def row(setting, f, state, st, y):
    n1, n0 = int(y.sum()), int((1 - y).sum())
    k1, k0 = int(((st == state) & (y == 1)).sum()), int(((st == state) & (y == 0)).sum())
    if k1 + k0 == 0:
        return f"| {setting} | {f} | {state} | 0 / {n1} | 0 / {n0} | not assigned | – | – | – |"
    lr = (k1 / n1) / (k0 / n0)
    lo, hi = score_ratio(k1, n1, k0, n0)
    kind = "zero events (degenerate)" if k1 == 0 else ("sparse (≤ 3 positives)" if k1 <= 3 else "")
    return (f"| {setting} | {f} | {state} | {k1} / {n1} | {k0} / {n0} | {fmt(lr)} | {fmt(lo)}–{fmt(hi)} | "
            f"{BOOT.get((setting, state), {}).get(f, '–')} | {kind} |")


def main():
    eng = EvidenceEngine()
    ind_data, ind_split, nih_data, nih_split = D3.load_data()
    R = nih_data["random"]
    test_r = [i for i in sorted(R) if nih_split["random"][i] == "test"]
    dev_r = [i for i in sorted(R) if nih_split["random"][i] == "dev"]
    E, S = D3.E, D3.S
    nihp = json.loads((RES / "nih_frozen_dev_params.json").read_text(encoding="utf-8"))["findings"]
    indp = json.loads((RES / "frozen_dev_params.json").read_text(encoding="utf-8"))["findings"]
    ind_dev = [i for i in sorted(ind_data) if ind_split[i] == "dev"]
    rng = np.random.default_rng(E.SEED)
    src = {}
    for f in S.FINDINGS:              # D3 construction order and seed
        E.Source("Indiana", f, indp[f]["platt"], *D3.arr(ind_data, ind_dev, f), rng)
        src[f] = E.Source("NIH", f, nihp[f]["platt"], *D3.arr(R, dev_r, f), rng)
    bands = json.loads((RES / "nih_dev_empirical_bands.json").read_text(encoding="utf-8"))["findings"]

    L = ["# Evidence Engine v1.0: score confidence intervals for state likelihood ratios", "",
         f"Generated {time.strftime('%Y-%m-%d %H:%M')} by `experiments/engine_lr_intervals.py` (read-only). "
         "LR = P(state | positive) ÷ P(state | negative). Score interval for a ratio of two independent proportions "
         "(evaluation method used in the manuscript). Bootstrap: the pre-specified 2,000-sample image-level "
         "percentile interval as committed (D2: `evidence_engine_d1_d2.md`; v1.0 on NIH: `evidence_engine_d3.md`; "
         "VinDr: `vindr_external_validation.md`). The engine's thresholds were set with a different method "
         "(Platt refits and Clopper–Pearson bands on development data) and are unchanged.", "",
         "| Setting | Condition | State | Positives in state / positives | Negatives in state / negatives | LR | "
         "Score 95% CI | Pre-specified bootstrap (as committed) | Note |",
         "|---|---|---|---|---|---|---|---|---|"]
    for f in SIX:
        p = np.array([R[i][f][0] for i in test_r])
        y = np.array([R[i][f][1] for i in test_r])
        base, _, _ = D3.classify(src[f], p, 5.0, 0.2, bands[f]["bands"])
        v1 = np.array([eng.assess(f, float(v)).state for v in p], dtype=object)
        assert ((base == "SUPPORTING") == (v1 == "SUPPORTING")).all()
        L.append(row("NIH D2", f, "SUPPORTING", base, y))
        L.append(row("NIH D2", f, "REFUTING", base, y))
        L.append(row("NIH v1.0", f, "REFUTING", v1, y))
    vr = {}
    for ln in (RES / "vindr_readings.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(ln)
        if r["p_present"] is not None:
            vr.setdefault(r["finding"], []).append((r["p_present"], r["truth"]))
    for f in ("cardiomegaly", "pleural effusion", "consolidation"):
        p = np.array([a for a, _ in vr[f]])
        y = np.array([b for _, b in vr[f]])
        st = np.array([eng.assess(f, float(v)).state for v in p], dtype=object)
        L.append(row("VinDr v1.0", f, "SUPPORTING", st, y))
        L.append(row("VinDr v1.0", f, "REFUTING", st, y))
    L += ["", "NIH test: 1,500 random-sample images. VinDr: 3,000 images (Kaggle release of the VinDr-CXR training "
              "split); pneumothorax (15), atelectasis (10) and pulmonary edema (no class) not evaluable.", ""]
    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(OUT)


if __name__ == "__main__":
    main()
