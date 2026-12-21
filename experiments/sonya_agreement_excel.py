"""Excel workbook: how often each model's single-image output agreed with the site radiologist's report
(the reference, called 'ground truth' by the team) on the 20 Sonya patients, for the 13 study conditions.

Read-only on logs/sonya/{labels.jsonl, chexagent_reports.jsonl, inputs.json} (written by sonya_reports.py).
Writes a new time-stamped workbook to git-ignored logs/sonya/ (site patient data: research team only).

Counting rule (same as the PDF): a source 'states' a condition when the reader marked it present
(score 1). 'Possible' (hedged) findings are not counted as present; they are counted in their own columns.

    .venv/Scripts/python -I experiments/sonya_agreement_excel.py
"""
import json
import math
import sys
import time
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import sonya_reports as S  # noqa: E402
import edv_improvement as E  # noqa: E402
from chexagent_reliability import decide  # noqa: E402
from medrax.evidence import EvidenceEngine  # noqa: E402

# CheXagent is used in this project only to answer "Is there {condition}?" for the 13 conditions (chex_yesno).
# Its own written report is excluded by default; --with-chexagent-report adds it back (prose-only reading).
WITH_CHEX_REPORT = "--with-chexagent-report" in sys.argv
MODELS = [("base", "Base MedGemma 1.5"), ("trained", "Trained MedGemma"), ("chexagent", "CheXagent report"),
          ("chex_yesno", "CheXagent (yes/no question per condition)"), ("nvreason", "NV-Reason-CXR")]
if not WITH_CHEX_REPORT:
    MODELS.remove(("chexagent", "CheXagent report"))
QWEN4_LABELS = Path(S.OUT) / "qwen4_labels.jsonl"   # from sonya_qwen4.py; added as a column when present
MAIRA_LABELS = Path(S.OUT) / "maira_labels.jsonl"   # from sonya_maira.py
if MAIRA_LABELS.exists():
    MODELS.insert(4, ("maira", "MAIRA-2"))
if QWEN4_LABELS.exists():
    MODELS.append(("qwen4", "Qwen4 (general model)"))
# Documented corrections of reader errors on the SITE report (reference). labels.jsonl is never edited;
# corrections are applied here and listed on the 'Corrections' sheet with before/after counts.
CORRECTIONS = Path(S.OUT) / "reference_corrections.json"
# CheXagent read with box-code (localization token) areas removed: only prose counts as a report.
PROSE_ONLY = Path(S.OUT) / "chexagent_prose_only_labels.jsonl"   # from sonya_chexagent_prose_only.py
USE_PROSE = WITH_CHEX_REPORT and PROSE_ONLY.is_file()
CHILD = {7, 8, 9, 15, 20}
HEAD = PatternFill("solid", fgColor="DCE6F1")
GREEN, RED, AMBER = (PatternFill("solid", fgColor=c) for c in ("E2F0D9", "F8D7DA", "FFF2CC"))
STATUS = {"FOUND": "Supported", "UNCERTAIN": "Indeterminate", "AGAINST": "Requires confirmation"}


def wilson(k, n, z=1.96):
    if n == 0:
        return None, None
    p, d = k / n, 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0, c - h), min(1, c + h)


def corrections():
    return json.loads(CORRECTIONS.read_text(encoding="utf-8")) if CORRECTIONS.exists() else []


def load(apply_corrections=True):
    recs = S.inputs()
    fix = {(x["pt"], x["condition"]): x for x in corrections()} if apply_corrections else {}
    lab = {}
    lines = S.LABELS.read_text(encoding="utf-8").splitlines()
    for extra in (QWEN4_LABELS, MAIRA_LABELS):
        if extra.exists():
            lines += extra.read_text(encoding="utf-8").splitlines()
    for l in filter(str.strip, lines):
        d = json.loads(l)
        lab[(d["source"], d["pt"])] = d["labels"]
    if apply_corrections and USE_PROSE:
        for l in PROSE_ONLY.read_text(encoding="utf-8").splitlines():
            if l.strip():
                d = json.loads(l)
                lab[("chexagent", d["pt"])] = d["labels"]
    chex = S.jl(S.FILES["chexagent"])
    engine = EvidenceEngine()
    rows = []   # one per patient x condition
    for r in recs:
        pt = r["pt"]
        for c in E.CONDITIONS:
            ref = lab[("reference", pt)][c]
            note = ""
            if (pt, c) in fix:
                ref = fix[(pt, c)]["corrected"]
                note = (f"CORRECTED (see Corrections sheet). Reader had: {fix[(pt, c)]['reader_output']['answer']} "
                        f"- \"{fix[(pt, c)]['reader_output']['evidence']}\"")
            row = {"pt": pt, "image": r["image"], "flag": S.FLAGS.get(pt, ""), "condition": c,
                   "ref_score": ref["score"], "ref_answer": ref["answer"], "ref_evidence": ref["evidence"] or note}
            for m, _ in MODELS:
                if m == "chex_yesno":
                    p = chex[pt]["p_present"][c]
                    st = decide(engine, c, p) if p is not None else None
                    row[m] = {"score": 1.0 if st == "FOUND" else 0.0, "answer": STATUS.get(st, "no answer"),
                              "verdict": st, "p": p,
                              "evidence": f"p(yes) = {p}" if p is not None else ""}
                else:
                    row[m] = lab[(m, pt)][c]
            rows.append(row)
    return recs, rows


def counts(rows, m):
    k = {"site": 0, "agreed": 0, "missed": 0, "extra": 0, "both_silent": 0, "site_possible": 0,
         "possible_also": 0, "model_possible_only": 0}
    for r in rows:
        site, said = r["ref_score"] >= 1, r[m]["score"] >= 1
        k["site"] += site
        k["agreed"] += site and said
        k["missed"] += site and not said
        if r["ref_score"] == 0:
            k["extra"] += said
            k["both_silent"] += not said and r[m]["score"] == 0
            k["model_possible_only"] += 0 < r[m]["score"] < 1
        if 0 < r["ref_score"] < 1:
            k["site_possible"] += 1
            k["possible_also"] += r[m]["score"] > 0
    return k


def verdict(r, m):
    """'pos' / 'ind' / 'neg' for one model on one patient-condition pair."""
    a = r[m]
    if m == "chex_yesno":
        return {"FOUND": "pos", "UNCERTAIN": "ind"}.get(a["verdict"], "neg")
    return "pos" if a["score"] >= 1 else "ind" if a["score"] > 0 else "neg"


def auc(pairs):
    """Mann-Whitney AUC, ties = 0.5. pairs = [(score, label)]."""
    pos = [s for s, y in pairs if y]
    neg = [s for s, y in pairs if not y]
    if not pos or not neg:
        return None
    return sum((p > n) + 0.5 * (p == n) for p in pos for n in neg) / (len(pos) * len(neg))


def auc_with_ci(rows, m, n_boot=2000, seed=20261205):
    """AUC over pairs with a definite site label (present vs not mentioned; site 'possible' excluded).
    Score: CheXagent p(yes); report models 1 / 0.5 / 0. CI: 2000 patient-level bootstrap resamples."""
    import random
    score = (lambda r: r[m]["p"]) if m == "chex_yesno" else (lambda r: r[m]["score"])
    by_pt = {}
    for r in rows:
        if r["ref_score"] in (0, 1):
            by_pt.setdefault(r["pt"], []).append((score(r), r["ref_score"] == 1))
    est = auc([x for v in by_pt.values() for x in v])
    rng, pts, boots = random.Random(seed), sorted(by_pt), []
    for _ in range(n_boot):
        a = auc([x for pt in (rng.choice(pts) for _ in pts) for x in by_pt[pt]])
        if a is not None:
            boots.append(a)
    boots.sort()
    return est, boots[int(0.025 * len(boots))], boots[int(0.975 * len(boots)) - 1]


def style_header(ws, row=1):
    for c in ws[row]:
        c.font, c.fill = Font(bold=True), HEAD
        c.alignment = Alignment(wrap_text=True, vertical="top")


def widths(ws, ws_w):
    for i, w in enumerate(ws_w, 1):
        ws.column_dimensions[get_column_letter(i)].width = w


def pct(k, n):
    return round(k / n, 3) if n else None


def main():
    recs, rows = load()
    wb = Workbook()

    # ---- Summary
    ws = wb.active
    ws.title = "Summary"
    ws.append(["Agreement of each model with the site radiologist's report (reference), 13 conditions x patients"])
    ws["A1"].font = Font(bold=True, size=13)
    ws.append(["Counts, not accuracy: 20 site-chosen patients, one radiologist's report as reference. 'Missed' and "
               "'extra' are disagreements with that report, not proven errors."])
    ws.append([])
    head = ["Patients", "Model", "Site report states present (n)", "Model also states it (agreed)",
            "Agreed %", "95% CI low", "95% CI high", "Model silent (missed)",
            "Model states, site report silent ('extra')", "Both silent", "Site 'possible' findings (n)",
            "…of which model mentions (yes or possible)", "Model 'possible' only, site silent"]
    for title, subset in (("All 20 patients", rows),
                          ("Adults only (15; infants/neonates pt7, 8, 9, 15, 20 removed)",
                           [r for r in rows if r["pt"] not in CHILD])):
        ws.append(head)
        style_header(ws, ws.max_row)
        for m, name in MODELS:
            k = counts(subset, m)
            lo, hi = wilson(k["agreed"], k["site"])
            ws.append([title, name, k["site"], k["agreed"], pct(k["agreed"], k["site"]),
                       round(lo, 3) if lo is not None else None, round(hi, 3) if hi is not None else None,
                       k["missed"], k["extra"], k["both_silent"], k["site_possible"], k["possible_also"],
                       k["model_possible_only"]])
            for col in "EFG":
                ws[f"{col}{ws.max_row}"].number_format = "0%"
        ws.append([])
    ws.append(["Total patient-condition pairs: 20 x 13 = 260 (adults: 195). CI = 95% Wilson interval; very wide "
               "at this sample size."])
    if corrections() or USE_PROSE:
        ws.append([f"These counts include {len(corrections())} documented correction(s) of the reader's reading of "
                   "the site report" + ("; for CheXagent's report, only prose is read (box-code output removed; pt9 = no "
                   "usable report)" if USE_PROSE else "") + ". See the Corrections sheet for the counts before correction."])
        ws.cell(ws.max_row, 1).font = Font(bold=True, color="9C5700")
    widths(ws, [26, 24, 14, 14, 10, 10, 10, 12, 16, 10, 12, 16, 14])
    ws.row_dimensions[4].height = 60

    # ---- By condition
    wc = wb.create_sheet("By condition")
    wc.append(["Condition", "Site states present (n)"] +
              [f"{n}: {w}" for _, n in MODELS for w in ("agreed", "extra")])
    style_header(wc)
    for c in E.CONDITIONS:
        sub = [r for r in rows if r["condition"] == c]
        line = [c, sum(r["ref_score"] >= 1 for r in sub)]
        for m, _ in MODELS:
            k = counts(sub, m)
            line += [k["agreed"], k["extra"]]
        wc.append(line)
    widths(wc, [20, 12] + [11] * (2 * len(MODELS)))
    wc.row_dimensions[1].height = 48

    # ---- By patient
    wp = wb.create_sheet("By patient")
    wp.append(["Patient", "Image used", "Flag", "Site states present (n)", "Site states present (conditions)"] +
              [f"{n}: {w}" for _, n in MODELS for w in ("agreed", "missed", "extra")])
    style_header(wp)
    for r in recs:
        sub = [x for x in rows if x["pt"] == r["pt"]]
        line = [f"pt{r['pt']}", r["image"], S.FLAGS.get(r["pt"], ""), sum(x["ref_score"] >= 1 for x in sub),
                ", ".join(x["condition"] for x in sub if x["ref_score"] >= 1)]
        for m, _ in MODELS:
            k = counts(sub, m)
            line += [k["agreed"], k["missed"], k["extra"]]
        wp.append(line)
    widths(wp, [8, 10, 26, 10, 30] + [9] * (3 * len(MODELS)))
    wp.row_dimensions[1].height = 60

    # ---- Detail
    wd = wb.create_sheet("Detail")
    wd.append(["Patient", "Flag", "Condition", "Site report", "Site evidence"] +
              [x for _, n in MODELS for x in (n, f"{n}: result", f"{n}: evidence")])
    style_header(wd)

    def word(a):
        if a["score"] == 0:
            return "-"
        return ("Possible" if a["score"] < 1 else "Yes") + ": " + a["answer"].replace(" (possible)", "")

    for r in rows:
        ref = {"score": r["ref_score"], "answer": r["ref_answer"]}
        line = [f"pt{r['pt']}", r["flag"], r["condition"], word(ref), r["ref_evidence"]]
        results = []
        for m, _ in MODELS:
            a = r[m]
            site, said = r["ref_score"] >= 1, a["score"] >= 1
            res = ("agreed" if site and said else "missed" if site else "extra" if said
                   else "possible only" if a["score"] > 0 else "both silent" if r["ref_score"] == 0
                   else "site possible, model silent")
            ans = a["answer"] if m == "chex_yesno" else word(a)
            line += [ans, res, a["evidence"]]
            results.append(res)
        wd.append(line)
        for i, res in enumerate(results):
            cell = wd.cell(wd.max_row, 7 + 3 * i)
            cell.fill = {"agreed": GREEN, "missed": RED, "extra": AMBER}.get(res, PatternFill())
    widths(wd, [8, 14, 18, 22, 40] + [20, 12, 36] * len(MODELS))
    wd.freeze_panes = "D2"
    wd.auto_filter.ref = wd.dimensions

    # ---- Corrections
    if corrections() or USE_PROSE:
        wx = wb.create_sheet("Corrections")
        wx.append(["Patient", "Condition", "Reader's reading of the site report", "Site report sentence",
                   "Corrected to", "Reason", "Decided"])
        style_header(wx)
        for x in corrections():
            wx.append([f"pt{x['pt']}", x["condition"], x["reader_output"]["answer"], x["reader_output"]["evidence"],
                       "Not mentioned" if x["corrected"]["score"] == 0 else x["corrected"]["answer"],
                       x["reason"], x["decided"]])
            for cell in wx[wx.max_row]:
                cell.alignment = Alignment(wrap_text=True, vertical="top")
        if USE_PROSE:
            for l in PROSE_ONLY.read_text(encoding="utf-8").splitlines():
                d = json.loads(l)
                if d["reread"]:
                    wx.append([f"pt{d['pt']}", "CheXagent report (all conditions)",
                               f"Box-code areas {d['dropped_areas']} of 6",
                               "(localization tokens such as '<|ref|> Cardiomegaly <|/ref|> <|box|>...' instead of prose)",
                               "Re-read on prose only" if d["usable"] else "No usable report (nothing stated)",
                               "Box codes are not a radiology report; the reader had counted the labels inside them as "
                               "findings. pt9 output reproduced identically on rerun (greedy decoding).",
                               "2026-12-05, at the user's request"])
                    for cell in wx[wx.max_row]:
                        cell.alignment = Alignment(wrap_text=True, vertical="top")
        wx.append([])
        wx.append(["Counts before vs after all corrections (all 20 patients)"])
        wx.cell(wx.max_row, 1).font = Font(bold=True)
        wx.append(["Model", "Site present (before)", "Agreed (before)", "Missed (before)", "Site present (after)",
                   "Agreed (after)", "Missed (after)", "Extra (before)", "Extra (after)"])
        style_header(wx, wx.max_row)
        _, raw = load(apply_corrections=False)
        for m, name in MODELS:
            b, a = counts(raw, m), counts(rows, m)
            wx.append([name, b["site"], b["agreed"], b["missed"], a["site"], a["agreed"], a["missed"], b["extra"],
                       a["extra"]])
        widths(wx, [24, 14, 22, 40, 14, 60, 30])

    # ---- Verdicts and AUC
    wv = wb.create_sheet("Verdicts and AUC", 1)
    wv.append(["Each model's verdict on the findings the site report states, and AUC over all pairs"])
    wv["A1"].font = Font(bold=True, size=12)
    site_pos = [r for r in rows if r["ref_score"] >= 1]
    site_neg = [r for r in rows if r["ref_score"] == 0]
    wv.append([f"Verdict counts: the {len(site_pos)} site-stated findings. AUC: {len(site_pos)} site-stated vs "
               f"{len(site_neg)} not-mentioned patient-condition pairs (site 'possible' excluded); 95% CI from 2000 "
               "patient-level bootstrap resamples. Very few positives: treat AUC as rough."])
    wv.append([])
    wv.append(["Model", "Positive / Supported", "Indeterminate", "Not identified / Refuted", "AUC", "AUC 95% CI low",
               "AUC 95% CI high", "Score used for AUC",
               "Site not mentioned: Positive / Supported", "Site not mentioned: Indeterminate",
               "Site not mentioned: Not identified / Refuted"])
    style_header(wv, wv.max_row)
    for m, name in MODELS:
        v = [verdict(r, m) for r in site_pos]
        vn = [verdict(r, m) for r in site_neg]
        est, lo, hi = auc_with_ci(rows, m)
        wv.append([name, v.count("pos"), v.count("ind"), v.count("neg"), round(est, 3), round(lo, 3), round(hi, 3),
                   "p(yes), continuous" if m == "chex_yesno" else "report: 1 states / 0.5 possible / 0 not",
                   vn.count("pos"), vn.count("ind"), vn.count("neg")])
        print(f"  VERDICT {name:42s} pos {v.count('pos')} ind {v.count('ind')} neg {v.count('neg')} | "
              f"AUC {est:.3f} [{lo:.3f}-{hi:.3f}] | site-silent pos {vn.count('pos')} ind {vn.count('ind')} "
              f"neg {vn.count('neg')}")
    wv.append([])
    wv.append(["CheXagent: Supported / Indeterminate / Requires confirmation (Evidence Engine cut-offs). Report models: "
               "states the condition / hedged ('possible') / does not mention it. Report models were not asked about "
               "each condition, so 'Not identified' includes silence, not only an explicit 'no'."])
    widths(wv, [40, 12, 12, 14, 8, 9, 9, 30, 14, 14, 14])
    wv.row_dimensions[4].height = 45

    # ---- Notes
    wn = wb.create_sheet("Notes")
    for line in [
        "Data: 20 patients from Dr. Franco's site (Sonya set); one frontal image per patient (pt19 oblique, pt20 "
        "decubitus: no frontal sent); burned-in corner text masked; no prior images (single-image run).",
        "Reference ('ground truth'): the site radiologist's report. It is one reader's report, not verified truth. "
        "A condition the report does not mention is not proven absent, so 'extra' is not proven wrong.",
        "Reading: every report (site and model) was read for the 13 conditions by the same local reader "
        "(the local Qwen reader via Ollama). The reader can misread. All 11 site 'present' readings were checked against "
        "their source sentences; one was wrong (pt7 'improved aeration of the right upper lobe' read as "
        "atelectasis) and is corrected (Corrections sheet). Model readings were not individually checked.",
        "Present = reader score 1; 'possible' (hedged) = score 0.5, not counted as present; counted separately.",
        "Models: Base MedGemma 1.5 (Ollama medgemma1.5:4b, temperature 0); Trained MedGemma "
        "(vaniinfoorg/medgemma_trained @ e346cb15, greedy; trained on prior+current pairs, run here on the current "
        "image only, outside its training format); CheXagent own six-area report; CheXagent yes/no score "
        "('Supported' = at or above the Evidence Engine cut-off; Indeterminate/Requires confirmation = not "
        "counted as stated); NV-Reason-CXR-3B @ 056bd038 (whole output read). Qwen4 (if present): general-purpose "
        "vision-language model, local Ollama qwen4:latest (Q4_K_M), same prompt and image as base MedGemma, "
        "temperature 0, thinking 'low'; not a medical model (sonya_qwen4.py, logs/sonya/qwen4_reports.jsonl). "
        "CheXagent: only its answers to 'Is there {condition}?' for each of the 13 conditions are used (the "
        "project's use of CheXagent); its own written report is not part of this workbook. "
        "MAIRA-2 (if present): microsoft/maira-2 @ 795a2b1c, current frontal only, no clinical information, "
        "greedy, 300 new tokens, same settings as the NIH own-words study (sonya_maira.py).",
        "Infants/neonates (pt7, 8, 9, 15, 20) are outside all models' design; the Summary also shows adults only.",
        "No statistics are meaningful at this size; confidence intervals are shown to make that visible. These "
        "counts do not show improved diagnostic accuracy.",
        "Source files: logs/sonya/labels.jsonl, logs/sonya/chexagent_reports.jsonl, logs/sonya/inputs.json. "
        "Built by experiments/sonya_agreement_excel.py.",
        "Site patient data (de-identified): research team only; do not post online.",
    ]:
        wn.append([line])
        wn.cell(wn.max_row, 1).alignment = Alignment(wrap_text=True, vertical="top")
    wn.column_dimensions["A"].width = 120

    out = S.OUT / f"sonya_agreement_{time.strftime('%Y%m%d-%H%M%S')}.xlsx"
    wb.save(out)
    print(out)
    for m, name in MODELS:
        a, ad = counts(rows, m), counts([r for r in rows if r["pt"] not in CHILD], m)
        print(f"  {name:24s} all: {a['agreed']}/{a['site']} agreed, {a['extra']} extra | "
              f"adults: {ad['agreed']}/{ad['site']} agreed, {ad['extra']} extra")


if __name__ == "__main__":
    main()
