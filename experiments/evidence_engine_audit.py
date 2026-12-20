"""Read-only statistical and reproducibility audit of the frozen Evidence Engine v1.0 held-out evaluation.

Recomputes, from the committed readings, every state the frozen runtime engine (medrax/evidence/engine.py,
bundle evidence_engine_v1.0.json, checksums verified on load) assigns on the NIH test split (random part,
1,500 images), and compares the counts with results/evidence_engine_d1_d2.md and results/evidence_engine_d3.md.
Reproduces D3's REFUTING bootstrap with D3's own resample draws, then adds sensitivity intervals that remain
valid with zero events. Checks patient disjointness and the provenance of the frozen files.

Nothing frozen is changed: no threshold, parameter, reading, or earlier report. No model is run.
Writes a new time-stamped report; never overwrites.

    .venv/Scripts/python -I experiments/evidence_engine_audit.py
"""
import sys as _sys, pathlib as _pathlib  # noqa: E401
_root = str(_pathlib.Path(__file__).resolve().parents[1])  # repository root, for medrax.paths
_root in _sys.path or _sys.path.append(_root)
from medrax import paths as cxr_paths  # noqa: E402  machine-specific locations (see .env.example)
import hashlib
import json
import math
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
from scipy.stats import beta, chi2

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT), str(HERE)]
from medrax.evidence import EvidenceEngine  # noqa: E402
import ppresent_nih as N  # noqa: E402

RES = HERE / "results"
OUT = RES / f"evidence_engine_audit_final_{time.strftime('%Y%m%d-%H%M%S')}.md"
SIX = ["cardiomegaly", "pleural effusion", "pneumothorax", "consolidation", "pulmonary edema", "atelectasis"]
SEED, N_BOOT = 20260927, 2000           # as in evidence_engine_d1_d2.py / evidence_engine_d3.py
STATES = ["SUPPORTING", "UNCERTAIN", "REFUTING", "INSUFFICIENT DATA"]
REASONS = ["SUPPORTING", "WEAK_EVIDENCE", "REFUTING_NOT_EMPIRICALLY_CONFIRMED", "REFUTING", "OUTSIDE_SUPPORT",
           "FEW_DEV_POSITIVES"]
DATA_ENTRY = Path((cxr_paths.DATA + "/chestxray14/Data_Entry_2017_v2020.csv"))


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()


# ---------------------------------------------------------------- interval methods
def cp_lo(k, n, a=0.025):
    return 0.0 if k <= 0 else float(beta.ppf(a, k, n - k + 1))


def cp_hi(k, n, a=0.025):
    return 1.0 if k >= n else float(beta.ppf(1 - a, k + 1, n - k))


def cp_ratio(k1, n1, k0, n0):
    """Conservative ratio bounds from Clopper-Pearson limits of each proportion (the method pre-specified in
    evidence_engine_d3_design.md for the development bands). Each side uses 97.5% one-sided limits, so each
    bound alone has >= 97.5% coverage and the two-sided interval >= 95%."""
    lo = cp_lo(k1, n1) / cp_hi(k0, n0)
    hi = cp_hi(k1, n1) / cp_lo(k0, n0) if cp_lo(k0, n0) > 0 else math.inf
    return lo, hi


def score_ratio(k1, n1, k0, n0, level=0.95):
    """Asymptotic score (Koopman / Miettinen-Nurminen without the n/(n-1) factor) interval for p1/p0.
    Defined when k1 = 0 (lower bound 0) and when k0 = 0 (upper bound infinite)."""
    crit = chi2.ppf(level, 1)
    x1, x0 = k1 / n1, k0 / n0

    def stat(theta):
        # restricted MLE of p0 under p1 = theta * p0 (Miettinen & Nurminen 1985, eq. for the ratio)
        a = (n1 + n0) * theta
        b = -(n1 * theta + k1 + n0 + k0 * theta)
        c = k1 + k0
        disc = max(b * b - 4 * a * c, 0.0)
        p0 = (-b - math.sqrt(disc)) / (2 * a)
        p1 = theta * p0
        var = p1 * (1 - p1) / n1 + theta ** 2 * p0 * (1 - p0) / n0
        if var <= 0:
            return math.inf
        return (x1 - theta * x0) ** 2 / var - crit

    est = (x1 / x0) if x0 > 0 else math.inf
    if k1 == 0:
        lo = 0.0
    else:
        hi_t = est if math.isfinite(est) else 1e9
        lo = brentq(stat, 1e-12, hi_t * (1 - 1e-12)) if stat(1e-12) > 0 else 0.0
    if k0 == 0:
        hi = math.inf
    else:
        lo_t = max(est, 1e-12)
        hi = brentq(stat, lo_t * (1 + 1e-12) + 1e-15, 1e9)
    return lo, hi


def boot_lr(state_arr, y, bidx, state):
    """D2/D3's state_lr and percentile CI, reproduced exactly (NaN resamples dropped; LR capped at 1e6)."""
    vals = []
    for b in bidx:
        s, yy = state_arr[b], y[b]
        pos, neg = yy == 1, yy == 0
        if not pos.any() or not neg.any():
            vals.append(math.nan)
            continue
        tp, fp = (s[pos] == state).mean(), (s[neg] == state).mean()
        vals.append((1e6 if tp > 0 else math.nan) if fp == 0 else tp / fp)
    v = np.array(vals, float)
    n_nan = int(np.isnan(v).sum())
    v = v[~np.isnan(v)]
    return (float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5)), n_nan,
            int((v == 0).sum()), len(v))


def f2(x):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "–"
    if math.isinf(x):
        return "∞"
    return f"{x:.2f}" if x < 10 else f"{x:.1f}"


# ---------------------------------------------------------------- main
def main():
    eng = EvidenceEngine()                          # verifies the frozen bundle checksums
    bundle = json.loads((ROOT / "medrax/evidence/evidence_engine_v1.0.json").read_text(encoding="utf-8"))
    P = bundle["engines"]["primary"]["findings"]
    edges = bundle["band_edges"]
    data, _ = N.load_readings()
    split = json.loads((RES / "split_nih_70_30.json").read_text(encoding="utf-8"))
    R, Sup = data["random"], data["supplement"]
    test_r = [i for i in sorted(R) if split["random"][i] == "test"]
    dev_r = [i for i in sorted(R) if split["random"][i] == "dev"]
    test_s = [i for i in sorted(Sup) if split["supplement"][i] == "test"]
    dev_s = [i for i in sorted(Sup) if split["supplement"][i] == "dev"]

    L = [f"# Evidence Engine v1.0: held-out evaluation audit ({time.strftime('%Y-%m-%d')})", "",
         "Read-only audit by `experiments/evidence_engine_audit.py`. No threshold, parameter, reading, or earlier "
         "report was changed, and no model was run.", ""]

    # ---- 0. provenance
    files = {
        "Engine bundle": "medrax/evidence/evidence_engine_v1.0.json",
        "Engine specification": "medrax/evidence/EVIDENCE_ENGINE_V1.md",
        "Runtime": "medrax/evidence/engine.py",
        "D1/D2 protocol": "experiments/evidence_engine_design.md",
        "D1/D2 script": "experiments/evidence_engine_d1_d2.py",
        "D1/D2 report": "experiments/results/evidence_engine_d1_d2.md",
        "D3 protocol": "experiments/evidence_engine_d3_design.md",
        "D3 script": "experiments/evidence_engine_d3.py",
        "D3 empirical bands": "experiments/results/nih_dev_empirical_bands.json",
        "D3 report": "experiments/results/evidence_engine_d3.md",
        "NIH Platt parameters": "experiments/results/nih_frozen_dev_params.json",
        "NIH split": "experiments/results/split_nih_70_30.json",
        "NIH readings": "experiments/results/ppresent_nih.jsonl",
    }
    L += ["## 0. Provenance", "", "| Item | File | First commit | Last commit | SHA-256 (12) |", "|---|---|---|---|---|"]
    for k, f in files.items():
        log = git("log", "--format=%h %ad", "--date=format:%Y-%m-%d %H:%M", "--", f).splitlines()
        L.append(f"| {k} | `{f}` | {log[-1] if log else '–'} | {log[0] if log else '–'} | {sha(ROOT / f)[:12]} |")
    prov = git("log", "-1", "--format=%h %ad %s", "--date=format:%Y-%m-%d %H:%M", "cda34fe")
    L += ["", f"Provisional cut-offs for the other 7 conditions: first commit `{prov}`.",
          f"Engine bundle commits: {len(git('log', '--format=%h', '--', files['Engine bundle']).splitlines())} "
          "(unchanged since it was frozen). Checksums verified on load by the runtime.", ""]

    # ---- 1. exact boundaries
    L += ["## 1. Exact decision boundaries (frozen bundle, primary rule 5 / 0.2)", "",
          "Runtime rule (engine.py): INSUFFICIENT if dev positives < 20 or p outside [p_min, p_max]; else "
          "SUPPORTING if p ≥ p_support; else REFUTING if p ≤ p_refute **and** the development band containing p "
          "has empirical upper bound ≤ 0.2 (band = edges[i] ≤ p < edges[i+1]); else UNCERTAIN.", "",
          "| Condition | Dev positives | p_support (≥) | p_refute, Platt (≤) | Bands confirming refutation | "
          "Effective refuting region | Calibrated range [p_min, p_max] |", "|---|---|---|---|---|---|---|"]
    eff = {}
    for f in SIX:
        c = P[f]["cutpoints"]["primary 5 / 0.2"]
        bands = P[f]["empirical_bands"]
        ok = [i for i, b in enumerate(bands) if b["uci"] is not None and b["uci"] <= c["refute_lr"]]
        okb = ", ".join(f"[{edges[i]:g}, {edges[i + 1]:g})" for i in ok) or "none"
        pr, pmin = c["p_refute"], P[f]["support"]["p_min"]
        if pr is None or not ok or 0 not in ok:
            region = "none"
        else:
            j = 0
            while j + 1 in ok:
                j += 1
            top = edges[j + 1]
            region = (f"{pmin:g} ≤ p ≤ {pr:.7f}" if pr < top else f"{pmin:g} ≤ p < {top:g}")
        eff[f] = region
        L.append(f"| {f} | {P[f]['dev_positives']} | {c['p_support']:.7f} | "
                 f"{'–' if pr is None else f'{pr:.7f}'} | {okb} | {region} | "
                 f"[{pmin:g}, {P[f]['support']['p_max']:g}] |")
    # readings precision
    ps = np.array([R[i][f][0] for i in test_r for f in SIX])
    dec = max(len(f"{v:.10f}".rstrip("0").split(".")[1]) for v in ps)
    L += ["", f"Recorded p_present on the test images has at most {dec} decimal places "
              f"(smallest non-zero value {ps[ps > 0].min():g}). Boundaries finer than this cannot be "
              "distinguished in practice; e.g. a refuting limit of 0.0006 admits only p = 0.000.", ""]

    # ---- 3/6/8. state counts with the runtime engine
    L += ["## 2. State counts on the NIH test split, random part (n = 1,500), frozen runtime engine", "",
          "| Condition | Pos / neg | SUPPORTING (pos / neg) | UNCERTAIN: weak (pos / neg) | "
          "UNCERTAIN: refuting not confirmed (pos / neg) | REFUTING (pos / neg) | INSUFFICIENT: outside range "
          "(pos / neg) | Total |", "|---|---|---|---|---|---|---|---|"]
    rec = {}
    for f in SIX:
        p = np.array([R[i][f][0] for i in test_r])
        y = np.array([R[i][f][1] for i in test_r])
        ev = [eng.assess(f, float(v)) for v in p]
        st = np.array([e.state for e in ev], dtype=object)
        st = np.where(st == "UNCERTAIN", "UNCERTAIN", st)
        rs = np.array([e.reason for e in ev], dtype=object)
        rec[f] = (p, y, st, rs)
        cell = lambda r: f"{int(((rs == r) & (y == 1)).sum())} / {int(((rs == r) & (y == 0)).sum())}"
        L.append(f"| {f} | {int(y.sum())} / {int((1 - y).sum())} | {cell('SUPPORTING')} | {cell('WEAK_EVIDENCE')} | "
                 f"{cell('REFUTING_NOT_EMPIRICALLY_CONFIRMED')} | {cell('REFUTING')} | {cell('OUTSIDE_SUPPORT')} | "
                 f"{len(y)} |")
    L += ["", "No case was classified FEW_DEV_POSITIVES (all six conditions have ≥ 20 development positives).", ""]

    # reconciliation with D3 internal-reason percentages and D2/D3 coverage
    d3 = (RES / "evidence_engine_d3.md").read_text(encoding="utf-8")
    sec = d3.split("## Internal reasons")[1].split("\n## ")[0]
    rows = {ln.split("|")[1].strip(): [c.strip() for c in ln.split("|")[2:-1]]
            for ln in sec.splitlines() if ln.startswith("| ") and "Finding" not in ln}
    L += ["## 3. Reconciliation with the committed reports", "",
          "Recomputed share = count / 1,500, rounded to 0.1%, versus `evidence_engine_d3.md` (Internal reasons). "
          "D3 order: SUPPORTING, REFUTING, WEAK_EVIDENCE, REFUTING_NOT_EMPIRICALLY_CONFIRMED, OUTSIDE_SUPPORT, "
          "FEW_DEV_POSITIVES.", "", "| Condition | Recomputed (counts) | Reported (D3) | Match |", "|---|---|---|---|"]
    order = ["SUPPORTING", "REFUTING", "WEAK_EVIDENCE", "REFUTING_NOT_EMPIRICALLY_CONFIRMED", "OUTSIDE_SUPPORT",
             "FEW_DEV_POSITIVES"]
    all_match = True
    for f in SIX:
        rs = rec[f][3]
        cnt = [int((rs == r).sum()) for r in order]
        mine = [f"{c / 1500:.1%}" for c in cnt]
        rep = rows.get(f, [])
        m = mine == rep
        all_match &= m
        L.append(f"| {f} | " + ", ".join(f"{c} ({s})" for c, s in zip(cnt, mine)) + f" | {', '.join(rep)} | "
                 f"{'yes' if m else '**no**'} |")
    L += ["", f"All six rows match: {'yes' if all_match else 'NO'}.", ""]

    # ---- 4/5. LR and intervals
    rng_test = np.random.default_rng(SEED + 3)    # D3: first draw set = primary comparison
    bidx = [rng_test.integers(0, len(test_r), len(test_r)) for _ in range(N_BOOT)]
    L += ["## 4. Observed likelihood ratios and confidence intervals", "",
          "Observed LR for a state = (positives in state / all positives) ÷ (negatives in state / all negatives). "
          "Pre-specified CI: 2,000-sample image-level percentile bootstrap (D2/D3). The bootstrap for REFUTING is "
          "reproduced here with D3's own resample draws (seed 20260927 + 3). For SUPPORTING, D2's draws depend on "
          "the order of earlier random calls, so the same bootstrap is re-run with D3's draws; small differences "
          "from D2 in the last digit are expected.", "",
          "Sensitivity intervals (not pre-specified, added in this audit): (a) asymptotic score interval for a ratio "
          "of two independent proportions (Koopman 1984; Miettinen & Nurminen 1985 without the n/(n−1) factor); "
          "(b) conservative Clopper–Pearson ratio bounds, the method pre-specified in the D3 protocol for the "
          "development bands. Both stay valid when no positive falls in the state.", "",
          "| Condition | State | Pos in state / pos | Neg in state / neg | Observed LR | Bootstrap 95% CI "
          "(resamples with LR = 0 / used) | Score 95% CI | Clopper–Pearson 95% CI |", "|---|---|---|---|---|---|---|---|"]
    lrtab = {}
    for f in SIX:
        p, y, st, rs = rec[f]
        npos, nneg = int(y.sum()), int((1 - y).sum())
        for s in ("SUPPORTING", "REFUTING"):
            k1, k0 = int(((st == s) & (y == 1)).sum()), int(((st == s) & (y == 0)).sum())
            if k1 + k0 == 0:
                L.append(f"| {f} | {s} | 0 / {npos} | 0 / {nneg} | not applicable (state never assigned) | – | – | – |")
                lrtab[(f, s)] = None
                continue
            lr = (k1 / npos) / (k0 / nneg) if k0 else math.inf
            blo, bhi, nnan, nzero, nused = boot_lr(st, y, bidx, s)
            slo, shi = score_ratio(k1, npos, k0, nneg)
            clo, chi_ = cp_ratio(k1, npos, k0, nneg)
            lrtab[(f, s)] = dict(k1=k1, npos=npos, k0=k0, nneg=nneg, lr=lr, boot=(blo, bhi), score=(slo, shi),
                                 cp=(clo, chi_))
            L.append(f"| {f} | {s} | {k1} / {npos} | {k0} / {nneg} | {f2(lr)} | {f2(blo)}–{f2(bhi)} "
                     f"({nzero} / {nused}) | {f2(slo)}–{f2(shi)} | {f2(clo)}–{f2(chi_)} |")
    L.append("")

    # ---- 7. fallback rule
    src = (HERE / "evidence_engine_d1_d2.py").read_text(encoding="utf-8") + \
        (HERE / "evidence_engine_d3.py").read_text(encoding="utf-8") + \
        (ROOT / "medrax/evidence/engine.py").read_text(encoding="utf-8")
    uses_half = ">= 0.5" in src or "< 0.5" in src
    L += ["## 5. Operational fallback rule", "",
          f"The 0.5 fallback (p ≥ 0.5 supporting, p < 0.5 against, used only by the review tool for scores outside "
          f"the calibrated range) appears in the D2/D3 scripts or the runtime: {'yes' if uses_half else 'no'}. "
          "In the evaluation, scores outside the calibrated range are INSUFFICIENT DATA (Section 2) and are not "
          "counted as supporting or refuting.", ""]

    # ---- 9. patient disjointness
    import csv
    pid = {}
    with open(DATA_ENTRY, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            pid[r["Image Index"]] = r["Patient ID"]
    groups = {"dev random": dev_r, "test random": test_r, "dev supplement": dev_s, "test supplement": test_s}
    pats = {g: {pid[Path(i).name] for i in ims} for g, ims in groups.items()}
    L += ["## 6. Patient disjointness (NIH)", "", "| Group | Images | Patients |", "|---|---|---|"]
    for g, ims in groups.items():
        L.append(f"| {g} | {len(ims)} | {len(pats[g])} |")
    L += ["", "| Pair of groups | Shared patients |", "|---|---|"]
    gl = list(groups)
    for a in range(len(gl)):
        for b in range(a + 1, len(gl)):
            L.append(f"| {gl[a]} – {gl[b]} | {len(pats[gl[a]] & pats[gl[b]])} |")
    L.append("")

    # ---- 6b. priors of the 499 pairs and the 20 NIH radiologist-review pairs
    allimg = {g: set(Path(i).name for i in ims) for g, ims in groups.items()}
    pairs = json.loads((RES / "edv_long_pairs.json").read_text(encoding="utf-8"))
    priors = {p_["prior"] for p_ in pairs}
    currents = {p_["current"] for p_ in pairs}
    L += ["### 499 longitudinal pairs", "",
          f"- Current images in the random test split: {len(currents & allimg['test random'])} of {len(currents)}.",
          f"- Prior images in any of the four groups: {sum(len(priors & allimg[g]) for g in groups)} of {len(priors)}.",
          f"- Prior-image patients also in development (random or supplement): "
          f"{len({pid[i] for i in priors} & (pats['dev random'] | pats['dev supplement']))}; in test supplement: "
          f"{len({pid[i] for i in priors} & pats['test supplement'])} "
          "(each prior belongs, by design, to the same patient as its test-split current image).", ""]
    try:
        import openpyxl
        wb = openpyxl.load_workbook((cxr_paths.DATA + r"/doctor_response/doctor_responses.xlsx"), read_only=True,
                                    data_only=True)
        rows_ = list(wb["All rows"].iter_rows(values_only=True))
        H = rows_[0]
        rv = {(r[H.index("Prior image")], r[H.index("Current image")]) for r in rows_[1:]
              if r[0] and r[H.index("Dataset")] == "NIH ChestX-ray14"}
        rv_imgs = {x for pr in rv for x in pr}
        rv_p = {pid[i] for i in rv_imgs if i in pid}
        loc = {g: len(rv_imgs & allimg[g]) for g in groups}
        L += ["### NIH radiologist-review pairs", "",
              f"- NIH pairs in the review workbook: {len(rv)} ({len(rv_imgs)} images, {len(rv_p)} patients).",
              "- Review images found in each group: " + ", ".join(f"{g} {n}" for g, n in loc.items()) +
              f"; in the 499-pair list: {len(rv_imgs & (priors | currents))}.",
              "- Review patients in each group: " + ", ".join(f"{g} {len(rv_p & pats[g])}" for g in groups) + ".",
              ""]
    except Exception as e:  # workbook not available
        L += [f"NIH review workbook not checked: {e}", ""]

    # ---- 7. interval method check (VinDr refuting, counts from the committed readings)
    from scipy.optimize import minimize_scalar

    def score_brute(k1, n1, k0, n0, level=0.95):
        """Independent check of score_ratio: restricted MLE found numerically, boundary by bisection."""
        crit = chi2.ppf(level, 1)

        def stat(theta):
            def nll(p0):
                p1 = theta * p0
                return -(k1 * math.log(max(p1, 1e-300)) + (n1 - k1) * math.log(max(1 - p1, 1e-300))
                         + k0 * math.log(max(p0, 1e-300)) + (n0 - k0) * math.log(max(1 - p0, 1e-300)))
            p0 = minimize_scalar(nll, bounds=(1e-12, min(1.0, 1 / theta) - 1e-12), method="bounded",
                                 options={"xatol": 1e-14}).x
            p1 = theta * p0
            return (k1 / n1 - theta * k0 / n0) ** 2 / (p1 * (1 - p1) / n1 + theta ** 2 * p0 * (1 - p0) / n0) - crit
        est = (k1 / n1) / (k0 / n0)
        lo = 0.0 if k1 == 0 else brentq(stat, 1e-9, est)
        hi = brentq(stat, max(est, 1e-9) * (1 + 1e-9) + 1e-12, 50.0)
        return lo, hi

    vr = {}
    for ln in (RES / "vindr_readings.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(ln)
        if r["p_present"] is not None:
            vr.setdefault(r["finding"], []).append((r["p_present"], r["truth"]))
    engines = {"NIH (primary)": eng, "Indiana (comparator)": EvidenceEngine(engine="comparator")}
    L += ["## 7. Interval method check: VinDr REFUTING (counts recomputed from `vindr_readings.jsonl`)", "",
          "The likelihood ratio of a state is a ratio of two independent proportions: "
          "P(state | positive) ÷ P(state | negative). An interval for it must carry the uncertainty of both. "
          "The table compares (i) an interval for the false-refutation proportion alone (numerator only; not an "
          "LR interval), (ii) the score interval for the ratio (closed form), (iii) the same score interval found "
          "numerically (independent check), and (iv) the Clopper–Pearson ratio bounds (both proportions).", "",
          "| Condition | Engine | Positives refuted / positives | Negatives refuted / negatives | (i) proportion only, "
          "95% upper | (ii) score, closed form | (iii) score, numerical | (iv) Clopper–Pearson ratio |",
          "|---|---|---|---|---|---|---|---|"]
    for f in ("cardiomegaly", "pleural effusion"):
        p = np.array([a for a, _ in vr[f]])
        y = np.array([b for _, b in vr[f]])
        for en, e_ in engines.items():
            st = np.array([e_.assess(f, float(v)).state for v in p], dtype=object)
            k1, k0 = int(((st == "REFUTING") & (y == 1)).sum()), int(((st == "REFUTING") & (y == 0)).sum())
            n1, n0 = int(y.sum()), int((1 - y).sum())
            a, b = score_ratio(k1, n1, k0, n0)
            c, d = score_brute(k1, n1, k0, n0)
            e1, e2 = cp_ratio(k1, n1, k0, n0)
            L.append(f"| {f} | {en} | {k1} / {n1} | {k0} / {n0} | {cp_hi(k1, n1):.4f} | {a:.4f}–{b:.4f} | "
                     f"{c:.4f}–{d:.4f} | {e1:.4f}–{e2:.4f} |")
    L.append("")

    # ---- 8. zero-event and degenerate intervals across NIH (both Platt sources) and VinDr (both engines)
    import re
    import evidence_engine_d3 as D3
    E, S_ = D3.E, D3.S
    ind_data, ind_split, nih_data, _ = D3.load_data()
    indiana = json.loads((RES / "frozen_dev_params.json").read_text(encoding="utf-8"))["findings"]
    nihp = json.loads((RES / "nih_frozen_dev_params.json").read_text(encoding="utf-8"))["findings"]
    ind_dev = [i for i in sorted(ind_data) if ind_split[i] == "dev"]
    rng = np.random.default_rng(E.SEED)
    srcs = {}
    for f in S_.FINDINGS:      # same construction order and seed as D2/D3
        srcs[("Indiana", f)] = E.Source("Indiana", f, indiana[f]["platt"], *D3.arr(ind_data, ind_dev, f), rng)
        srcs[("NIH", f)] = E.Source("NIH", f, nihp[f]["platt"], *D3.arr(R, dev_r, f), rng)
    bands = json.loads((RES / "nih_dev_empirical_bands.json").read_text(encoding="utf-8"))["findings"]
    both = {**R, **Sup}

    cell_re = re.compile(r"([\d.]+)%, (≥?[\d.]+) \[([\d.]+)–([\d.]+)\]")

    def parse_table(text, header_start, ncols):
        sec = text.split(header_start, 1)[1].split("\n#", 1)[0]
        return [[c.strip().strip("*") for c in ln.split("|")[1:-1]] for ln in sec.splitlines()
                if ln.startswith("| ") and not ln.startswith("| Finding") and len(ln.split("|")) - 2 == ncols]

    def rep(cell):
        m = cell_re.search(cell)
        return None if not m else (float(m.group(2).lstrip("≥")), float(m.group(3)), float(m.group(4)))

    d2txt = (RES / "evidence_engine_d1_d2.md").read_text(encoding="utf-8")
    d3txt = (RES / "evidence_engine_d3.md").read_text(encoding="utf-8")
    vtxt = (RES / "vindr_external_validation.md").read_text(encoding="utf-8")
    cases = []   # (setting, finding, source, state, states, y, reported)
    for setting, imgs, data_, d2h, d3h in [
            ("NIH test, random (n = 1,500)", test_r, R, "### Primary: NIH test, random part",
             "## Primary: NIH test, random part"),
            ("NIH test, random + supplement (n = 1,680)", test_r + test_s, both, "### Secondary: NIH test, random + supplement",
             "## Secondary: NIH test, random + supplement")]:
        d2rows = {(r[0], r[1]): r for r in parse_table(d2txt, d2h, 7)}
        d3rows = {(r[0], r[1]): r for r in parse_table(d3txt, d3h, 7)}
        for f in S_.FINDINGS:
            p = np.array([data_[i][f][0] for i in imgs])
            y = np.array([data_[i][f][1] for i in imgs])
            for src in ("NIH", "Indiana"):
                base, states, _ = D3.classify(srcs[(src, f)], p, 5.0, 0.2, bands[f]["bands"])
                cases.append((setting + ", D2 (Platt only)", f, src, "SUPPORTING", base, y, rep(d2rows[(f, src)][3])))
                cases.append((setting + ", D2 (Platt only)", f, src, "REFUTING", base, y, rep(d2rows[(f, src)][5])))
                cases.append((setting + ", D3 / v1.0", f, src, "REFUTING", states, y, rep(d3rows[(f, src)][5])))
    vrows = {(r[0], r[1]): r for r in parse_table(vtxt, "## Primary endpoints: rule primary 5 / 0.2", 7)}
    for f in ("cardiomegaly", "pleural effusion", "consolidation"):
        p = np.array([a for a, _ in vr[f]])
        y = np.array([b for _, b in vr[f]])
        for en, e_ in engines.items():
            st = np.array([e_.assess(f, float(v)).state for v in p], dtype=object)
            row = vrows.get((f, en))
            cases.append(("VinDr-CXR (n = 3,000), v1.0", f, en.split()[0], "SUPPORTING", st, y, rep(row[2]) if row else None))
            cases.append(("VinDr-CXR (n = 3,000), v1.0", f, en.split()[0], "REFUTING", st, y, rep(row[4]) if row else None))

    L += ["## 8. Zero-event and degenerate intervals (primary rule 5 / 0.2)", "",
          "Scanned: every SUPPORTING and REFUTING likelihood ratio in `evidence_engine_d1_d2.md` (primary and "
          "secondary tables), `evidence_engine_d3.md` (primary and secondary), and `vindr_external_validation.md` "
          "(primary endpoints), for both calibration sources. States were recomputed with D3's own code "
          "(NIH) or the frozen runtime engines (VinDr). Listed when the interval is degenerate or unreliable: "
          "zero positives in the state (LR = 0), zero negatives (LR infinite or capped), an interval of zero width, "
          "or a bootstrap lower bound of 0 although positives were observed in the state. "
          "Revised intervals: score interval (primary revision) and Clopper–Pearson ratio bounds (conservative).", "",
          "| Setting | Condition | Calibration | State | Pos in state / pos | Neg in state / neg | Reported LR "
          "[bootstrap CI] | Recomputed LR | Score 95% CI | Clopper–Pearson 95% CI | Problem |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    n_scanned = n_listed = n_mismatch = 0
    for setting, f, src, state, st, y, reported in cases:
        n1, n0 = int(y.sum()), int((1 - y).sum())
        k1, k0 = int(((st == state) & (y == 1)).sum()), int(((st == state) & (y == 0)).sum())
        if k1 + k0 == 0:
            continue
        n_scanned += 1
        lr = (k1 / n1) / (k0 / n0) if k0 else math.inf
        if reported and math.isfinite(lr) and abs(round(lr, 2 if lr < 10 else 1) - reported[0]) > 0.011 * max(1, lr):
            n_mismatch += 1
        prob = []
        if k1 == 0:
            prob.append("no positives in state")
        if k0 == 0:
            prob.append("no negatives in state")
        if reported and reported[1] == reported[2]:
            prob.append("zero-width interval")
        if reported and reported[1] == 0 and k1 > 0:
            prob.append("bootstrap lower bound 0")
        if not prob:
            continue
        n_listed += 1
        slo, shi = score_ratio(k1, n1, k0, n0) if k0 else (score_ratio(k1, n1, k0, n0)[0], math.inf)
        clo, chi_ = cp_ratio(k1, n1, k0, n0)
        rs = "–" if not reported else f"{f2(reported[0])} [{f2(reported[1])}–{f2(reported[2])}]"
        L.append(f"| {setting} | {f} | {src} | {state} | {k1} / {n1} | {k0} / {n0} | {rs} | {f2(lr)} | "
                 f"{f2(slo)}–{f2(shi)} | {f2(clo)}–{f2(chi_)} | {'; '.join(prob)} |")
    L += ["", f"Cells scanned: {n_scanned}; listed: {n_listed}; recomputed point estimates differing from the "
              f"reported value by more than rounding: {n_mismatch}.", ""]

    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(OUT)
    json.dump({f"{k[0]}|{k[1]}": v for k, v in lrtab.items()}, sys.stdout, default=str)


if __name__ == "__main__":
    main()
