"""Compare two report readers on the same form A reports (old and new MedGemma versions), and score each against
the radiologist's calls.

Inputs: two reader JSONs from experiments/formA_new_model_read.py (same cases, same report texts) and the
radiologist workbook (sheet "Franco A", column "Doctor says (from scores)", scores 3-5 = correct).
Output: a Markdown report next to the first reader JSON (new time-stamped file; nothing is overwritten).

    python experiments/formA_reader_compare.py <reader A .json> <reader B .json>
"""

import sys as _sys, pathlib as _pathlib  # noqa: E401
_root = str(_pathlib.Path(__file__).resolve().parents[1])  # repository root, for medrax.paths
_root in _sys.path or _sys.path.append(_root)
from medrax import paths as cxr_paths  # noqa: E402  machine-specific locations (see .env.example)
import json
import sys
import time
from pathlib import Path

import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parent))
import edv_improvement as E  # noqa: E402

WORKBOOK = Path(cxr_paths.DATA) / "doctor_response" / "doctor_responses.xlsx"


def kappa(pairs):
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    pa, pb = sum(a for a, _ in pairs) / n, sum(b for _, b in pairs) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def doctor_rows():
    wb = openpyxl.load_workbook(WORKBOOK, read_only=True)
    rows = list(wb["Franco A"].iter_rows(values_only=True))
    ix = {h: i for i, h in enumerate(rows[0])}
    out = []
    for x in rows[1:]:
        case, cond, doc = x[ix["Case"]], x[ix["Condition"]], x[ix["Doctor says (from scores)"]]
        if cond in E.CONDITIONS and doc in ("present", "absent"):
            out.append({"case": case, "cond": cond, "doc": doc == "present",
                        "chex": str(x[ix["CheXagent verdict (engine)"]]).startswith("Supported")})
    return out


def score_table(rows, rd, label):
    P = sum(r["doc"] for r in rows)
    cols = [("Old MedGemma", lambda r: r["cond"] in rd[r["case"]]["old"]),
            ("New MedGemma", lambda r: r["cond"] in rd[r["case"]]["new"]),
            ("CheXagent", lambda r: r["chex"])]
    stats = []
    for name, f in cols:
        s = [r for r in rows if f(r)]
        fp = sum(not r["doc"] for r in s)
        stats.append((len(s), fp, f"{100 * fp / len(s):.0f}%" if s else "-", f"{len(s) - fp} of {P}"))
    lines = [f"**Reader: {label}**", "", "| | Old MedGemma | New MedGemma | CheXagent |", "|---|---|---|---|"]
    for k, title in enumerate(["Findings stated (graded)", "Judged absent by Dr. Franco (false)",
                               "Share of stated findings that were false", "His present findings it reported"]):
        lines.append(f"| {title} | " + " | ".join(str(st[k]) for st in stats) + " |")
    return lines


def main():
    a_path, b_path = map(Path, sys.argv[1:3])
    A, B = (json.loads(p.read_text(encoding="utf-8")) for p in (a_path, b_path))
    ra, rb = ({c["case"]: c for c in X["cases"]} for X in (A, B))
    assert ra.keys() == rb.keys()
    for k in ra:  # same report texts, or the comparison means nothing
        assert ra[k]["old_report"] == rb[k]["old_report"] and ra[k]["new_report"] == rb[k]["new_report"], k
    la = f"{A['reader']} (temperature {A.get('temperature', 0)})"
    lb = f"{B['reader']} (temperature {B.get('temperature', 0) if B.get('temperature', 0) is not None else 'model default'})"

    pres, chg, diffs = [], [], []
    for k in sorted(ra):
        for ver in ("old", "new"):
            fa, fb = ra[k][ver], rb[k][ver]
            for c in E.CONDITIONS:
                pres.append((c in fa, c in fb))
                if (c in fa) != (c in fb):
                    who = A["reader"] if c in fa else B["reader"]
                    ev = (fa.get(c) or fb.get(c))["evidence"]
                    diffs.append(f"| {k} | {ver} | {c} | only {who} | {ev[:110]} |")
                elif c in fa:
                    chg.append((fa[c]["change"], fb[c]["change"], k, ver, c))
    agree = sum(a == b for a, b in pres)
    side_diff = [(k, v, c, ra[k][v][c]["name"], rb[k][v][c]["name"]) for k in sorted(ra) for v in ("old", "new")
                 for c in ra[k][v] if c in rb[k][v] and ra[k][v][c]["name"] != rb[k][v][c]["name"]]
    ch_agree = sum(a == b for a, b, *_ in chg)

    rows = doctor_rows()
    out = [f"# Report reader comparison on form A: {A['reader']} vs {B['reader']}", "",
           f"Generated {time.strftime('%Y-%m-%d %H:%M:%S')} by experiments/formA_reader_compare.py.", "",
           f"- Reader A: {la}, file `{a_path.name}`",
           f"- Reader B: {lb}, file `{b_path.name}`",
           "- Same 20 cases and the same report texts (old version from the scored pages; new version c1639f9).",
           "- Same prompts: the study's 13-condition reading (quote-checked) and change reading.", "",
           "## Agreement between the two readers", "",
           f"- Presence (13 conditions x 20 cases x 2 report versions = {len(pres)} decisions): "
           f"agree on {agree} ({100 * agree / len(pres):.1f}%), Cohen's kappa {kappa(pres):.2f}.",
           f"- Stated by A: {sum(a for a, _ in pres)}; stated by B: {sum(b for _, b in pres)}; "
           f"stated by both: {sum(a and b for a, b in pres)}.",
           f"- Change category, where both readers found the condition: same answer on {ch_agree} of {len(chg)}.",
           f"- Name differs (side or 'possible'), where both found the condition: {len(side_diff)}.", "",
           "### Presence disagreements", "", "| Case | Report | Condition | Stated by | Quote |", "|---|---|---|---|---|",
           *diffs, "", "### Change disagreements", "", f"| Case | Report | Condition | {A['reader']} | {B['reader']} |",
           "|---|---|---|---|---|",
           *[f"| {k} | {v} | {c} | {a} | {b} |" for a, b, k, v, c in chg if a != b], "",
           "### Name differences (side or certainty)", "", f"| Case | Report | {A['reader']} | {B['reader']} |",
           "|---|---|---|---|", *[f"| {k} | {v} | {na} | {nb} |" for k, v, c, na, nb in side_diff], "",
           "## Against Dr. Franco's calls (62 graded rows, 13 study conditions)", ""]
    out += score_table(rows, ra, la) + [""] + score_table(rows, rb, lb) + [
        "", "CheXagent's column does not depend on the reader (it never sees the report). The graded rows were built "
        "around the old model's report, so they favor the old version; findings no row covers are not counted."]
    dest = a_path.parent / f"reader_compare_{time.strftime('%Y%m%d-%H%M%S')}.md"
    dest.write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out[:16]))
    print("->", dest)


if __name__ == "__main__":
    main()
