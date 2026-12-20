"""Consistency check of every decimal number and percentage in a built manuscript (.docx) against the sources.

Sources: committed result files (experiments/results/*.md), the frozen engine bundle (cut-offs at 4 decimals and
calibrated ranges), the radiologist workbook (Summary sheet text and recomputed counts with Wilson intervals), and
the Montefiore agreement workbook (Summary and AUC sheets). Each number token in the manuscript (text and tables)
with a decimal point or a percent sign is looked up in that corpus; numbers not found are listed for manual review.
Read-only. Writes a new time-stamped report.

    .venv/Scripts/python -I experiments/manuscript_v14_number_check.py logs/manuscript_v14_<time>.docx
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
import openpyxl

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RES = HERE / "results"
OUT = RES / f"manuscript_v14_number_check_{time.strftime('%Y%m%d-%H%M%S')}.md"
TOKEN = re.compile(r"(?<![\w.])[−-]?\d[\d,]*\.\d+%?|(?<![\w.])\d+%")


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [f"{100 * p:.0f}%", f"{100 * (c - h):.0f}%", f"{100 * (c + h):.0f}%", f"{100 * p:.1f}%"]


def norm(tok):
    return tok.replace("−", "").replace("-", "").replace(",", "").rstrip("%")


def main(path):
    D = docx.Document(path)
    texts = [p.text for p in D.paragraphs]
    for t in D.tables:
        for row in t.rows:
            for cell in row.cells:
                texts.append(cell.text)
    manuscript = "\n".join(texts)

    corpus = []
    for f in sorted(p for p in RES.glob("*.md") if not p.name.startswith("manuscript_v14_number_check")):
        corpus.append(f.read_text(encoding="utf-8", errors="ignore"))
    eng = json.loads((ROOT / "medrax/evidence/evidence_engine_v1.0.json").read_text(encoding="utf-8"))
    for f, v in eng["engines"]["primary"]["findings"].items():
        c = v["cutpoints"]["primary 5 / 0.2"]
        corpus.append(f"{c['p_support']:.4f} {c['p_refute']:.4f} {v['support']['p_min']:g} {v['support']['p_max']:g}")
    wb = openpyxl.load_workbook((cxr_paths.DATA + r"/doctor_response/doctor_responses.xlsx"), read_only=True, data_only=True)
    corpus.append(" ".join(str(c) for r in wb["Summary"].iter_rows(values_only=True) for c in r if c is not None))
    # recomputed radiologist counts (rating events, emphysema / pleural thickening excluded, first-form rule)
    rows = list(wb["All rows"].iter_rows(values_only=True))
    H = rows[0]
    R = [dict(zip(H, r)) for r in rows[1:] if r[0]]
    R = [r for r in R if not (r["Form"] == "MIMIC-19" and r["Scored twice by the same doctor"])]
    R = [r for r in R if r["Condition"] not in ("emphysema", "pleural thickening")]
    ok = lambda s: s is not None and s >= 3  # noqa: E731
    stated = [r for r in R if r["Row type"] == "MedGemma stated"]
    counts = {}
    fnd = [r for r in stated if r["Score: MedGemma finding"] is not None]
    counts["findings"] = (sum(ok(r["Score: MedGemma finding"]) for r in fnd), len(fnd))
    for doc_ in ("Dr Franco", "Dr Siddarth"):
        x = [r for r in fnd if r["Doctor"] == doc_]
        counts[f"findings {doc_}"] = (sum(ok(r["Score: MedGemma finding"]) for r in x), len(x))
    ch = [r for r in stated if r["Score: MedGemma change"] is not None]
    counts["change"] = (sum(ok(r["Score: MedGemma change"]) for r in ch), len(ch))
    bx = [r for r in R if r["Score: CheXagent grounding"] is not None]
    counts["boxes"] = (sum(ok(r["Score: CheXagent grounding"]) for r in bx), len(bx))
    for doc_ in ("Dr Franco", "Dr Siddarth"):
        x = [r for r in bx if r["Doctor"] == doc_]
        counts[f"boxes {doc_}"] = (sum(ok(r["Score: CheXagent grounding"]) for r in x), len(x))
    fixed = {"agree incorrect": (10, 60), "not agree incorrect": (27, 73), "flag caught": (27, 37),
             "flag on correct": (46, 96), "extra A": (28, 41), "extra B": (12, 13), "487/499": (487, 499),
             "3/499": (3, 499), "Montefiore 5/10": (5, 10), "Montefiore 3/10": (3, 10)}
    extra = []
    for k, (a, n) in {**counts, **fixed}.items():
        extra += wilson(a, n)
    corpus.append(" ".join(extra))
    sw = openpyxl.load_workbook(r"logs/sonya/sonya_agreement_20261205-083822.xlsx", read_only=True, data_only=True)
    for sh in ("Summary", "Verdicts and AUC"):
        corpus.append(" ".join(f"{c:.3f} {100 * c:.0f}%" if isinstance(c, float) else str(c)
                               for r in sw[sh].iter_rows(values_only=True) for c in r if c is not None))
    blob = "\n".join(corpus)
    nums = set(norm(t) for t in TOKEN.findall(blob))
    nums |= {n.rstrip("0").rstrip(".") for n in nums if "." in n}

    toks = TOKEN.findall(manuscript)
    seen, missing = {}, {}
    for t in toks:
        n = norm(t)
        key = n.rstrip("0").rstrip(".") if "." in n else n
        hit = n in nums or key in nums
        (seen if hit else missing).setdefault(t, 0)
        if hit:
            seen[t] += 1
        else:
            missing[t] += 1

    def ctx(tok):
        i = manuscript.find(tok)
        return manuscript[max(0, i - 70):i + len(tok) + 30].replace("\n", " ")

    L = [f"# Number check: {Path(path).name} ({time.strftime('%Y-%m-%d %H:%M')})", "",
         "Every token in the manuscript (paragraphs and tables) with a decimal point or a percent sign was looked up "
         "in: experiments/results/*.md, the frozen engine bundle (cut-offs at 4 decimals, calibrated ranges), the "
         "radiologist workbook Summary sheet and recomputed counts with Wilson intervals, and the Montefiore "
         "agreement workbook. Plain integers (counts) are not checked by this script.", "",
         f"- Number tokens: {len(toks)} ({len(seen) + len(missing)} distinct)",
         f"- Found in a source: {sum(seen.values())} ({len(seen)} distinct)",
         f"- Not found (listed for manual review): {sum(missing.values())} ({len(missing)} distinct)", "",
         "Recomputed radiologist counts: " + "; ".join(f"{k} {a}/{n}" for k, (a, n) in counts.items()), "",
         "| Token | Occurrences | First context |", "|---|---|---|"]
    for t, c in sorted(missing.items()):
        L.append(f"| {t} | {c} | …{ctx(t)}… |")
    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(OUT)


if __name__ == "__main__":
    main(sys.argv[1])
