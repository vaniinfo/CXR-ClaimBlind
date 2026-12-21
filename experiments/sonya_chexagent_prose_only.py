"""Re-read CheXagent's six-area reports with localization ('box code') output removed.

CheXagent sometimes answers a report prompt with grounding tokens (<|ref|> label <|/ref|> <|box|> ... <|/box|>)
instead of prose. The reader treated the labels inside those tokens as positive findings. Rule (2026-12-05, at the
user's request): only prose is a usable report; areas containing box codes are dropped before reading. A patient
with no prose left has 'no usable report' (nothing stated; site findings count as missed).

Read-only on logs/sonya/chexagent_reports.jsonl and labels.jsonl. Writes logs/sonya/chexagent_prose_only_labels.jsonl
(one row per patient; unaffected patients copied from labels.jsonl since their text is unchanged).

    READER_URL=http://localhost:11435 .venv/Scripts/python -I experiments/sonya_chexagent_prose_only.py
"""

import sys as _sys, pathlib as _pathlib  # noqa: E401
_root = str(_pathlib.Path(__file__).resolve().parents[1])  # repository root, for medrax.paths
_root in _sys.path or _sys.path.append(_root)
from medrax import paths as cxr_paths  # noqa: E402  machine-specific locations (see .env.example)
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import sonya_reports as S  # noqa: E402

OUT = S.OUT / "chexagent_prose_only_labels.jsonl"
READER_URL = os.environ.get("READER_URL", "http://localhost:11434")


def main():
    import comparison_edv_pdf as C
    import edv_improvement as E
    from langchain_openai import ChatOpenAI
    if OUT.exists():
        raise SystemExit(f"{OUT} exists; not overwriting")
    old = {}
    for l in S.LABELS.read_text(encoding="utf-8").splitlines():
        d = json.loads(l)
        if d["source"] == "chexagent":
            old[d["pt"]] = d["labels"]
    extractor = ChatOpenAI(model=cxr_paths.READER_MODEL, temperature=0, base_url=f"{READER_URL}/v1",
                           api_key="ollama", extra_body={"think": False})
    rows = []
    for r in (json.loads(l) for l in S.FILES["chexagent"].read_text(encoding="utf-8").splitlines() if l.strip()):
        dropped = [i for i, a in enumerate(r["areas"]) if "<|" in a]
        if not dropped:
            rows.append({"source": "chexagent", "pt": r["pt"], "labels": old[r["pt"]], "dropped_areas": [],
                         "usable": True, "reread": False})
            continue
        prose = " ".join(a for i, a in enumerate(r["areas"]) if i not in dropped).strip()
        prose_wo_view = " ".join(a for i, a in enumerate(r["areas"]) if i not in dropped and i > 0).strip()
        if not prose_wo_view:   # nothing beyond the view line (or nothing at all): no usable report
            labels = {c: {"answer": C.NOT_IN_GT, "evidence": "", "score": 0.0} for c in E.CONDITIONS}
        else:
            ans = C.ground_truth_locations(extractor, prose, E.CONDITIONS, with_evidence=True,
                                           extra_rules=E.EXTRA_RULES)
            labels = {c: {"answer": x[0], "evidence": x[1],
                          "score": 0.0 if x[0] == C.NOT_IN_GT else 0.5 if "(possible)" in x[0] else 1.0}
                      for c, x in ans.items()}
        rows.append({"source": "chexagent", "pt": r["pt"], "labels": labels, "dropped_areas": dropped,
                     "usable": bool(prose_wo_view), "reread": True})
        before = [c for c in E.CONDITIONS if old[r["pt"]][c]["score"] > 0]
        after = [c for c in E.CONDITIONS if labels[c]["score"] > 0]
        print(f"pt{r['pt']}: dropped areas {dropped}; usable={bool(prose_wo_view)}; before {before} -> after {after}",
              flush=True)
    OUT.write_text("".join(json.dumps(x) + "\n" for x in rows), encoding="utf-8")
    print(OUT)


if __name__ == "__main__":
    main()
