"""Numerical traceability for the journal-oriented manuscript (build_manuscript_journal.py).

Reuses the 165 source-specific entries of manuscript_v18_traceability.py (same sources, same patterns) and maps each
entry's revision-18 location to its location in the journal manuscript: a main-text section or a supplementary
appendix (S1-S13). A value passes only if it is found in its own source section AND in its mapped location.
Also checks the values drawn in the new Figures 4-6. Read-only; writes a new time-stamped report.

    .venv/Scripts/python -I experiments/manuscript_journal_traceability.py logs/manuscript_journal_ryai_<time>.docx [builder file name]
"""
import importlib.util
import re
import sys
import time
from pathlib import Path

import docx

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("t18", HERE / "manuscript_v18_traceability.py")
T = importlib.util.module_from_spec(spec)
spec.loader.exec_module(T)
OUT = T.RES / f"manuscript_journal_traceability_{time.strftime('%Y%m%d-%H%M%S')}.md"


def sections(path):
    D = docx.Document(path)
    paras = {id(p._p): p for p in D.paragraphs}
    tables = {id(t._tbl): t for t in D.tables}
    sec, out = "Front", {}
    for el in D.element.body.iterchildren():
        if id(el) in paras:
            p = paras[id(el)]
            t = p.text.strip()
            if p.style.name.startswith("Heading"):
                m = re.match(r"^Appendix (S\d+)\.", t)
                sec = m.group(1) if m else (t.split()[0].rstrip(".") if t[:1].isdigit() else t)
            out[sec] = out.get(sec, "") + " " + p.text
        elif id(el) in tables:
            out[sec] = out.get(sec, "") + " " + " | ".join(c.text for r in tables[id(el)].rows for c in r.cells)
    return out


def v18_loc(e):
    """Location in revision 18 (same logic as manuscript_v18_traceability.main)."""
    TABMAP = {"Table 6": "Table 5", "Table 9": "Table 6", "Table 8": "Table 7", "Table 7": "Table 8",
              "Table 10": "Table 9", "Table 16": "Table 15", "Table 5": "Table 4"}
    loc = e["loc"]
    if loc in TABMAP:
        loc = TABMAP[loc]
    elif loc == "4.3":
        loc = "4.4" if e["exp"].startswith("Engine") else "4.2"
    elif loc in ("4.2", "4.4"):
        loc = "4.3"
    elif loc == "4.7":
        loc = "4.5"
    elif loc == "3.6":
        loc = "3.7"
    if loc == "4.5" and "Fused" in e["metric"]:
        loc = "4.2"
    if loc == "Abstract" and e["metric"] == "SUPPORTING LR range":
        loc, e["value"] = "4.4", "from 11.1 (atelectasis) to 21.3"
    if loc == "Abstract" and e["metric"] == "Cardiomegaly refuted positives":
        loc = "4.4"
    return loc


MAIN_RAD = {"MedGemma findings correct": "3.4", "Change correct": "3.1", "Boxes correct": "3.4",
            "Flag marks incorrect findings": "3.4", "Flag marks correct findings": "3.4", "Additional findings": "3.4"}
LAT_MAIN = ("CheXagent side-free LR+", "CheXagent follows wrong side", "MAIRA-2 follows wrong side",
            "MAIRA-2 side-free LR+", "CheXagent opposite side 14% to 86%", "MAIRA-2 opposite side 41% to 99%")


def journal_loc(e, loc):
    tab = {"Table 4": "S2", "Table 5": "S7", "Table 6": "S7", "Table 7": "S4", "Table 8": "3.3", "Table 9": "3.4",
           "Table 15": "2.5"}
    if loc in tab:
        return tab[loc]
    if loc == "Abstract":
        return "3.2" if e["metric"].startswith("Fine-tuned + CheXagent minus alone") else "Abstract"
    if loc == "4.1":
        return "3.1"
    if loc == "4.2":
        if e["exp"].startswith("E2"):
            return "S3"
        if e["exp"].startswith("E5, MAIRA-2"):
            return "S5"
        return "3.2"
    if loc == "4.3":
        return "3.2" if e["metric"] in LAT_MAIN else "S4"
    if loc == "4.4":
        return "3.3" if e["value"] in ("from 11.1 (atelectasis) to 21.3", "0 of 358") else "S8"
    if loc == "4.5":
        if e["exp"].startswith("E4"):
            return "S7"
        return MAIN_RAD.get(e["metric"], "S11")
    return {"3.7": "S9", "3.8": "2.6", "3.2": "2.2", "4.6": "S7", "S7": "S7"}.get(loc, loc)


def main(path):
    secs = sections(path)
    E = T.entries(T.radiologist_counts(), T.editing_counts())
    rows, n_ok, moved = [], 0, {}
    for e in E:
        l18 = v18_loc(e)
        loc = journal_loc(e, l18)
        moved[(l18, loc)] = moved.get((l18, loc), 0) + 1
        if e["method"] == "extracted":
            text = e["text"] if e.get("text") is not None else T.section(e["src"], e["sect"])
            pat = e["pat"] if any(ch in e["pat"] for ch in ("\\", "[^")) else re.escape(e["pat"])
            src_ok = re.search(pat, text) is not None
            where = f"`{Path(str(e['src'])).name}`" + (f" § {e['sect']}" if e.get("sect") else "")
        else:
            src_ok, where = bool(e["ok"]), f"`{Path(str(e['src'])).name}`"
        ms = " ".join(v for k, v in secs.items() if k == loc or k.startswith(loc + "."))
        ms_ok = e["value"].replace("-", "−") in ms or e["value"] in ms
        n_ok += src_ok and ms_ok
        rows.append(f"| {l18} | {loc} | {e['exp']} | {e['metric']} | {e['value']} | {where} | "
                    f"{'pass' if src_ok else '**FAIL**'} | {'pass' if ms_ok else '**FAIL**'} |")
    # Figure 6 values typed into the builder (FIGDATA), checked against the radiologist recalculation
    code = (HERE / (sys.argv[2] if len(sys.argv) > 2 else "build_manuscript_journal.py")).read_text(encoding="utf-8")
    rad = T.RAD_FILE.read_text(encoding="utf-8")
    summ = T.workbook_text(T.BOOK, "Summary")
    figchecks = [
        ('"Both readers": ((10, 60), (27, 73))', "10/60 = 17%" in rad and "27/73 = 37%" in rad),
        ('"Reader A": ((6, 38), (15, 41))', "6/38 = 16%" in rad and "15/41 = 37%" in rad),
        ('"Reader B": ((4, 22), (12, 32))', "4/22 = 18%" in rad and "12/32 = 38%" in rad),
        ('"Rated incorrect": (27, 37), "Rated correct": (46, 96)', 27 + 10 == 37 and (73 - 27) + (60 - 10) == 96
         and "133 rated findings (60 Agree + 73 Not agree)" in rad),
        ('"additional": {"Reader A": (28, 41), "Reader B": (12, 13)}',
         "Dr. Franco 59 28 87 +47% 13" in summ and "Dr. Siddharth 38 12 50 +32% 1" in summ),
    ]
    for frag, ok in figchecks:
        ok = ok and frag in code
        n_ok += ok
        rows.append(f"| - | Figure 6 (typed) | Radiologist review | Figure data | {frag} | `{T.RAD_FILE.name}`, workbook "
                    f"Summary | {'pass' if ok else '**FAIL**'} | n/a |")
    for frag in ('get_tr("Trained + CheXagent A")', 'get_ra("CheXagent alone")', "free = wrong - b + c"):
        ok = frag in code
        n_ok += ok
        rows.append(f"| - | Figures 4-5 (read from files) | E4 / E1 | Figure data read at build time | `{frag}` | "
                    f"`edv_trained.md`, `review_analyses.md`, `vindr_grounding_amendment.md` | "
                    f"{'pass' if ok else '**FAIL**'} | n/a |")
    hdr = [f"# Journal manuscript: numerical traceability ({time.strftime('%Y-%m-%d %H:%M')})", "",
           f"Manuscript: `{path}`. Entries and source patterns are those of revision 18; each value is checked in its "
           "own source section and in its mapped location in the journal manuscript (main-text section or "
           "supplementary appendix).", "", f"Entries: {len(rows)}; both checks pass: {n_ok}.", "",
           "## Where revision-18 values now appear", "", "| Revision 18 | Journal manuscript | Entries |",
           "|---|---|---|"] + [f"| {a} | {b} | {n} |" for (a, b), n in sorted(moved.items())] + [
           "", "## Entries", "", "| Rev. 18 location | Journal location | Experiment / dataset | Metric | Value | "
           "Source | Source check | Manuscript check |", "|---|---|---|---|---|---|---|---|"]
    OUT.write_text("\n".join(hdr + rows) + "\n", encoding="utf-8")
    print(OUT, f"{n_ok}/{len(rows)}")


if __name__ == "__main__":
    main(sys.argv[1])
