"""Recalculate the radiologist-evaluation statistics reported in the manuscript from the scored workbook.

Read-only. Uses the workbook's own functions (doctor_scores_to_excel.kappa / agreement_stats; disorder_agreement_tab
wilson / newcombe and its inclusion rules) so the values can be traced to the code that produced the workbook.
Writes a new time-stamped report; never overwrites.

    .venv/Scripts/python -I experiments/radiologist_agreement_recalc.py
"""
import sys as _sys, pathlib as _pathlib  # noqa: E401
_root = str(_pathlib.Path(__file__).resolve().parents[1])  # repository root, for medrax.paths
_root in _sys.path or _sys.path.append(_root)
from medrax import paths as cxr_paths  # noqa: E402  machine-specific locations (see .env.example)
import sys
import time
from pathlib import Path

import openpyxl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from doctor_scores_to_excel import agreement_stats  # noqa: E402
from disorder_agreement_tab import CORRECT_MIN, EXCLUDED, newcombe, wilson  # noqa: E402

BOOK = Path((cxr_paths.DATA + "/doctor_response/doctor_responses.xlsx"))
OUT = HERE / "results" / f"radiologist_agreement_recalc_{time.strftime('%Y%m%d-%H%M%S')}.md"
DIMS = ["Score: MedGemma finding", "Score: CheXagent evidence", "Score: MedGemma change", "Score: CheXagent grounding"]


def pct(k, n):
    lo, hi = wilson(k, n)
    return f"{k}/{n} = {100 * k / n:.0f}% (95% CI {100 * lo:.0f}%, {100 * hi:.0f}%)"


def main():
    ws = openpyxl.load_workbook(BOOK, read_only=True, data_only=True)["All rows"]
    it = ws.iter_rows(values_only=True)
    H = next(it)
    rows = [dict(zip(H, tuple(v) + (None,) * (len(H) - len(v)))) for v in it if v[0]]
    L = [f"# Radiologist evaluation: recalculation ({time.strftime('%Y-%m-%d %H:%M')})", "",
         f"Source: `{BOOK}` (sheet 'All rows'). Scoring rule: {CORRECT_MIN}-5 correct, 1-2 incorrect. Excluded "
         f"conditions where stated: {', '.join(sorted(EXCLUDED))}. Functions: doctor_scores_to_excel.agreement_stats "
         "(linear-weighted kappa, 2,000 bootstrap resamples of findings, seed 20261108); "
         "disorder_agreement_tab.wilson / newcombe (Wilson score; Newcombe hybrid-score interval for a difference).", ""]

    # ---- 1. flag table (disorder_agreement_tab.key_result rule)
    R = [r for r in rows if r["Row type"] == "MedGemma stated" and r["Condition"] not in EXCLUDED]
    shown = {}
    for r in R:
        shown[r["CheXagent shown"]] = shown.get(r["CheXagent shown"], 0) + 1
    L += ["## 1. Verification flags (MedGemma-stated findings)", "",
          "Rule (workbook, `key_result`): per reader, one row per (dataset, current image, condition), form A/B "
          "preferred; only rows whose CheXagent label was 'Agree' or 'Not agree'; finding score present.", "",
          "CheXagent labels among MedGemma-stated rows (all forms, before de-duplication): " +
          ", ".join(f"{k}: {v}" for k, v in sorted(shown.items(), key=lambda x: str(x[0]))), ""]
    tot = {"Agree": [0, 0], "Not agree": [0, 0]}
    other = []
    L += ["| Reader | Agree: incorrect | Not agree: incorrect | Difference (Not agree − Agree), Newcombe 95% CI |",
          "|---|---|---|---|"]
    for doc in ("Dr Franco", "Dr Siddarth"):
        F = {}
        for r in R:
            if r["Doctor"] == doc:
                F.setdefault((r["Dataset"], r["Current image"], r["Condition"]), []).append(r)
        dedup = [sorted(v, key=lambda x: x["Form"] not in ("A", "B"))[0] for v in F.values()]
        res = {}
        for cx in ("Agree", "Not agree"):
            sc = [x["Score: MedGemma finding"] for x in dedup
                  if x["CheXagent shown"] == cx and x["Score: MedGemma finding"] is not None]
            bad = sum(v < CORRECT_MIN for v in sc)
            res[cx] = (bad, len(sc))
            tot[cx][0] += bad
            tot[cx][1] += len(sc)
        other += [(doc, x) for x in dedup if x["CheXagent shown"] not in ("Agree", "Not agree")
                  and x["Score: MedGemma finding"] is not None]
        (a, na), (b, nb) = res["Agree"], res["Not agree"]
        lo, hi = newcombe(b, nb, a, na)
        L.append(f"| {doc} | {pct(a, na)} | {pct(b, nb)} | {100 * (b / nb - a / na):+.0f} points "
                 f"({100 * lo:+.0f}, {100 * hi:+.0f}) |")
    (a, na), (b, nb) = tot["Agree"], tot["Not agree"]
    L.append(f"| Both (rating events) | {pct(a, na)} | {pct(b, nb)} | not computed (rating events are not "
             "independent) |")
    L += ["", f"Rated MedGemma findings with a label other than Agree / Not agree (not in the flag table): "
              f"{len(other)}"]
    for doc, x in other:
        L.append(f"- {doc}, form {x['Form']}, case {x['Case']}, {x['Dataset']}, {x['Condition']}: label "
                 f"'{x['CheXagent shown']}', engine verdict '{x['CheXagent verdict (engine)']}', finding score "
                 f"{x['Score: MedGemma finding']}")
    L += ["", f"So the flag table has {na + nb} rated findings ({na} Agree + {nb} Not agree); with the "
              f"{len(other)} other-label finding(s), {na + nb + len(other)} rated MedGemma findings in total.", ""]

    # ---- 2. inter-reader agreement (workbook pairing: same form, case, condition, row type)
    by = {}
    for r in rows:
        if r["Row type"] != "No findings":
            by.setdefault((r["Form"], r["Case"], r["Condition"], r["Row type"]), {})[r["Doctor"]] = r
    pairs = {k: v for k, v in by.items() if len(v) == 2}
    L += ["## 2. Inter-reader agreement (pairs rated by both readers)", "",
          f"Pairs of rows rated by both readers (same form, case, condition, row type): {len(pairs)}; forms: "
          f"{sorted({k[0] for k in pairs})}; cases: {len({(k[0], k[1]) for k in pairs})}.", "",
          "| Dimension | Set | n | Same verdict (3-5 vs 1-2) | Linear-weighted κ (95% bootstrap CI) |",
          "|---|---|---|---|---|"]
    for dim in DIMS:
        for label, keep in (("all conditions (workbook)", lambda k: True),
                            ("excluding emphysema, pleural thickening", lambda k: k[2] not in EXCLUDED)):
            pr = [(v["Dr Franco"][dim], v["Dr Siddarth"][dim]) for k, v in pairs.items() if keep(k)
                  and v["Dr Franco"][dim] is not None and v["Dr Siddarth"][dim] is not None]
            n, same, _, k, lo, hi = agreement_stats(pr)
            ks = "–" if k is None else f"{k:.2f} ({lo:.2f}, {hi:.2f})"
            L.append(f"| {dim.replace('Score: ', '')} | {label} | {n} | {same} ({100 * same / n:.0f}%) | {ks} |")
    L += ["", "The workbook's 'Agreement summary' sheet reports the 'all conditions' rows. The manuscript's percent "
              "agreement uses the exclusion of emphysema and pleural thickening, so κ should be reported for the "
              "same set.", ""]
    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(OUT)


if __name__ == "__main__":
    main()
