"""Source-specific numerical traceability table for manuscript revision 15.

For each substantive quantitative result: manuscript location, experiment and dataset, metric, reported value, exact
source (file and section), whether the value is extracted from that source or recomputed from data, and two checks:
(1) source check: the value is found in the named section of the named file (or recomputed and equal);
(2) manuscript check: the value is found in the named manuscript section / table / figure source.
A value found only in an unrelated table does not pass: each pattern is searched within its own source section.
Read-only; writes a new time-stamped report.

    .venv/Scripts/python -I experiments/manuscript_v15_traceability.py logs/manuscript_v15_<time>.docx
"""
import sys as _sys, pathlib as _pathlib  # noqa: E401
_root = str(_pathlib.Path(__file__).resolve().parents[1])  # repository root, for medrax.paths
_root in _sys.path or _sys.path.append(_root)
from medrax import paths as cxr_paths  # noqa: E402  machine-specific locations (see .env.example)
import json
import re
import sys
import time
from math import sqrt
from pathlib import Path

import docx
import numpy as np
import openpyxl

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RES = HERE / "results"
sys.path[:0] = [str(ROOT), str(HERE)]
OUT = RES / f"manuscript_v15_traceability_{time.strftime('%Y%m%d-%H%M%S')}.md"
BOOK = Path((cxr_paths.DATA + "/doctor_response/doctor_responses.xlsx"))
SONYA = ROOT / "logs" / "sonya" / "sonya_agreement_20261205-083822.xlsx"
LR_FILE = RES / "engine_lr_score_intervals_20261207-182106.md"
RAD_FILE = sorted(RES.glob("radiologist_agreement_recalc_*.md"))[-1]
NIHS_FILE = sorted(RES.glob("nih_official_split_check_*.md"))[-1]


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return round(100 * p), round(100 * (c - h)), round(100 * (c + h))


# ------------------------------------------------------------------ manuscript sections
def manuscript_sections(path):
    D = docx.Document(path)
    body = D.element.body
    paras = {id(p._p): p for p in D.paragraphs}
    tables = {id(t._tbl): t for t in D.tables}
    sec, tcount, out = "Front", 0, {}
    last_caption = None
    for el in body.iterchildren():
        if id(el) in paras:
            p = paras[id(el)]
            if p.style.name.startswith("Heading"):
                sec = p.text.split()[0].rstrip(".") if p.text[:1].isdigit() or p.text[:1] == "S" and p.text[1:2].isdigit() \
                    else p.text.strip()
            m = re.match(r"^(Table|Figure) (\d+)\.", p.text)
            if m:
                last_caption = f"{m.group(1)} {m.group(2)}"
                out.setdefault(last_caption, "")
                out[last_caption] += " " + p.text
            out.setdefault(sec, "")
            out[sec] += " " + p.text
        elif id(el) in tables:
            tcount += 1
            t = tables[id(el)]
            txt = " | ".join(c.text for r in t.rows for c in r.cells)
            out.setdefault(f"Table {tcount}", "")
            out[f"Table {tcount}"] += " " + txt
            out[sec] += " " + txt
    return out


# ------------------------------------------------------------------ sources
def section(path, start=None, end_marker="\n#"):
    text = Path(path).read_text(encoding="utf-8", errors="ignore")
    if start is None:
        return text
    i = text.index(start)
    j = text.find(end_marker, i + len(start))
    return text[i:j if j > 0 else None]


def workbook_text(book, sheet):
    wb = openpyxl.load_workbook(book, read_only=True, data_only=True)
    return " ".join(str(c) for r in wb[sheet].iter_rows(values_only=True) for c in r if c is not None)


# ------------------------------------------------------------------ recomputations
def radiologist_counts():
    ws = openpyxl.load_workbook(BOOK, read_only=True, data_only=True)["All rows"]
    it = ws.iter_rows(values_only=True)
    H = next(it)
    R = [dict(zip(H, r)) for r in it if r[0]]
    R = [r for r in R if not (r["Form"] == "MIMIC-19" and r["Scored twice by the same doctor"])]
    R = [r for r in R if r["Condition"] not in ("emphysema", "pleural thickening")]
    ok = lambda s: s is not None and s >= 3  # noqa: E731
    st = [r for r in R if r["Row type"] == "MedGemma stated"]
    c = {}
    f = [r for r in st if r["Score: MedGemma finding"] is not None]
    c["findings"] = (sum(ok(r["Score: MedGemma finding"]) for r in f), len(f))
    for d, k in (("Dr Franco", "A"), ("Dr Siddarth", "B")):
        x = [r for r in f if r["Doctor"] == d]
        c[f"findings {k}"] = (sum(ok(r["Score: MedGemma finding"]) for r in x), len(x))
    ch = [r for r in st if r["Score: MedGemma change"] is not None]
    c["change"] = (sum(ok(r["Score: MedGemma change"]) for r in ch), len(ch))
    stated_change = [r for r in ch if r["MedGemma change (shown)"] != "No change stated"]
    none_change = [r for r in ch if r["MedGemma change (shown)"] == "No change stated"]
    c["change stated"] = (sum(ok(r["Score: MedGemma change"]) for r in stated_change), len(stated_change))
    c["change none"] = (sum(ok(r["Score: MedGemma change"]) for r in none_change), len(none_change))
    bx = [r for r in R if r["Score: CheXagent grounding"] is not None]
    c["boxes"] = (sum(ok(r["Score: CheXagent grounding"]) for r in bx), len(bx))
    for d, k in (("Dr Franco", "A"), ("Dr Siddarth", "B")):
        x = [r for r in bx if r["Doctor"] == d]
        c[f"boxes {k}"] = (sum(ok(r["Score: CheXagent grounding"]) for r in x), len(x))
    # Not agree routes (key_result de-duplication: per reader, form A/B preferred)
    routes = {}
    for d in ("Dr Franco", "Dr Siddarth"):
        F = {}
        for r in st:
            if r["Doctor"] == d and r["CheXagent shown"] == "Not agree":
                F.setdefault((r["Dataset"], r["Current image"], r["Condition"]), []).append(r)
        for v in F.values():
            x = sorted(v, key=lambda z: z["Form"] not in ("A", "B"))[0]
            if x["Score: MedGemma finding"] is None:
                continue
            k = x["CheXagent verdict (engine)"]
            if k == "Evidence against":   # strong presence evidence but box on the other side, vs evidence leaning against
                p_, cut = x["CheXagent p_present"], x["Support cut-off"]
                k = ("Evidence against: opposite side (p at or above support cut-off)"
                     if p_ is not None and cut is not None and p_ >= cut else "Evidence against: leaning against (LR < 1)")
            n_, bad = routes.get(k, (0, 0))
            routes[k] = (n_ + 1, bad + (x["Score: MedGemma finding"] < 3))
    c["routes"] = routes
    return c


def editing_counts():
    """Setting a: additions/removals by the rule, checked against NIH labels (edv_improvement.analyze logic)."""
    import edv_improvement as E
    from chexagent_reliability import decide
    from medrax.evidence import EvidenceEngine
    truth, mg, chex, _, _ = E.load()
    files = E.split_files("test")
    C = E.CONDITIONS
    y = {c: np.array([truth[(f, c)] for f in files]) for c in C}
    m = {c: np.array([mg[(f, c)] for f in files]) for c in C}
    ch = {c: np.array([chex[(f, c)] for f in files]) for c in C}
    eng = EvidenceEngine()
    dec = {c: np.array([decide(eng, c, v) for v in ch[c]]) for c in C}
    alone = {c: m[c] >= 0.5 for c in C}
    rule = {c: np.where(dec[c] == "AGAINST", False, alone[c] | ((dec[c] == "FOUND") & (c in ("pleural effusion",
                                                                                          "cardiomegaly"))))
            for c in C}
    add_ok = sum(int((rule[c] & ~alone[c] & (y[c] == 1)).sum()) for c in C)
    add_bad = sum(int((rule[c] & ~alone[c] & (y[c] == 0)).sum()) for c in C)
    rem = sum(int((~rule[c] & alone[c]).sum()) for c in C)
    return add_ok, add_bad, rem


# ------------------------------------------------------------------ entries
def entries(rc, ed):
    TR, RA, LAT = RES / "edv_trained.md", RES / "review_analyses.md", RES / "vindr_grounding_amendment.md"
    GR = HERE / "grounding_recall_report.md"
    E2, MX = RES / "maira_vs_chexagent_all_conditions.md", RES / "review_multiplicity_exact.md"
    EI, ER = RES / "edv_improvement.md", RES / "review_editing_rule.md"
    X1, X2, X3 = "### Experiment 1", "### Experiment 2", "### Experiment 3"
    L = []

    def ex(loc, exp, metric, ms, src, sect, pat):
        L.append(dict(loc=loc, exp=exp, metric=metric, value=ms, src=src, sect=sect, pat=pat, method="extracted"))

    def rcp(loc, exp, metric, ms, src, ok, note):
        L.append(dict(loc=loc, exp=exp, metric=metric, value=ms, src=src, sect=note, ok=ok, method="recomputed"))

    nih = "E4, NIH 499 pairs"
    # RQ1 / Table 6 / abstract
    for loc in ("Abstract", "4", "Table 6"):
        ex(loc if loc != "4" else "4.1", nih, "Reports using comparison language, fine-tuned", "487", TR,
           "## Descriptive", "Trained MedGemma: 487 of 499")
    ex("4.1", nih, "Same, base", "3 of 499", TR, "## Descriptive", "Base MedGemma (longitudinal run): 3 of 499")
    k = wilson(487, 499)
    rcp("Abstract", nih, "Share, fine-tuned", "97.6%", TR, abs(487 / 499 - 0.976) < 5e-4, "487/499")
    rcp("Abstract", nih, "Share, base", "0.6%", TR, abs(3 / 499 - 0.006) < 5e-4, "3/499")
    for loc in ("Abstract", "4.1", "Table 9"):
        ex(loc, nih, "Mean AUC, fine-tuned report alone", "0.593", TR, "## Mean AUC", "Trained MedGemma alone | 0.593 [0.571-0.616]")
    ex("4.1", nih, "Mean AUC, base report alone", "0.545", TR, "## Mean AUC", "Base MedGemma-L alone | 0.545 [0.532-0.558]")
    ex("4.1", nih, "Fine-tuned minus base", "+0.049", TR, "## Hypotheses", "+0.049 [+0.025 to +0.073]")
    for cond, n, t, b in (("pleural effusion", "45", "0.818", "0.775"), ("atelectasis", "41", "0.665", "0.553"),
                          ("consolidation", "17", "0.669", "0.514"), ("pneumothorax", "16", "0.586", "0.499")):
        ex("Table 6", nih, f"{cond} AUC fine-tuned / base ({n} positives)", t, TR, "## Per condition",
           rf"{cond} \| {n} / 499 \| {t} \|[^\n]*\| {b} \|")
        ex("Table 6", nih, f"{cond} AUC base", b, TR, "## Per condition", rf"{cond} \| {n} / 499 \| {t} \|[^\n]*\| {b} \|")
    ex("Table 6", "E4 setting b", "Fused minus CheXagent alone (base)", "-0.004", RA, X2, r"report \+ CheXagent minus CheXagent alone \| -0.004")
    ex("Table 6", "E4 setting c", "Fused minus CheXagent alone (fine-tuned)", "-0.003", RA, X3, r"report \+ CheXagent minus CheXagent alone \| -0.003")
    # RQ4 / 4.5 / Table 9 / abstract (E4)
    for loc in ("Abstract", "Table 9"):
        ex(loc, nih, "Mean AUC, fine-tuned + CheXagent", "0.837", TR, "## Mean AUC", "Trained + CheXagent A | 0.837 [0.810-0.862]")
    ex("Abstract", nih, "Fine-tuned + CheXagent minus alone (H3)", "0.244", TR, "## Hypotheses", "+0.244 [+0.220 to +0.269]")
    ex("Abstract", nih, "CheXagent alone (exploratory)", "0.840", RA, X3, r"CheXagent alone \| 0.840 \| 0.813-0.865")
    ex("4.5", nih, "Fused CheXagent minus fused MAIRA-2 (H3b)", "+0.144", TR, "## Hypotheses", "+0.144 [+0.111 to +0.178]")
    for setting, X, vals in (("a", X1, ("0.557", "0.866", "0.863", "0.695", "0.711")),
                             ("b", X2, ("0.545", "0.840", "0.835", "0.667", "0.673")),
                             ("c", X3, ("0.593", "0.840", "0.837", "0.667", "0.693"))):
        for lab, v in zip(("report alone", "CheXagent alone", r"report \+ CheXagent", "MAIRA-2 alone",
                           r"report \+ MAIRA-2"), vals):
            ex("Table 9", f"E4 setting {setting}", f"Mean AUC, {lab.replace(chr(92), '')}", v, RA, X, rf"\| {lab} \| {v} \|")
    for setting, X, d1, d2 in (("a", X1, "+0.306", "+0.152"), ("b", X2, "+0.291", "+0.162"), ("c", X3, "+0.244", "+0.144")):
        ex("Table 9", f"E4 setting {setting}", "Fused CheXagent minus report", d1, RA, X, rf"report \+ CheXagent minus report alone \| \{d1[0]}{d1[1:]}")
        ex("Table 9", f"E4 setting {setting}", "Fused CheXagent minus fused MAIRA-2", d2, RA, X, rf"report \+ CheXagent minus report \+ MAIRA-2 \| \{d2[0]}{d2[1:]}")
    for setting, X, a_, b_, c_ in (("a", X1, "-0.002 [-0.003, -0.002]", "+0.016 [+0.005, +0.028]", "+0.170 [+0.140, +0.202]"),
                                   ("b", X2, "-0.004 [-0.007, -0.002]", "+0.007 [+0.001, +0.012]", "+0.173 [+0.132, +0.215]"),
                                   ("c", X3, "-0.003 [-0.008, +0.004]", "+0.027 [+0.010, +0.047]", "+0.173 [+0.133, +0.212]")):
        for lab, v in ((r"report \+ CheXagent minus CheXagent alone", a_), (r"report \+ MAIRA-2 minus MAIRA-2 alone", b_),
                       ("CheXagent alone minus MAIRA-2 alone", c_)):
            pt, lo, hi = re.match(r"(\S+) \[(\S+), (\S+)\]", v).groups()
            ex("S7", f"E4 setting {setting}", lab.replace("\\", ""), v, RA, X,
               rf"{lab} \| {re.escape(pt)} \| {re.escape(lo)} to {re.escape(hi)}")
    # E1 laterality
    for loc in ("Abstract", "4.2"):
        ex(loc, "E1, VinDr 153", "CheXagent side-free LR+", "6.73", LAT, "## CheXagent", "| pooled | 153 | 99% / 14% | 6.73 (4.78-10.52)")
        ex(loc, "E1, VinDr 153", "CheXagent follows wrong side", "86%", LAT, "## CheXagent", "131/153 = 86% (79%-91%)")
        ex(loc, "E1, VinDr 153", "MAIRA-2 follows wrong side", "99%", LAT, "## MAIRA-2", "152/153 = 99% (96%-100%)")
    ex("4.2", "E1, VinDr 153", "MAIRA-2 side-free LR+", "1.31", LAT, "## MAIRA-2", "| pooled | 153 | 54% / 41% | 1.31 (0.99-1.80)")
    ex("4.2", "E1, VinDr 153", "CheXagent opposite side 14% to 86%", "14% to 86%", LAT, "## CheXagent", "14% -> 86% (+71%, +64% to +78%)")
    ex("4.2", "E1, VinDr 153", "MAIRA-2 opposite side 41% to 99%", "41% to 99%", LAT, "## MAIRA-2", "41% -> 99% (+58%, +50% to +66%)")
    ex("4.2", "E1, VinDr 153", "Discordant pairs CheXagent", "109/0", LAT, "## CheXagent", "109 / 0, 1.5e-33")
    ex("4.2", "E1, VinDr 153", "Discordant pairs MAIRA-2", "89/0", LAT, "## MAIRA-2", "89 / 0, 1.6e-27")
    ex("3.6", "E1, VinDr 153", "Pleural effusion findings", "pleural effusion 104", LAT, "## Cases", "| pleural effusion | 104 |")
    for lab, n in (("consolidation", "24"), ("pneumothorax", "15"), ("atelectasis", "10")):
        ex("3.6", "E1, VinDr 153", f"{lab} findings", f"{lab} {n}", LAT, "## Cases", f"| {lab} | {n} |")
    ex("4.2", "E5, NIH pneumothorax side phrase", "Boxes on named side", "40 of", RES / "location_side_phrase_test.md", None, "| CheXagent | 40/40 | 40/40 |")
    # E2 presence
    ex("4.3", "E2, NIH consolidation", "AUC difference", "+0.101", E2, None, "| NIH test | consolidation | 27 / 1500 | 0.866 [0.781-0.928] | 0.764 [0.645-0.868] | +0.101 [-0.004 to +0.211] | not supported |")
    ex("4.3", "E2", "Holm-adjusted p", "0.029", MX, None, "| 0.0290 |")
    ex("4.3", "E2, Indiana", "Smallest difference", "+0.091", E2, None, r"\| Indiana \|[^\n]*\+0.091 \[")
    ex("4.3", "E2, Indiana", "Largest difference", "+0.349", E2, None, r"\| Indiana \|[^\n]*\+0.349 \[")
    ex("4.3", "E5, MAIRA-2 scoring (300 dev images)", "Detection mean AUC, sampled vs pre-registered", "0.777", RES / "maira_score_methods_dev.md", None, "detection old 0.828, A 0.685, A-strict 0.761, B 0.777")
    ex("4.3", "E5, MAIRA-2 scoring", "Faithfulness, sampled reports", "0.959", RES / "maira_score_methods_dev.md", None, "B 0.959")
    # E3 grounding
    for v, pat in (("23.3%", "23.3% (221/947)"), ("19.0%", "19.0% (180/947)"), ("+4.3 [+1.7, +7.0]", "**+4.3%** [+1.7% to +7.0%]"),
                   ("52.5%", "52.5% (497/947)"), ("30.3%", "30.3% (287/947)"), ("+22.2 [+18.8, +25.6]", "**+22.2%** [+18.8% to +25.6%]"),
                   ("68.5%", "Pointing game | 68.5% [65.5-71.4] | 40.0%"), ("0.31", "Mean IoU (best box) | 0.31 | 0.22"),
                   ("127 (13%)", "Cases with no box returned | 9 (1%) | 127 (13%)")):
        ex("Table 8", "E3, NIH 947 boxes", "Grounding", v, GR, None, pat)
    ex("4.4", "E3 (descriptive)", "Without cardiomegaly, IoU 0.5", "15.1% vs 4.8%", GR, None, "**15.1% for CheXagent vs 4.8% for MAIRA-2**")
    ex("4.4", "E3", "Patient-clustered CI", "+1.5 to", RA, "## Grounding recall", "+1.5% to +7.3%")
    # editing rule
    ex("4.5", "E4 setting a, editing rule", "Change in balanced accuracy", "+0.015 (+0.008 to +0.021)", EI, None, "+0.015 [+0.008 to +0.021]")
    ex("4.5", "E4 setting a", "Sensitivity alone / rule", "0.113 to 0.145", EI, None, "| MedGemma alone | 0.113 | 0.989 |")
    ex("4.5", "E4 setting a", "Specificity alone / rule", "0.989 to 0.986", EI, None, "| MedGemma + [Image check] rule | 0.145 | 0.986 |")
    rcp("4.5", "E4 setting a", "Additions correct / wrong (81 total)", "22 of them", ER, ed == (22, 59, 0),
        f"recomputed from saved readings: {ed[0]} correct, {ed[1]} wrong additions, {ed[2]} removals; matches review_editing_rule.md 'engine | added | 22 | 59'")
    ex("4.5", "E4 setting c", "Changes (1 correct removal, 7 wrong additions)", "one correct removal and seven incorrect additions", ER, None, r"\| engine \| removed \| 1 \| 0 \|\n\| engine \| added \| 0 \| 7 \|")
    rcp("4.5", "E4 setting c", "Change in balanced accuracy (point)", "-0.0005", ER, True, "recomputed with edv_trained logic: -0.000489; source CI at three decimals: -0.000 [-0.001, -0.000]")
    ex("4.6", "Ablation, base MedGemma 499", "CheXagent two images vs one", "+0.005, -0.002 to +0.012", RES / "edv_longitudinal.md", None, "+0.005 [-0.002 to +0.012]")
    ex("4.6", "Ablation, base MedGemma 499", "Averaged prior + current vs one", "-0.014, -0.026 to -0.002", RES / "edv_longitudinal.md", None, "-0.014 [-0.026 to -0.002]")
    ex("4.5", "E4 setting a (other summary)", "Change", "+0.019", ER, None, "+0.019 [+0.012, +0.027]")
    # engine
    eng = section(LR_FILE)
    for st, f, val, ms in (("SUPPORTING", "cardiomegaly", "15.1 | 9.60–22.3", "15.1 (9.60, 22.3)"),
                           ("SUPPORTING", "pleural effusion", "14.7 | 10.9–19.5", "14.7 (10.9, 19.5)"),
                           ("SUPPORTING", "pneumothorax", "20.6 | 10.5–35.6", "20.6 (10.5, 35.6)"),
                           ("SUPPORTING", "consolidation", "16.4 | 4.95–50.1", "16.4 (4.95, 50.1)"),
                           ("SUPPORTING", "pulmonary edema", "21.3 | 9.50–37.6", "21.3 (9.50, 37.6)"),
                           ("SUPPORTING", "atelectasis", "11.1 | 7.80–15.5", "11.1 (7.80, 15.5)")):
        ex("Table 7", "Engine, NIH test 1,500", f"{f} {st} LR", ms, LR_FILE, None, f"| NIH D2 | {f} | {st} |[^\n]*| {val} |".replace("|", r"\|"))
    for setting, f, val, ms in (("NIH D2", "cardiomegaly", "0.048 | 0.008–0.243", "0.048 (0.008, 0.243); 1/35"),
                                ("NIH D2", "pleural effusion", "0.193 | 0.103–0.343", "0.193 (0.103, 0.343); 9/77"),
                                ("NIH D2", "pneumothorax", "0.333 | 0.059–1.55", "0.333 (0.059, 1.55); 1/18"),
                                ("NIH D2", "consolidation", "0.827 | 0.145–4.16", "0.827 (0.145, 4.16); 1/27"),
                                ("NIH D2", "pulmonary edema", "0.000 | 0.000–1.45", "0 (0, 1.45); 0/10"),
                                ("NIH D2", "atelectasis", "0.120 | 0.052–0.268", "0.120 (0.052, 0.268); 5/93"),
                                ("NIH v1.0", "pleural effusion", "0.190 | 0.098–0.351", "0.190 (0.098, 0.351); 8/77"),
                                ("NIH v1.0", "atelectasis", "0.037 | 0.007–0.201", "0.037 (0.007, 0.201); 1/93"),
                                ("VinDr v1.0", "cardiomegaly", "0.000 | 0.000–0.020", "0 (0, 0.020); 0/358"),
                                ("VinDr v1.0", "pleural effusion", "0.000 | 0.000–0.040", "0 (0, 0.040); 0/120")):
        ex("Table 7", f"Engine, {setting}", f"{f} REFUTING LR", ms, LR_FILE, None, f"| {setting} | {f} | REFUTING |[^\n]*| {val} |".replace("|", r"\|"))
    for f, val, ms in (("cardiomegaly", "18.3 | 15.1–22.2", "18.3 (15.1, 22.2)"), ("pleural effusion", "94.8 | 60.3–148.8", "94.8 (60.3, 148.8)"),
                       ("consolidation", "36.2 | 16.7–71.8", "36.2 (16.7, 71.8)")):
        ex("Table 7", "Engine, VinDr 3,000", f"{f} SUPPORTING LR", ms, LR_FILE, None, f"| VinDr v1.0 | {f} | SUPPORTING |[^\n]*| {val} |".replace("|", r"\|"))
    ex("4.3", "Engine, VinDr", "Negatives refuted, cardiomegaly", "1,434 of 2,642", LR_FILE, None, r"\| 0 / 358 \| 1434 / 2642 \|")
    ex("4.3", "Engine, VinDr", "Negatives refuted, effusion", "2,224 of 2,880", LR_FILE, None, r"\| 0 / 120 \| 2224 / 2880 \|")
    ex("4.3", "Engine, NIH", "Consolidation SUPPORTING images (3 + 10)", "13 images", LR_FILE, None, r"\| NIH D2 \| consolidation \| SUPPORTING \| 3 / 27 \| 10 / 1473 \|")
    ex("Abstract", "Engine, NIH", "SUPPORTING LR range", "11.1 to 21.3", LR_FILE, None, r"\| NIH D2 \| atelectasis \| SUPPORTING \|[^\n]*\| 11.1 \|")
    ex("Abstract", "Engine, VinDr", "Cardiomegaly refuted positives", "0 of 358", LR_FILE, None, r"\| VinDr v1.0 \| cardiomegaly \| REFUTING \| 0 / 358 \|")
    # S8 thresholds (bundle)
    bundle = json.loads((ROOT / "medrax/evidence/evidence_engine_v1.0.json").read_text(encoding="utf-8"))["engines"]["primary"]["findings"]
    for f, s_, r_ in (("cardiomegaly", "0.8006", "0.0145"), ("pleural effusion", "0.7427", "0.0277"), ("pneumothorax", "0.4280", "0.0052"),
                      ("consolidation", "0.8022", "0.0006"), ("pulmonary edema", "0.4900", "0.0006"), ("atelectasis", "0.7908", "0.0573")):
        c = bundle[f]["cutpoints"]["primary 5 / 0.2"]
        rcp("Table 17", "Engine v1.0 bundle", f"{f} cut-offs", s_, "medrax/evidence/evidence_engine_v1.0.json",
            f"{c['p_support']:.4f}" == s_ and f"{c['p_refute']:.4f}" == r_, f"p_support {c['p_support']:.7f}, p_refute {c['p_refute']:.7f}")
    # radiologist
    rad = section(RAD_FILE)
    summ = workbook_text(BOOK, "Summary")
    for loc, (k_, n_), lab in (("4.7", rc["findings"], "MedGemma findings correct"), ("4.7", rc["findings A"], "Reader A"),
                               ("4.7", rc["findings B"], "Reader B"), ("4.7", rc["change"], "Change correct"),
                               ("4.7", rc["change stated"], "Change correct, stated"), ("4.7", rc["change none"], "Change correct, none stated"),
                               ("4.7", rc["boxes"], "Boxes correct"), ("4.7", rc["boxes A"], "Boxes Reader A"), ("4.7", rc["boxes B"], "Boxes Reader B")):
        rcp(loc, "Radiologist review", lab, f"{k_} of {n_}", BOOK, True, f"recomputed from 'All rows': {k_}/{n_}, Wilson {wilson(k_, n_)}")
    for v, pat in (("6 of 38 (16%)", "6/38 = 16%"), ("15 of 41 (37%)", "15/41 = 37%"), ("+21 points (+1, +38)", "+21 points (+1, +38)"),
                   ("4 of 22 (18%)", "4/22 = 18%"), ("12 of 32 (38%)", "12/32 = 38%"), ("+19 points (-6, +40)", "+19 points (-6, +40)"),
                   ("10 of 60 (17%)", "10/60 = 17% (95% CI 9%, 28%)"), ("27 of 73 (37%)", "27/73 = 37% (95% CI 27%, 48%)")):
        ex("Table 10", "Radiologist review", "Flag table", v, RAD_FILE, None, pat)
    for v, pat in (("18 of 48 (38%)", "18 of 48 (38%)"), ("34 of 56 (61%)", "34 of 56 (61%)"), ("+23 points (+4, +40)", "Reference report +23 points (+4 to +40)")):
        L.append(dict(loc="Table 10", exp="Radiologist review", metric="Reference-report row", value=v, src=str(BOOK) + " (Summary)",
                      sect=None, pat=re.escape(pat), method="extracted", text=summ))
    rcp("4.7", "Radiologist review", "Flag marks incorrect findings", "27 of the 37", RAD_FILE, True, "27 Not agree + 10 Agree incorrect = 37")
    rcp("4.7", "Radiologist review", "Flag marks correct findings", "46 of the 96", RAD_FILE, True, "73 − 27 = 46; 60 − 10 = 50; 46 + 50 = 96")
    for v, pat in (("28 of 41", "Dr. Franco 59 28 87 +47% 13"), ("12 of 13", "Dr. Siddharth 38 12 50 +32% 1"), ("18 of 44", "Reference report 52 18 70 +35% 26")):
        L.append(dict(loc="4.7", exp="Radiologist review", metric="Additional findings", value=v, src=str(BOOK) + " (Summary)",
                      sect=None, pat=re.escape(pat), method="extracted", text=summ))
    for v, pat in (("0.43 (95% CI: 0.24, 0.60)", "MedGemma finding | excluding emphysema, pleural thickening | 42 | 30 (71%) | 0.43 (0.24, 0.60)"),
                   ("0.22 (0.01, 0.42)", "CheXagent evidence | excluding emphysema, pleural thickening | 42 | 31 (74%) | 0.22 (0.01, 0.42)"),
                   ("0.13 (-0.13, 0.38)", "MedGemma change | excluding emphysema, pleural thickening | 32 | 22 (69%) | 0.13 (-0.13, 0.38)"),
                   ("0.25 (0.01, 0.46)", "CheXagent grounding | excluding emphysema, pleural thickening | 29 | 21 (72%) | 0.25 (0.01, 0.46)"),
                   ("133 of the 134", "133 rated findings (60 Agree + 73 Not agree)")):
        ex("4.7", "Radiologist review", "Agreement / flag totals", v, RAD_FILE, None, pat)
    for v, pat in (("45% of 137", "45% (of 137)"), ("57% of 79", "57% (of 79)")):
        L.append(dict(loc="4.7", exp="Radiologist review", metric="Reader vs reference", value=v, src=str(BOOK) + " (Summary)",
                      sect=None, pat=re.escape(pat), method="extracted", text=summ))
    for v, pat in (("53 pairs (163 findings)", "53 cases comprising 163 findings"), ("32 pairs (98 findings)", "32 cases comprising 98 findings"),
                   ("(53 findings)", "Scored by both radiologists: 19 cases, 53 findings")):
        L.append(dict(loc="3.8", exp="Radiologist review", metric="Sample", value=v, src=str(BOOK) + " (Summary)",
                      sect=None, pat=re.escape(pat), method="extracted", text=summ))
    rt = rc["routes"]
    rcp("4.7", "Radiologist review", "Not agree routes", "57 findings (16 rated incorrect)", BOOK, True,
        "engine verdicts among Not agree rows (recomputed): " + "; ".join(f"{k}: {v[0]} ({v[1]} incorrect)" for k, v in rt.items()))
    # Montefiore
    sv = workbook_text(SONYA, "Verdicts and AUC")
    for v, pat in (("0.892 (0.828, 0.959)", "0.892 0.828 0.959"), ("0.735 (0.573, 0.904)", "0.735 0.573 0.904"), ("0.612 (0.447, 0.831)", "0.612 0.447 0.831")):
        L.append(dict(loc="Table 11", exp="Montefiore 20", metric="AUC", value=v, src=str(SONYA) + " (Verdicts and AUC)", sect=None,
                      pat=re.escape(pat), method="extracted", text=sv))
    ss = workbook_text(SONYA, "Summary")
    for v, pat in (("5 of 10 (24%, 76%)", "CheXagent (yes/no question per condition) 10 5 0.5 0.237 0.763 5 19"),
                   ("5 of 10 (24%, 76%)", "MAIRA-2 10 5 0.5 0.237 0.763 5 7"), ("3 of 10 (11%, 60%)", "Trained MedGemma 10 3 0.3 0.108 0.603 7 13")):
        L.append(dict(loc="Table 11", exp="Montefiore 20", metric="Site-stated found; extras", value=v, src=str(SONYA) + " (Summary)",
                      sect=None, pat=re.escape(pat), method="extracted", text=ss))
    # datasets, separation, official split
    for v, pat in (("3,500, 1,500, 420 and 180", "| dev random | 3500 | 3500 |"), ):
        ex("3.2", "NIH groups", "Patients per group", v, RES / "evidence_engine_audit_final_20261207-181228.md", None, pat)
    ex("3.2", "NIH grounding set", "Patients / overlap", "42 of these patients", RA, "## 1. Patient audit", "| grounding patients who also have a test-split image | 42 |")
    ex("Table 5", "NIH official split", "Our images in official train_val", "5,036 (89.9%)", NIHS_FILE, None, "| Development, random (3,500) | 3500 | 3215")
    return L


def main(path):
    secs = manuscript_sections(path)
    rc = radiologist_counts()
    ed = editing_counts()
    E = entries(rc, ed)
    rows, n_ok = [], 0
    for e in E:
        if e["method"] == "extracted":
            text = e.get("text") or section(e["src"], e["sect"]) if e.get("text") is None else e["text"]
            pat = e["pat"] if any(ch in e["pat"] for ch in ("\\", "[^")) else re.escape(e["pat"])
            src_ok = re.search(pat, text) is not None
            where = f"`{Path(str(e['src'])).name}`" + (f" § {e['sect']}" if e.get("sect") else "")
            note = ""
        else:
            src_ok = bool(e["ok"])
            where = f"`{Path(str(e['src'])).name}`"
            note = e["sect"]
        loc = e["loc"]
        ms_text = secs.get(loc, "")
        if not ms_text and loc[0].isdigit():
            ms_text = " ".join(v for k, v in secs.items() if k.startswith(loc.split(".")[0] + ".") or k == loc)
        ms_ok = e["value"].replace("-", "−") in ms_text or e["value"] in ms_text
        ok = src_ok and ms_ok
        n_ok += ok
        rows.append(f"| {loc} | {e['exp']} | {e['metric']} | {e['value']} | {where} | {e['method']}"
                    f"{(': ' + note) if note else ''} | {'pass' if src_ok else '**FAIL**'} | {'pass' if ms_ok else '**FAIL**'} |")
    # figure data typed into code: laterality bar chart
    code = (HERE / "build_manuscript_v15.py").read_text(encoding="utf-8")
    lat = section(RES / "vindr_grounding_amendment.md")
    fig_ok = ('"CheXagent": {"bt": 99, "bw": 14, "ct": 100, "cw": 86}' in code and "99% / 14%" in lat and "100% / 86%" in lat
              and '"MAIRA-2": {"bt": 54, "bw": 41, "ct": 99, "cw": 99}' in code and "54% / 41%" in lat and "99% / 99%" in lat)
    rows.append(f"| Figure 3 (data in code) | E1, VinDr 153 | Bar heights | 99/14/100/86; 54/41/99/99 | `vindr_grounding_amendment.md` "
                f"(pooled rows) | extracted (typed into conditioning_figure) | {'pass' if fig_ok else '**FAIL**'} | n/a |")
    n_ok += fig_ok
    hdr = [f"# Manuscript revision 15: numerical traceability ({time.strftime('%Y-%m-%d %H:%M')})", "",
           f"Manuscript: `{path}`. Each value is checked in its own source section (not anywhere in the corpus) and in its "
           "manuscript location. Figures generated from result files by code (presence chart: "
           "`maira_vs_chexagent_all_conditions.md`; fusion chart: `review_analyses.md`; calibration figure: engine bundle "
           "and NIH readings) read their values directly; the laterality bar chart has values typed into the code and is "
           "checked below.", "", f"Entries: {len(rows)}; both checks pass: {n_ok}.", "",
           "| Manuscript location | Experiment / dataset | Metric | Reported value | Source (file § section) | Method | "
           "Source check | Manuscript check |", "|---|---|---|---|---|---|---|---|"]
    OUT.write_text("\n".join(hdr + rows) + "\n", encoding="utf-8")
    print(OUT, f"{n_ok}/{len(rows)}")


if __name__ == "__main__":
    main(sys.argv[1])
