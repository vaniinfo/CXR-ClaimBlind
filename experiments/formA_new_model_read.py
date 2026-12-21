"""Read the old (scored-page) and new model reports of a scored form with ONE reader, for a fair side-by-side.

For each case and each of the two reports:
  - MedGemma findings: the study's 13-condition reading (comparison_edv_pdf.ground_truth_locations with
    edv_improvement.CONDITIONS and EXTRA_RULES, as in edv_trained.read); stated = present (1.0) or possible (0.5);
    the side comes from comparison_edv_pdf.report_side, as on the scored NIH pages;
  - MedGemma change (vs prior): edv_change.read_claims for the stated conditions (quote-checked).

The reader model is an argument (default qwen4:latest), so both reports here are read by the same model; the
values on the scored pages are left as they were.

    python experiments/formA_new_model_read.py <scored form.pdf> <reports dir> <with-context dir> <out.json> [reader]
"""

import sys as _sys, pathlib as _pathlib  # noqa: E401
_root = str(_pathlib.Path(__file__).resolve().parents[1])  # repository root, for medrax.paths
_root in _sys.path or _sys.path.append(_root)
from medrax import paths as cxr_paths  # noqa: E402,F401
import json
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
import comparison_edv_pdf as C  # noqa: E402
import edv_change as X  # noqa: E402
import edv_improvement as E  # noqa: E402
from formA_add_new_model_pages import scored_report  # noqa: E402
from pypdf import PdfReader  # noqa: E402


def read(extractor, report):
    ans = C.ground_truth_locations(extractor, report, E.CONDITIONS, with_evidence=True, extra_rules=E.EXTRA_RULES)
    rows = {}
    for c, a in ans.items():
        if a[0] == C.NOT_IN_GT:
            continue
        side = {"both": "bilateral", "right": "right", "left": "left"}.get(C.report_side(report, c))
        possible = "(possible)" in a[0]
        name = (f"{side} {c}" if side else c)
        rows[c] = {"name": name[0].upper() + name[1:] + (" (possible)" if possible else ""),
                   "score": 0.5 if possible else 1.0, "evidence": a[1]}
    if rows:
        claims = X.read_claims(extractor, report, sorted(rows))
        for c in rows:
            claim, ev = claims.get(c, ("no change stated", ""))
            rows[c]["change"], rows[c]["change_evidence"] = claim, ev
    return rows


def main():
    src, rep_dir, ctx_dir, out = sys.argv[1:5]
    reader = sys.argv[5] if len(sys.argv) > 5 else "qwen4:latest"
    out = Path(out)
    if out.exists():
        raise SystemExit(f"{out} already exists; not overwriting")
    extractor = C.make_extractor(reader)
    pages = PdfReader(src).pages
    result = {"reader": reader, "date": time.strftime("%Y-%m-%d %H:%M:%S"), "cases": []}
    for k in range(1, len(pages) + 1):
        old = scored_report(pages[k - 1].extract_text())
        ctx = Path(ctx_dir) / f"case_{k:02d}.json"
        meta = json.loads((ctx if ctx.exists() else Path(rep_dir) / f"case_{k:02d}.json").read_text(encoding="utf-8"))
        t = time.time()
        result["cases"].append({"case": k, "new_with_context": ctx.exists(), "old_report": old,
                                "new_report": meta["report"], "old": read(extractor, old),
                                "new": read(extractor, meta["report"])})
        c = result["cases"][-1]
        print(f"case {k}: old {[(r['name'], r['change']) for r in c['old'].values()]} | "
              f"new {[(r['name'], r['change']) for r in c['new'].values()]}  ({time.time() - t:.0f} s)", flush=True)
    result["temperature"] = getattr(extractor, "temperature", 0)  # None = the model's default (it refused 0)
    out.write_text(json.dumps(result, indent=1), encoding="utf-8")
    if C.is_external_reader(reader):
        print("->", out)
        return
    req = urllib.request.Request("http://localhost:11434/api/generate", method="POST",
                                 data=json.dumps({"model": reader, "keep_alive": 0}).encode())
    urllib.request.urlopen(req, timeout=60).read()  # free the GPU
    print("->", out)


if __name__ == "__main__":
    main()
