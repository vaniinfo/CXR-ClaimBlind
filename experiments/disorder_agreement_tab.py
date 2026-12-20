"""Adds the tab 'Disorder agreement' (professor's format) to the doctor-response workbook, in place.

Columns: Disorders | Events per GT | GT vs Dr. F | GT vs Dr. S | Dr. F vs Dr. S | MedGemma vs Dr. F |
CheXagent vs Dr. S | MedGemma vs CheXagent, plus two extra columns (MedGemma vs Dr. S, CheXagent vs Dr. F).

Unit: one finding = one current image x one condition. Scored rows are read from the workbook's own 'All rows' tab
(columns 'Reference says' and 'Doctor says (from scores)'); dataset + current image is the key, so a case seen on
several forms counts once. findings_pdf() re-reads the returned PDFs instead, for cross-checking.

Presence call per source (present / absent):
  GT          reference report (MIMIC-CXR) or NIH labels, as in 'Reference says' ('possible' counts as present)
  MedGemma    present if MedGemma stated the finding, otherwise absent
  CheXagent   present if CheXagent was shown as Agree (or found the condition: 'CheXagent only'), otherwise absent
  Doctor      the 'Doctor says (from scores)' rule: MedGemma stated -> MedGemma score; CheXagent only -> CheXagent
              score; Missed by both -> MedGemma score reversed. 3-5 = model right, 1-2 = wrong (team rule
              2026-11-14: 3 counts as correct); blank = N/A (excluded from agreement)
Same doctor, same finding on two forms: Dr Franco Form A preferred over the 19-case form (established rule);
Dr Siddharth Form B preferred over the 19-case form (same rule applied by analogy - not yet confirmed).
Consolidation / opacity / infiltrate: merged per image (present if any member row is present).
Cells: % agreement (agreeing / pairs where both calls exist); Cohen's kappa in the second table.

    .venv/Scripts/python.exe experiments/disorder_agreement_tab.py [workbook.xlsx]   (default doctor_responses.xlsx)
"""

import sys as _sys, pathlib as _pathlib  # noqa: E401
_root = str(_pathlib.Path(__file__).resolve().parents[1])  # repository root, for medrax.paths
_root in _sys.path or _sys.path.append(_root)
from medrax import paths as cxr_paths  # noqa: E402  machine-specific locations (see .env.example)
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import focused_conditions_report as FC  # noqa: E402

BOOK = Path(sys.argv[1]) if len(sys.argv) > 1 else Path((cxr_paths.DATA + "/doctor_response/doctor_responses.xlsx"))
TAB = "Summary"
OLD_TABS = ("Disorder agreement",)  # earlier name of this tab
GROUPS = [("Pleural effusion", {"pleural effusion"}), ("Pneumothorax", {"pneumothorax"}),
          ("Pneumonia", {"pneumonia"}),
          ("Consolidation / opacity / infiltrate", {"consolidation", "opacities", "lung opacities", "patchy opacity",
                                                    "infiltration"}),
          ("Atelectasis", {"atelectasis"}), ("Cardiomegaly", {"cardiomegaly"}),
          ("Pulmonary edema", {"pulmonary edema"}), ("Low lung volumes", {"low lung volumes"}),
          ("Hyperinflation", {"hyperinflation"}), ("Mass", {"mass"}), ("Nodule", {"nodule"}),
          ("Fibrosis", {"fibrosis"}),
          ("Other (gastric distension, blastic metastases, dextroscoliosis, pulmonary vascular congestion)",
           {"gastric distension", "blastic metastases", "dextroscoliosis", "pulmonary vascular congestion"})]
MERGE = {"Consolidation / opacity / infiltrate"}
EXCLUDED = {"emphysema", "pleural thickening"}  # chest X-ray not reliable for these (team decision)
PAIRS = [("GT vs Dr. F", "GT", "F"), ("GT vs Dr. S", "GT", "S"), ("Dr. F vs Dr. S", "F", "S"),
         ("MedGemma vs Dr. F", "MG", "F"), ("CheXagent vs Dr. S", "CX", "S"), ("MedGemma vs CheXagent", "MG", "CX"),
         ("MedGemma vs Dr. S (extra)", "MG", "S"), ("CheXagent vs Dr. F (extra)", "CX", "F")]


CORRECT_MIN = 3  # team rule (2026-11-14): scores 3, 4, 5 = correct; 1, 2 = incorrect


def call_from_score(row_type, s):
    """Doctor's presence call from the score of the model output on that row (3-5 = the model was right)."""
    if s is None:
        return None
    says_present = row_type in ("MedGemma stated", "CheXagent only")
    right = s >= CORRECT_MIN
    return ("present" if right else "absent") if says_present else ("absent" if right else "present")


def doctor_call(e):
    return call_from_score(e["row_type"], e["scores"].get("chexagent" if e["row_type"] == "CheXagent only"
                                                          else "medgemma"))


def score_keys():
    import visualization_evaluation_report as VE
    return {k for k, _ in VE.DIMS}


def findings_pdf():
    """Original source: rows restored from the returned PDFs (kept for cross-checking)."""
    class All:
        def __contains__(self, x):
            return True
    FC.CONDS = All()
    entries, *_ = FC.restore()
    rows = [{"image": e["key"], "cond": e["condition"], "dataset": e["dataset"], "doctor": e["doctor"],
             "form": e["form"], "row_type": e["row_type"], "chexagent_shown": e["chexagent_shown"],
             "gt": "absent" if (e["reference"] or "") in ("No", "", "NOT IN GROUND TRUTH") else "present",
             "call": doctor_call(e), "cx_score": e["scores"].get("chexagent"),
             "mg_score": e["scores"].get("medgemma")} for e in entries]
    return build(rows)


def findings_book(book):
    """Rows from the workbook's 'All rows' tab: 'Reference says' (GT); the doctor call is recomputed from the scores
    with 3-5 = correct (the workbook's 'Doctor says (from scores)' column treats 3 as uncertain)."""
    from openpyxl import load_workbook
    ws = load_workbook(book, read_only=True, data_only=True)["All rows"]
    it = ws.iter_rows(values_only=True)
    H = next(it)
    rows = []
    for v in it:
        r = dict(zip(H, tuple(v) + (None,) * (len(H) - len(v))))
        if r["Row type"] == "No findings" or not r["Condition"]:
            continue
        ds = r["Dataset"]
        # MIMIC earlier set: the 19 comparisons are named 'current.jpg (Comparison k of 19)' on every form
        img = f"{ds}|{r['Current image']}"
        call = call_from_score(r["Row type"], r["Score: CheXagent evidence"] if r["Row type"] == "CheXagent only"
                               else r["Score: MedGemma finding"])
        rows.append({"image": img, "cond": r["Condition"], "dataset": ds, "doctor": r["Doctor"], "form": r["Form"],
                     "row_type": r["Row type"], "chexagent_shown": r["CheXagent shown"], "gt": r["Reference says"],
                     "call": call,
                     "cx_score": r["Score: CheXagent evidence"], "mg_score": r["Score: MedGemma finding"]})
    return build(rows)


def build(rows_in):
    F, info = {}, {"siddharth_dup": 0, "siddharth_dup_conflict": 0, "franco_dup": 0, "franco_dup_conflict": 0}
    for e in rows_in:
        if e["cond"] in EXCLUDED:
            continue
        F.setdefault((e["image"], e["cond"]), []).append(e)
    out = {}
    for k, rows in F.items():
        e0 = rows[0]
        mg = "present" if e0["row_type"] == "MedGemma stated" else "absent"
        cx = "present" if (e0["row_type"] == "CheXagent only" or e0["chexagent_shown"] == "Agree") else "absent"
        calls = {"GT": e0["gt"], "MG": mg, "CX": cx}
        for doc, tag, main in (("Dr Franco", "F", "A"), ("Dr Siddarth", "S", "B")):
            dr = [e for e in rows if e["doctor"] == doc]
            if len(dr) > 1:
                info[f"{'franco' if tag == 'F' else 'siddharth'}_dup"] += 1
                if len({e["call"] for e in dr}) > 1:
                    info[f"{'franco' if tag == 'F' else 'siddharth'}_dup_conflict"] += 1
                dr = sorted(dr, key=lambda e: e["form"] != main)
            calls[tag] = dr[0]["call"] if dr else None
            # model vs doctor: the doctor's own score of that model's output, 3-5 = agrees, 1-2 = disagrees
            for m, fld in (("CXA_", "cx_score"), ("MGA_", "mg_score")):
                sc = dr[0][fld] if dr else None
                calls[m + tag] = None if sc is None else "agree" if sc >= CORRECT_MIN else "disagree"
            calls[tag + "_form"] = dr[0]["form"] if dr else None
        out[k] = {"cond": e0["cond"], "image": k[0], "dataset": e0["dataset"], **calls}
    return out, info


def merge(fs):
    """Per image: present if any member is present; else absent if any absent; else uncertain / missing."""
    by = {}
    for f in fs:
        by.setdefault(f["image"], []).append(f)
    out = []
    for img, g in by.items():
        m = {"image": img, "cond": "+".join(sorted({x["cond"] for x in g}))}
        for t in ("GT", "MG", "CX", "F", "S"):
            v = [x[t] for x in g]
            m[t] = ("present" if "present" in v else "absent" if "absent" in v else
                    "uncertain" if "uncertain" in v else None)
        for t in ("CXA_F", "CXA_S", "MGA_F", "MGA_S"):  # agrees only if the doctor agreed on every scored member row
            v = [x.get(t) for x in g if x.get(t)]
            m[t] = None if not v else "disagree" if "disagree" in v else "agree"
        out.append(m)
    return out


def agree(fs, a, b):
    if a in ("CX", "MG") and b in ("F", "S"):  # direct score: share of findings the doctor rated the model 3-5
        t = ("CXA_" if a == "CX" else "MGA_") + b
        v = [f.get(t) for f in fs if f.get(t)]
        return (sum(x == "agree" for x in v) / len(v), None, len(v)) if v else (None, None, 0)
    pr = [(f[a], f[b]) for f in fs if f[a] in ("present", "absent") and f[b] in ("present", "absent")]
    if not pr:
        return None, None, 0
    n = len(pr)
    po = sum(x == y for x, y in pr) / n
    pa = sum(x == "present" for x, _ in pr) / n
    pb = sum(y == "present" for _, y in pr) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    kappa = None if pe == 1 else (po - pe) / (1 - pe)
    return po, kappa, n


def verifier_split(book):
    """Table 2: doctor rating of MedGemma-stated findings, split by the CheXagent verdict shown (Agree / Not agree)."""
    from openpyxl import load_workbook
    ws = load_workbook(book, read_only=True, data_only=True)["All rows"]
    it = ws.iter_rows(values_only=True)
    H = next(it)
    R = [dict(zip(H, tuple(v) + (None,) * (len(H) - len(v)))) for v in it]
    R = [r for r in R if r["Row type"] == "MedGemma stated" and r["Condition"] not in EXCLUDED]
    pct = lambda k, n: f"{100 * k / n:.0f}% ({k}/{n})" if n else "-"  # noqa: E731
    out = []
    for doc, label in (("Dr Franco", "Dr. Franco"), ("Dr Siddarth", "Dr. Siddharth"), (None, "Both doctors (pooled)")):
        F = {}
        for r in R:
            if doc is None or r["Doctor"] == doc:
                F.setdefault((r["Doctor"], r["Dataset"], r["Current image"], r["Condition"]), []).append(r)
        rows = [sorted(v, key=lambda x: x["Form"] not in ("A", "B"))[0] for v in F.values()]
        for cx in ("Agree", "Not agree"):
            g = [x for x in rows if x["CheXagent shown"] == cx]
            sc = [x["Score: MedGemma finding"] for x in g if x["Score: MedGemma finding"] is not None]
            out.append([label, cx, len(sc), pct(sum(v >= CORRECT_MIN for v in sc), len(sc)), pct(sum(v >= 4 for v in sc), len(sc)),
                        pct(sum(x["Reference says"] == "present" for x in g), len(g))])
    return out


def wilson(k, n, z=1.96):
    if not n:
        return 0.0, 0.0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * (p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5 / d
    return c - h, c + h


def newcombe(k1, n1, k2, n2):
    """95% CI for p1 - p2 (Newcombe hybrid score method)."""
    p1, p2 = k1 / n1, k2 / n2
    l1, u1 = wilson(k1, n1)
    l2, u2 = wilson(k2, n2)
    d = p1 - p2
    return d - ((p1 - l1) ** 2 + (u2 - p2) ** 2) ** 0.5, d + ((u1 - p1) ** 2 + (p2 - l2) ** 2) ** 0.5


def key_result(book):
    """At-a-glance numbers: share of MedGemma-stated findings judged correct, CheXagent Agree vs Not agree.
    Per radiologist: one row per finding (Form A / Form B preferred); doctor's MedGemma score 3-5 = correct (strict
    4-5 also kept). Reference: one row per unique finding (dataset, image, condition); 'Reference says' present = correct."""
    from openpyxl import load_workbook
    ws = load_workbook(book, read_only=True, data_only=True)["All rows"]
    it = ws.iter_rows(values_only=True)
    H = next(it)
    R = [dict(zip(H, tuple(v) + (None,) * (len(H) - len(v)))) for v in it]
    R = [r for r in R if r["Row type"] == "MedGemma stated" and r["Condition"] not in EXCLUDED
         and r["CheXagent shown"] in ("Agree", "Not agree")]
    out = []
    for doc, label in (("Dr Franco", "Dr. Franco"), ("Dr Siddarth", "Dr. Siddharth")):
        F = {}
        for r in R:
            if r["Doctor"] == doc:
                F.setdefault((r["Dataset"], r["Current image"], r["Condition"]), []).append(r)
        rows = [sorted(v, key=lambda x: x["Form"] not in ("A", "B"))[0] for v in F.values()]
        row = {"label": label, "short": label}
        for cx in ("Agree", "Not agree"):
            sc = [x["Score: MedGemma finding"] for x in rows
                  if x["CheXagent shown"] == cx and x["Score: MedGemma finding"] is not None]
            row[cx] = (sum(v >= CORRECT_MIN for v in sc), len(sc))
            row[cx + " 4-5"] = (sum(v >= 4 for v in sc), len(sc))
        out.append(row)
    U = {}
    for r in R:
        U.setdefault((r["Dataset"], r["Current image"], r["Condition"]), r)
    row = {"label": "Reference report", "short": "Reference"}
    for cx in ("Agree", "Not agree"):
        g = [x for x in U.values() if x["CheXagent shown"] == cx]
        row[cx] = (sum(x["Reference says"] == "present" for x in g), len(g))
    out.append(row)
    return out


def boost_result(book):
    """Correct findings: MedGemma alone vs MedGemma plus the findings only CheXagent stated ('CheXagent only' rows).
    Radiologists: one row per finding (Form A / Form B preferred); MedGemma stated -> 'Score: MedGemma finding' 3-5 =
    correct; CheXagent only -> 'Score: CheXagent evidence' 3-5 = correct; blank = not counted. Reference: one row per
    unique finding; 'Reference says' present = correct."""
    from openpyxl import load_workbook
    ws = load_workbook(book, read_only=True, data_only=True)["All rows"]
    it = ws.iter_rows(values_only=True)
    H = next(it)
    R = [dict(zip(H, tuple(v) + (None,) * (len(H) - len(v)))) for v in it]
    R = [r for r in R if r["Row type"] in ("MedGemma stated", "CheXagent only") and r["Condition"] not in EXCLUDED]
    col = {"MedGemma stated": "Score: MedGemma finding", "CheXagent only": "Score: CheXagent evidence"}
    out = []
    for doc, label in (("Dr Franco", "Dr. Franco"), ("Dr Siddarth", "Dr. Siddharth"), (None, "Reference report")):
        F = {}
        for r in R:
            if doc is None or r["Doctor"] == doc:
                F.setdefault((r["Dataset"], r["Current image"], r["Condition"], r["Row type"]), []).append(r)
        rows = [sorted(v, key=lambda x: x["Form"] not in ("A", "B"))[0] for v in F.values()]
        row = {"label": label}
        for rt, key in (("MedGemma stated", "mg"), ("CheXagent only", "cx")):
            g = [x for x in rows if x["Row type"] == rt]
            if doc is None:
                v = [x["Reference says"] == "present" for x in g]
            else:
                v = [x[col[rt]] >= CORRECT_MIN for x in g if x[col[rt]] is not None]
            row[key] = (sum(v), len(v))
        out.append(row)
    return out


NAVY, BLUE, ORANGE, LIGHT = "1F3A5F", "2A78D6", "EB6834", "86B6EF"
# all eight comparisons; each radiologist's two model comparisons sit side by side
PROFESSOR_PAIRS = [(lab.replace(" (extra)", ""), a, b) for lab, a, b in
                   (PAIRS[0], PAIRS[1], PAIRS[2], PAIRS[3], PAIRS[7], PAIRS[6], PAIRS[4], PAIRS[5])]
QUESTIONS = [("MedGemma finding", "Is MedGemma's finding right?"),
             ("CheXagent evidence", "Is CheXagent's Agree / Not agree right?"),
             ("MedGemma change", "Is MedGemma's change (better / worse / same) right?"),
             ("CheXagent grounding", "Is CheXagent's box in the right place?")]


def two_doctor_counts(book):
    """Findings both radiologists scored (19-case form): same vs different verdict per scoring question (3-5 correct)."""
    from openpyxl import load_workbook
    src = load_workbook(book, read_only=True, data_only=True)["Two doctors compared"]
    it = src.iter_rows(values_only=True)
    H = next(it)
    R = []
    for v in it:
        r = dict(zip(H, tuple(v) + (None,) * (len(H) - len(v))))
        if r["Form"] == "Summary":
            break
        if r["Condition"] and r["Condition"] not in EXCLUDED:
            R.append(r)
    out = {}
    for d, _ in QUESTIONS:
        pr = [(r[f"{d}: Dr Franco"], r[f"{d}: Dr Siddarth"]) for r in R
              if r[f"{d}: Dr Franco"] is not None and r[f"{d}: Dr Siddarth"] is not None]
        out[d] = (sum((a >= CORRECT_MIN) == (b >= CORRECT_MIN) for a, b in pr), len(pr))
    return out, len(R), len({r["Case"] for r in R})


def two_doctor_by_condition(book, min_findings=3):
    """Per condition, findings both radiologists scored: how many of their verdicts differ on the two core questions
    (MedGemma finding, CheXagent evidence; 3-5 correct). Conditions with fewer than `min_findings` findings are pooled
    as 'Other'. Also: for the condition with most disagreement, who called it present more often (MedGemma-finding
    question), and how many differing score pairs were just 2 vs 3."""
    from openpyxl import load_workbook
    src = load_workbook(book, read_only=True, data_only=True)["Two doctors compared"]
    it = src.iter_rows(values_only=True)
    H = next(it)
    R = []
    for v in it:
        r = dict(zip(H, tuple(v) + (None,) * (len(H) - len(v))))
        if r["Form"] == "Summary":
            break
        if r["Condition"] and r["Condition"] not in EXCLUDED:
            R.append(r)
    core = ("MedGemma finding", "CheXagent evidence")
    per, n_diff, n_23 = {}, 0, 0
    for r in R:
        c = per.setdefault(r["Condition"], {"findings": 0, "scores": 0, "differ": 0, "F_present": 0, "S_present": 0})
        c["findings"] += 1
        for d in core:
            a, b = r[f"{d}: Dr Franco"], r[f"{d}: Dr Siddarth"]
            if a is None or b is None:
                continue
            c["scores"] += 1
            if (a >= CORRECT_MIN) != (b >= CORRECT_MIN):
                c["differ"] += 1
                n_diff += 1
                n_23 += {a, b} == {2, 3}
                if d == "MedGemma finding":  # who says the condition is present
                    stated = r["Row type"] == "MedGemma stated"
                    f_present = (a >= CORRECT_MIN) == stated
                    c["F_present" if f_present else "S_present"] += 1
    big = {k: v for k, v in per.items() if v["findings"] >= min_findings}
    small = [v for k, v in per.items() if v["findings"] < min_findings]
    rows = sorted(big.items(), key=lambda kv: -kv[1]["differ"] / kv[1]["scores"])
    other = {f: sum(v[f] for v in small) for f in ("findings", "scores", "differ")}
    return rows, other, len(small), n_diff, n_23


def scope_counts(book):
    """What was evaluated: per radiologist and combined, number of forms (PDFs), cases (X-ray pairs), findings
    (condition on one X-ray) and condition types. All conditions, nothing left out; 'No findings' rows count as a case
    but not as a finding."""
    from openpyxl import load_workbook
    ws = load_workbook(book, read_only=True, data_only=True)["All rows"]
    it = ws.iter_rows(values_only=True)
    H = next(it)
    R = [dict(zip(H, tuple(v) + (None,) * (len(H) - len(v)))) for v in it]

    def count(rows):
        fnd = [r for r in rows if r["Condition"] and r["Row type"] != "No findings"]
        return {"forms": len({(r["Doctor"], r["Form"]) for r in rows}),
                "cases": len({(r["Dataset"], r["Current image"]) for r in rows}),
                "findings": len({(r["Dataset"], r["Current image"], r["Condition"]) for r in fnd}),
                "conditions": len({r["Condition"] for r in fnd})}
    out = [("Dr. Franco", count([r for r in R if r["Doctor"] == "Dr Franco"])),
           ("Dr. Siddharth", count([r for r in R if r["Doctor"] == "Dr Siddarth"])),
           ("Both combined (unique)", count(R))]
    key = lambda r: (r["Dataset"], r["Current image"])  # noqa: E731
    both = {key(r) for r in R if r["Doctor"] == "Dr Franco"} & {key(r) for r in R if r["Doctor"] == "Dr Siddarth"}
    fk = lambda r: (r["Dataset"], r["Current image"], r["Condition"])  # noqa: E731
    fb = ({fk(r) for r in R if r["Doctor"] == "Dr Franco" and r["Condition"] and r["Row type"] != "No findings"}
          & {fk(r) for r in R if r["Doctor"] == "Dr Siddarth" and r["Condition"] and r["Row type"] != "No findings"})
    return out, len(both), len(fb)


class Sheet:
    """Small layout helper for the shared Summary tab."""

    def __init__(self, ws):
        from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
        self.ws, self.A, self.Bd, self.F, self.P = ws, Alignment, Border, Font, PatternFill
        self.thin = Side(style="thin", color="BFBFBF")

    def text(self, t, size=10, bold=False, italic=False, color="000000", width=10):
        ws = self.ws
        ws.append([t])
        c = ws.cell(row=ws.max_row, column=1)
        c.font = self.F(size=size, bold=bold, italic=italic, color=color)
        c.alignment = self.A(wrap_text=True, vertical="top")
        if width > 1:
            ws.merge_cells(start_row=ws.max_row, start_column=1, end_row=ws.max_row, end_column=width)
        lines = max(1, -(-len(t) // 175)) if width > 1 else 1
        ws.row_dimensions[ws.max_row].height = max(15, lines * (size + 5))

    def gap(self, k=1):
        for _ in range(k):
            self.ws.append([])

    def section(self, number, question, message):
        self.gap()
        self.text(f"{number}. {question}", size=13, bold=True, color=NAVY)
        self.text("Key message: " + message, size=11, bold=True)

    def header(self, cols, fills=None, height=46):
        ws = self.ws
        ws.append(cols)
        for j, c in enumerate(ws[ws.max_row][:len(cols)], 1):
            fill = (fills or {}).get(j, NAVY)
            c.font = self.F(bold=True, color="000000" if fill == LIGHT else "FFFFFF")
            c.fill = self.P("solid", fgColor=fill)
            c.alignment = self.A(wrap_text=True, vertical="center", horizontal="center")
        ws.row_dimensions[ws.max_row].height = height
        return ws.max_row

    def row(self, vals, pct_cols=(), bold=False):
        ws = self.ws
        ws.append(vals)
        for j, c in enumerate(ws[ws.max_row][:len(vals)], 1):
            c.border = self.Bd(top=self.thin, bottom=self.thin, left=self.thin, right=self.thin)
            c.alignment = self.A(horizontal="left" if j == 1 else "center", vertical="center", wrap_text=True)
            c.font = self.F(bold=bold or j in pct_cols, size=11 if j in pct_cols else 10)
            if j in pct_cols:
                c.number_format = "0%"
        return ws.max_row


def bar_chart(ws, title, cats, series, anchor, horizontal=False, stacked=False, height=8.0, counts=False):
    from openpyxl.chart import BarChart, Reference
    from openpyxl.chart.label import DataLabelList
    from openpyxl.chart.series import SeriesLabel
    from openpyxl.chart.shapes import GraphicalProperties
    from openpyxl.chart.text import RichText
    from openpyxl.drawing.line import LineProperties
    from openpyxl.drawing.text import CharacterProperties, Paragraph, ParagraphProperties
    ch = BarChart()
    ch.type = "bar" if horizontal else "col"
    ch.grouping, ch.overlap, ch.gapWidth = ("percentStacked", 100, 60) if stacked else ("clustered", -10, 80)
    if counts:
        ch.grouping, ch.overlap, ch.gapWidth = "stacked", 100, 80
    ch.title = title
    ch.y_axis.number_format = "0" if counts else "0%"
    if counts:
        ch.y_axis.scaling.min = 0
    else:
        ch.y_axis.scaling.min, ch.y_axis.scaling.max, ch.y_axis.majorUnit = 0, 1, 0.25
    if stacked:
        ch.y_axis.majorGridlines = None
    else:
        ch.y_axis.majorGridlines.spPr = GraphicalProperties(ln=LineProperties(solidFill="E6E6E6"))
    if horizontal:
        ch.x_axis.scaling.orientation = "maxMin"
    ch.x_axis.delete = ch.y_axis.delete = False
    for (col, r0, r1), colr, name, white in series:
        ch.add_data(Reference(ws, min_col=col, min_row=r0, max_row=r1), titles_from_data=False)
        s_ = ch.series[-1]
        s_.tx = SeriesLabel(v=name)
        s_.graphicalProperties.solidFill = colr
        s_.graphicalProperties.line.solidFill = "FFFFFF"
        s_.dLbls = DataLabelList()
        s_.dLbls.showVal, s_.dLbls.numFmt = True, "0" if counts else "0%"
        s_.dLbls.showSerName = s_.dLbls.showCatName = s_.dLbls.showLegendKey = s_.dLbls.showPercent = False
        if white:
            s_.dLbls.txPr = RichText(p=[Paragraph(pPr=ParagraphProperties(defRPr=CharacterProperties(
                solidFill="FFFFFF", b=True)), endParaRPr=CharacterProperties())])
    col, r0, r1 = cats
    ch.set_categories(Reference(ws, min_col=col, min_row=r0, max_row=r1))
    ch.legend.position = "b"
    ch.legend.overlay = False
    ch.title.overlay = False
    ch.width, ch.height = 22, height
    ws.add_chart(ch, anchor)


def main():
    from openpyxl import load_workbook
    F, info = findings_book(BOOK)
    rows = []
    allf = []
    for name, conds in GROUPS:
        fs = [f for f in F.values() if f["cond"] in conds]
        if name in MERGE:
            fs = merge(fs)
        allf += fs
        rows.append((name, fs))
    rows.append(("All disorders", allf))
    K = key_result(BOOK)
    TD, n_td, cases_td = two_doctor_counts(BOOK)
    B = boost_result(BOOK)
    SC, sc_both_cases, sc_both_findings = scope_counts(BOOK)
    TC, TC_other, TC_nsmall, td_diff, td_23 = two_doctor_by_condition(BOOK)
    tc5 = [kv for kv in TC if kv[1]["findings"] >= 5]
    worst, best = tc5[0], tc5[-1]
    pd_ = lambda v: f"{int(100 * v['differ'] / v['scores'] + 0.5)}%"  # noqa: E731
    w_name, wv = worst[0], worst[1]
    w_who = ("Dr. Franco" if wv["F_present"] > wv["S_present"] else "Dr. Siddharth")
    w_more = max(wv["F_present"], wv["S_present"])
    w_split = wv["F_present"] + wv["S_present"]
    wb = load_workbook(BOOK)
    for t in (TAB, *OLD_TABS):
        if t in wb.sheetnames:
            del wb[t]
    ws = wb.create_sheet(TAB, 0)
    for w in wb.worksheets:
        w.sheet_view.tabSelected = w.title == TAB
    wb.active = 0
    S = Sheet(ws)
    pc = lambda k, n: f"{int(100 * k / n + 0.5)}%"  # noqa: E731  (round half up, as Excel shows it)
    fr, sd, ref = K
    allrow = dict(rows)["All disorders"]
    gtf, gts = agree(allrow, "GT", "F"), agree(allrow, "GT", "S")
    mgcx = agree(allrow, "MG", "CX")
    CORE = ("MedGemma finding", "CheXagent evidence")  # overall stat: finding + CheXagent check only (no change / box)
    td_k, td_n = sum(TD[d][0] for d in CORE), sum(TD[d][1] for d in CORE)
    td_same = td_k / td_n
    ci = {r["short"]: newcombe(*r["Agree"], *r["Not agree"]) for r in K}
    wrong = lambda kn: (kn[1] - kn[0], kn[1])  # noqa: E731  (right, n) -> (wrong, n)
    pool = {cx: (fr[cx][0] + sd[cx][0], fr[cx][1] + sd[cx][1]) for cx in ("Agree", "Not agree")}
    wa, wn = wrong(pool["Agree"]), wrong(pool["Not agree"])
    ratio = round(2 * (wn[0] / wn[1]) / (wa[0] / wa[1])) / 2
    times = {1.5: "one and a half times", 2.0: "twice", 2.5: "two and a half times", 3.0: "three times"}.get(
        ratio, f"{ratio:g} times")
    wpc = lambda kn: f"{kn[0]} of {kn[1]} ({pc(*kn)})"  # noqa: E731
    unsure = [k for k, (lo, _) in ci.items() if lo <= 0]

    # ---------------- title and key messages
    S.text("SUMMARY: radiologist evaluation of MedGemma reports checked by CheXagent", size=15, bold=True, color=NAVY)
    S.text("Two radiologists (Dr. Franco, Dr. Siddharth) scored MedGemma's findings and CheXagent's check from 1 to 5. "
           "Scoring rule used everywhere: 3, 4 or 5 = correct; 1 or 2 = incorrect. "
           "n = how many findings a number is based on (a finding = one condition on one X-ray).", size=10)
    S.gap()
    S.text("WHAT WAS EVALUATED", size=12, bold=True, color=NAVY)
    for name, c in SC:
        lead = f"{name}:" if name.startswith("Both") else f"Across {c['forms']} PDFs {name} evaluated:"
        S.text(f"{lead} {c['cases']} cases comprising {c['findings']} findings, {c['conditions']} conditions",
               size=10.5, bold=name.startswith("Both"))
    S.text(f"Scored by both radiologists: {sc_both_cases} cases, {sc_both_findings} findings. "
           "(case = one X-ray pair, prior and current; finding = one condition on one X-ray. Counts include every "
           "condition; the tables below leave out emphysema and pleural thickening and use only the findings each "
           "question needs.)", size=9, italic=True, color="555555")
    S.gap()
    S.text("KEY MESSAGES", size=12, bold=True, color=NAVY)
    msgs = [
        "1. CheXagent also finds things MedGemma missed. Adding CheXagent's own findings to MedGemma's gave more "
        "correct findings: " + "; ".join(
            f"{b['label']} {b['mg'][0]} -> {b['mg'][0] + b['cx'][0]} (+{pc(b['cx'][0], b['mg'][0])})" for b in B[:2])
        + ". The cost: some added findings were wrong (" + ", ".join(
            f"{b['cx'][1] - b['cx'][0]} of {b['cx'][1]} for {b['label']}" for b in B) + "), so they still need a doctor's check.",
        f"2. CheXagent works as a warning flag. When CheXagent said 'Not agree', MedGemma's finding was about {times} "
        f"as likely to be wrong ({pc(*wn)} vs {pc(*wa)}, both radiologists together). Same direction for each "
        "radiologist and the reference report" + (f", but the numbers are small and for {', '.join(unsure)} the gap "
                                                   "could be chance." if unsure else "."),
        f"3. The two radiologists themselves gave the same verdict {100 * td_same:.0f}% of the time when judging "
        f"MedGemma's finding and CheXagent's Agree / Not agree (n = {td_n} scores: {n_td} findings on {cases_td} X-ray "
        f"pairs, two questions each). They agreed most on {best[0]} and least on {w_name} ({pd_(wv)} of verdicts "
        f"differed; {w_who} called it present more often).",
        f"4. Each radiologist agreed with the reference report only about half the time (Dr. Franco {100 * gtf[0]:.0f}%, "
        f"Dr. Siddharth {100 * gts[0]:.0f}%). Neither the reference report nor a single radiologist is a perfect truth.",
        "5. What this does NOT show: that CheXagent reads X-rays better than MedGemma, or that the system improves "
        "diagnosis. CheXagent's 'Agree' is not a guarantee, and 'Not agree' means 'look again', not 'wrong'.",
    ]
    for m in msgs:
        S.text(m, size=10.5)

    # ---------------- Q1: boost from CheXagent's own findings
    S.section(1, "Do we find more correct findings when CheXagent is added on top of MedGemma?",
              "Yes. CheXagent also points out findings that MedGemma did not mention, and the radiologists judged most "
              "of them correct. " + " ".join(
                  f"{b['label']}: MedGemma alone had {b['mg'][0]} correct findings; with CheXagent's extra findings "
                  f"there were {b['mg'][0] + b['cx'][0]} (+{pc(b['cx'][0], b['mg'][0])})." for b in B[:2])
              + " The cost: some of CheXagent's extra findings were wrong (" + "; ".join(
                  f"{b['label']}: {b['cx'][1] - b['cx'][0]} of {b['cx'][1]}" for b in B)
              + "). So CheXagent's extra findings still need a doctor's check.")
    S.text("How to read: dark = correct findings MedGemma found on its own; light = extra correct findings that only "
           "CheXagent found. Taller bar = more correct findings in total. 'Boost' = how many more correct findings "
           "there are with CheXagent added.", size=10)
    h = S.header(["Judged by (who decided if a finding was right)",
                  "Correct findings: MedGemma alone (count)", "Extra correct findings CheXagent added (count)",
                  "Correct findings: MedGemma + CheXagent (count)", "Boost (% more correct findings)",
                  "Cost: extra findings CheXagent added that were wrong (count)"],
                 fills={2: NAVY, 3: LIGHT}, height=78)
    for b in B:
        (km, nm), (kc, nc) = b["mg"], b["cx"]
        S.row([b["label"], km, kc, km + kc, f"+{pc(kc, km)}", nc - kc], pct_cols=(5,))
    last = ws.max_row
    S.text("Radiologists: a MedGemma finding is correct if they scored it 3-5; an extra CheXagent finding is correct if "
           "they scored CheXagent's evidence 3-5. Reference report: correct = the finding is in the reference report "
           "(each finding counted once). Emphysema and pleural thickening are left out.", size=9, italic=True,
           color="555555")
    bar_chart(ws, "Correct findings: MedGemma alone, plus what CheXagent added", (1, h + 1, last),
              [((2, h + 1, last), NAVY, "MedGemma alone", True), ((3, h + 1, last), LIGHT, "Extra from CheXagent",
                                                                  False)],
              f"A{ws.max_row + 2}", counts=True)
    S.gap(19)

    # ---------------- Q2a: warning flag (framed as wrong findings)
    S.section(2, "Does CheXagent's check tell which MedGemma findings to trust?",
              f"Yes, as a warning flag. When CheXagent said 'Not agree', MedGemma's finding was about {times} as likely "
              f"to be wrong: {pc(*wn)} wrong vs {pc(*wa)} when CheXagent agreed. But 'Not agree' does not mean wrong: "
              f"most of those findings ({pc(wn[1] - wn[0], wn[1])}) were still right, so it means 'look again'.")
    S.text("How to read: one bar for each CheXagent verdict, both radiologists together. Blue = the radiologist said "
           "MedGemma's finding was right; orange = wrong. A bigger orange part = more wrong findings.", size=10)
    h = S.header(["CheXagent's verdict on MedGemma's finding", "n (findings scored)", "Judged right (%)",
                  "Judged wrong (%)"], fills={3: BLUE, 4: ORANGE}, height=46)
    for cx, lab in (("Agree", "CheXagent AGREED"), ("Not agree", "CheXagent did NOT agree")):
        k, n = pool[cx]
        S.row([lab, n, k / n, (n - k) / n], pct_cols=(3, 4))
    last = ws.max_row
    bar_chart(ws, "Was MedGemma's finding right? (both radiologists)", (1, h + 1, last),
              [((3, h + 1, last), BLUE, "Judged right", True), ((4, h + 1, last), ORANGE, "Judged wrong", True)],
              f"A{ws.max_row + 2}", horizontal=True, stacked=True, height=5.5)
    S.gap(14)
    S.text("Each judge separately: how many of MedGemma's findings were wrong", size=10, bold=True)
    S.header(["Judged by", "When CheXagent AGREED: wrong", "When CheXagent did NOT agree: wrong"],
             fills={2: BLUE, 3: ORANGE}, height=46)
    for r in K:
        lab = r["label"] + (" (wrong = not in the report)" if r["short"] == "Reference" else "")
        S.row([lab, wpc(wrong(r["Agree"])), wpc(wrong(r["Not agree"]))])
    S.row(["Both radiologists together", wpc(wa), wpc(wn)], bold=True)
    S.text("Radiologists: wrong = they scored MedGemma's finding 1 or 2. Reference report: wrong = the finding is not "
           "in the reference report. 'Both radiologists together' counts a finding twice if both scored it.", size=9,
           italic=True, color="555555")
    S.gap()

    # ---------------- Q2
    S.section(3, "How often do the two radiologists agree with each other?",
              f"About {100 * td_same:.0f}% of the time. Even experts differ, so no AI should be expected to match one "
              "radiologist perfectly.")
    S.text(f"How to read: only the 19-case form was scored by both radiologists (n = {n_td} findings on {cases_td} X-ray "
           "pairs). Light = same verdict, dark = one said correct and the other incorrect.", size=10)
    h = S.header(["Scoring question (what the radiologists were asked)", "n (findings both radiologists scored)",
                  "Same verdict (both said correct, or both said incorrect)",
                  "Different verdict (one said correct, the other incorrect)"], fills={3: LIGHT}, height=62)
    for d, q in QUESTIONS:
        k, n = TD[d]
        S.row([q, n, k / n if n else 0, (n - k) / n if n else 0], pct_cols=(3, 4))
    last = ws.max_row
    S.row(["Overall (first two questions only)", td_n, td_same, 1 - td_same], pct_cols=(3, 4), bold=True)
    S.text("The overall % uses only MedGemma's finding and CheXagent's Agree / Not agree. MedGemma's change and "
           "CheXagent's box are shown for reference but not included in it.", size=9, italic=True, color="555555")
    bar_chart(ws, "Do the two radiologists give the same verdict?", (1, h + 1, last),
              [((3, h + 1, last), LIGHT, "Same verdict", False), ((4, h + 1, last), NAVY, "Different verdict", True)],
              f"A{ws.max_row + 2}", horizontal=True, stacked=True, height=7.0)
    S.gap(16)
    S.text("Every finding where they differ is listed in the 'Two doctors compared' tab.", size=9, italic=True,
           color="555555")
    S.gap()
    S.text(f"Which conditions do they disagree on? They agreed most on {best[0]} (verdicts differed {pd_(best[1])}) and "
           f"least on {w_name} ({pd_(wv)} differed). For {w_name}, when they split on MedGemma's finding, {w_who} "
           f"called it present in {w_more} of {w_split} cases: judging this condition on an X-ray is partly a matter of "
           f"opinion. Also, {td_23} of the {td_diff} different verdicts were just a 2 vs a 3 (almost the same opinion, "
           "but on opposite sides of the correct / incorrect line).", size=10, bold=True)
    S.header(["Condition", "n (findings both radiologists scored)",
              "Scores compared (2 questions per finding)", "Different verdict (% of scores compared)"],
             fills={4: NAVY}, height=62)
    for name, v in TC:
        S.row([name.capitalize(), v["findings"], v["scores"], v["differ"] / v["scores"]], pct_cols=(4,))
    if TC_other["scores"]:
        S.row([f"Other ({TC_nsmall} conditions with 1-2 findings each)", TC_other["findings"], TC_other["scores"],
               TC_other["differ"] / TC_other["scores"]], pct_cols=(4,))
    S.text("Only MedGemma's finding and CheXagent's Agree / Not agree are counted. Emphysema and pleural thickening are "
           "left out (they also had many differences). Few findings per condition, so treat these as rough.", size=9,
           italic=True, color="555555")

    # ---------------- Q3
    S.section(4, "Per disorder: how often do the reference report, the radiologists, MedGemma and CheXagent agree "
                 "that the finding is present?",
              f"Agreement is modest everywhere: each radiologist matched the reference report about half the time, and "
              f"MedGemma and CheXagent agreed on presence {100 * mgcx[0]:.0f}% of the time. Each radiologist agreed "
              f"slightly more with CheXagent than with MedGemma (Dr. Franco {100 * agree(allrow, 'CX', 'F')[0]:.0f}% vs "
              f"{100 * agree(allrow, 'MG', 'F')[0]:.0f}%, Dr. Siddharth {100 * agree(allrow, 'CX', 'S')[0]:.0f}% vs "
              f"{100 * agree(allrow, 'MG', 'S')[0]:.0f}%), a small difference. Most disorders have few findings, so "
              "per-disorder numbers are rough.")
    S.text("How to read: each cell = % of findings where the two sources say the same thing (present or absent). "
           "(of N) = the number of findings where both sources gave a verdict. GT = reference report (ground truth); "
           "Dr. F = Dr. Franco; Dr. S = Dr. Siddharth. A radiologist's verdict comes from their score of the model's "
           "statement (e.g. MedGemma says 'effusion' scored 3-5 = the radiologist says effusion is present).", size=10)
    S.header(["Disorders", "Events per GT (findings the reference report says are present, of all findings)"]
             + [f"{p[0]} (% that say the same)" for p in PROFESSOR_PAIRS], height=80)
    for name, fs in rows:
        cells = [name, f"{sum(f['GT'] == 'present' for f in fs)} of {len(fs)}"]
        for _, a, b in PROFESSOR_PAIRS:
            po, _, n = agree(fs, a, b)
            cells.append("-" if po is None else f"{100 * po:.0f}% (of {n})")
        S.row(cells, bold=name == "All disorders")
    S.text("'-' = no finding was scored by both sources.", size=9, italic=True, color="555555")

    # ---------------- method notes
    S.gap()
    S.text("NOTES ON METHOD (short)", size=11, bold=True, color=NAVY)
    for t in [
        "Each finding is counted once, even if it appeared on more than one form. If the same radiologist scored it "
        "twice, Dr. Franco's Form A score and Dr. Siddharth's Form B score are used (Form B choice still to be "
        f"confirmed; {info['franco_dup']} and {info['siddharth_dup']} such findings).",
        "Emphysema and pleural thickening are left out (not reliably judged on a chest X-ray). Consolidation, opacity "
        "and infiltrate are combined.",
        "Sections 1 and 2 are exploratory looks chosen after seeing the scores (not planned in advance); numbers are "
        "small.",
        "Section 2, difference in % wrong (CheXagent did not agree minus agreed) with its likely range (95% confidence "
        "interval; if it includes 0, the gap could be chance): " + "; ".join(
            f"{r['label']} {100 * (r['Agree'][0] / r['Agree'][1] - r['Not agree'][0] / r['Not agree'][1]):+.0f} points "
            f"({100 * ci[r['short']][0]:+.0f} to {100 * ci[r['short']][1]:+.0f})" for r in K) + ".",
        "This workbook contains MIMIC-CXR content: share only with group members covered by the PhysioNet data use "
        "agreement.",
    ]:
        S.text("- " + t, size=9.5)
    ws.column_dimensions["A"].width = 44
    ws.column_dimensions["B"].width = 18
    for col in "CDEFGHIJ":
        ws.column_dimensions[col].width = 17
    ws.column_dimensions["F"].width = 27  # the gap column in section 1 ("+21 points (likely +1 to +38)")
    wb.save(BOOK)
    print(f"tab '{TAB}' written to {BOOK}")
    print(info)
    for m in msgs:
        print(m)


if __name__ == "__main__":
    main()
