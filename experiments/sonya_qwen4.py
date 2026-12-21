"""Qwen4 (local Ollama 'qwen4:latest') single-image reports on the 20 Sonya patients, same masked frontal image
and same report prompt as base MedGemma in sonya_reports.py; then the same reader (CXR_READER_MODEL) reads them.

Steps:
    run [--think low|medium|high]   -> logs/sonya/qwen4_reports.jsonl (appends; skips patients already done)
    read                            -> logs/sonya/qwen4_labels.jsonl (separate from labels.jsonl; never overwritten)
    test PT [--think ...]           -> print one report, write nothing

Ollama: QWEN_URL (default http://localhost:11434) serves qwen4; READER_URL (default http://localhost:11434)
serves the reader (CXR_READER_MODEL). They can differ when the two models live in different Ollama model folders.
Temperature 0, top_k 1 (deterministic as far as Ollama allows). Site patient data: outputs stay in logs/sonya/.
"""

import sys as _sys, pathlib as _pathlib  # noqa: E401
_root = str(_pathlib.Path(__file__).resolve().parents[1])  # repository root, for medrax.paths
_root in _sys.path or _sys.path.append(_root)
from medrax import paths as cxr_paths  # noqa: E402  machine-specific locations (see .env.example)
import base64
import io
import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT), str(HERE)]
import sonya_reports as S  # noqa: E402

MODEL = "qwen4:latest"
QWEN_URL = os.environ.get("QWEN_URL", "http://localhost:11434")
READER_URL = os.environ.get("READER_URL", "http://localhost:11434")
REPORTS = S.OUT / "qwen4_reports.jsonl"
LABELS = S.OUT / "qwen4_labels.jsonl"
PROMPT = (ROOT / "medrax" / "docs" / "medgemma_report_prompt.txt").read_text(encoding="utf-8").strip()
NUM_PREDICT = 8192


def think_arg():
    if "--think" in sys.argv:
        return sys.argv[sys.argv.index("--think") + 1]
    return False


def digest():
    req = urllib.request.Request(f"{QWEN_URL}/api/show", data=json.dumps({"model": MODEL}).encode())
    try:
        tags = json.load(urllib.request.urlopen(f"{QWEN_URL}/api/tags", timeout=30))["models"]
        return next((m["digest"] for m in tags if m["name"] == MODEL), "")
    except Exception:
        return ""


def generate(rec, think):
    from PIL import Image
    image = Image.open(rec["masked"]).convert("RGB")
    image.thumbnail((1024, 1024))
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    body = {"model": MODEL, "stream": False, "think": think,
            "options": {"temperature": 0, "top_k": 1, "seed": 0, "num_predict": NUM_PREDICT},
            "messages": [{"role": "user", "content": PROMPT, "images": [base64.b64encode(buf.getvalue()).decode()]}]}
    t0 = time.time()
    req = urllib.request.Request(f"{QWEN_URL}/api/chat", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    out = json.load(urllib.request.urlopen(req, timeout=3600))
    msg = out["message"]
    return {"report": re.sub(r"<think>.*?</think>", "", msg.get("content", ""), flags=re.S).strip(),
            "thinking": msg.get("thinking", ""), "seconds": round(time.time() - t0, 1),
            "eval_count": out.get("eval_count"), "done_reason": out.get("done_reason")}


def done():
    if not REPORTS.exists():
        return set()
    return {json.loads(l)["pt"] for l in REPORTS.read_text(encoding="utf-8").splitlines() if l.strip()}


def run():
    think, dg = think_arg(), digest()
    for r in S.inputs():
        if r["pt"] in done():
            continue
        g = generate(r, think)
        rec = {"pt": r["pt"], "image": r["image"], "model": f"ollama {MODEL}", "digest": dg, "think": think,
               "temperature": 0, "top_k": 1, "seed": 0, "num_predict": NUM_PREDICT, **g}
        with REPORTS.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
        print(f"qwen4 pt{r['pt']} ({g['seconds']}s, {g['eval_count']} tok, {g['done_reason']}): "
              f"{g['report'][:90]!r}", flush=True)


def test():
    pt = int(sys.argv[2])
    r = next(x for x in S.inputs() if x["pt"] == pt)
    g = generate(r, think_arg())
    print(json.dumps({k: v for k, v in g.items() if k != "thinking"}, indent=1))
    print("thinking chars:", len(g["thinking"]))


def read(reports=None, labels_path=None, source="qwen4"):
    """Read each report for the 13 conditions with the same reader as sonya_reports.read(). Reused by sonya_maira.py."""
    REPORTS_, LABELS_ = reports or REPORTS, labels_path or LABELS
    import comparison_edv_pdf as C
    import edv_improvement as E
    from langchain_openai import ChatOpenAI
    recs = [json.loads(l) for l in REPORTS_.read_text(encoding="utf-8").splitlines() if l.strip()]
    if len(recs) < 20:
        raise SystemExit(f"only {len(recs)} of 20 reports written; run first")
    have = set()
    if LABELS_.exists():
        have = {json.loads(l)["pt"] for l in LABELS_.read_text(encoding="utf-8").splitlines() if l.strip()}
    extractor = ChatOpenAI(model=cxr_paths.READER_MODEL, temperature=0, base_url=f"{READER_URL}/v1",
                           api_key="ollama", extra_body={"think": False})   # same settings as C.make_extractor
    for r in recs:
        if r["pt"] in have:
            continue
        ans = C.ground_truth_locations(extractor, r["report"], E.CONDITIONS, with_evidence=True,
                                       extra_rules=E.EXTRA_RULES)
        labels = {c: {"answer": x[0], "evidence": x[1],     # same encoding as sonya_reports.read()
                      "score": 0.0 if x[0] == C.NOT_IN_GT else 0.5 if "(possible)" in x[0] else 1.0}
                  for c, x in ans.items()}
        with LABELS_.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"source": source, "pt": r["pt"], "labels": labels}) + "\n")
        print(f"read {source} pt{r['pt']}:", [c for c in E.CONDITIONS if labels[c]["score"] > 0], flush=True)


if __name__ == "__main__":
    {"run": run, "read": read, "test": test}[sys.argv[1]]()
