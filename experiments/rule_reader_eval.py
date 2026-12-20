"""Exploratory: does the rule-based reader (rule_reader.py) agree with the LLM report reader, and does report-only
AUC against NIH labels change when it is used instead?

Design (fixed before the test set is read):
- Development set: base MedGemma's 499 longitudinal reports and their LLM-reader labels
  (results/edv_long_medgemma_reports.jsonl, edv_long_medgemma_labels.jsonl). Rules are written and adjusted here only.
- Test set: the fine-tuned MedGemma's 499 reports (results/edv_trained_reports.jsonl, edv_trained_labels.jsonl),
  read once with the frozen rules.
- Measures: per-condition agreement with the LLM reader on the three-level score (stated / possible / not stated)
  and on presence (score > 0), Cohen's kappa on presence; mean report-only AUC over conditions with >= 10 NIH
  positives, rule reader vs LLM reader, with a paired bootstrap CI (2,000 resamples, seed 20261220).
- The LLM reader is not a reference standard (its manual validation is pending); agreement shows consistency only.

    python experiments/rule_reader_eval.py dev     # development set: agreement + disagreement examples
    python experiments/rule_reader_eval.py test    # test set (run once): writes results/rule_reader_eval_<time>.md
"""
import sys as _sys, pathlib as _pathlib  # noqa: E401
_root = str(_pathlib.Path(__file__).resolve().parents[1])
_root in _sys.path or _sys.path.append(_root)
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
from rule_reader import CONDITIONS, read_report  # noqa: E402

RES = HERE / "results"
SETS = {"dev": ("edv_long_medgemma_reports.jsonl", "edv_long_medgemma_labels.jsonl", "base MedGemma (longitudinal)"),
        "test": ("edv_trained_reports.jsonl", "edv_trained_labels.jsonl", "fine-tuned MedGemma"),
        # added after the test run: rules fixed using test-set errors, then confirmed on reports never used
        "confirm": ("edv_medgemma_reports.jsonl", "edv_medgemma_labels.jsonl", "base MedGemma, single image")}


def jl(name):
    return {(lambda r: r.get("current") or r["file"])(json.loads(l)): json.loads(l) for l in (RES / name).read_text(encoding="utf-8").splitlines()}


def auc(pos, neg):
    pos, neg = np.asarray(pos, float), np.asarray(neg, float)
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    return float(((pos[:, None] > neg[None, :]).sum() + 0.5 * (pos[:, None] == neg[None, :]).sum()) / (len(pos) * len(neg)))


def kappa(a, b):
    a, b = np.asarray(a, bool), np.asarray(b, bool)
    po = (a == b).mean()
    pe = a.mean() * b.mean() + (1 - a.mean()) * (1 - b.mean())
    return float("nan") if pe == 1 else float((po - pe) / (1 - pe))


def main(which):
    rep_f, lab_f, label = SETS[which]
    reps, labs = jl(rep_f), jl(lab_f)
    files = [f for f in reps if f in labs]
    rule = {f: read_report(reps[f]["report"]) for f in files}
    llm = {f: {c: labs[f]["labels"][c]["score"] for c in CONDITIONS} for f in files}
    rows, dis = [], []
    for c in CONDITIONS:
        r = np.array([rule[f][c]["score"] for f in files])
        g = np.array([llm[f][c] for f in files])
        rows.append((c, int((g > 0).sum()), int((r > 0).sum()), (r == g).mean(), ((r > 0) == (g > 0)).mean(),
                     kappa(r > 0, g > 0)))
        dis += [(c, f, g[i], r[i]) for i, f in enumerate(files) if (r[i] > 0) != (g[i] > 0)]
    L = [f"# Rule-based reader vs LLM reader: {which} set ({label}, {len(files)} reports)", "",
         "| condition | LLM present | rules present | 3-level agreement | presence agreement | kappa |",
         "|---|---|---|---|---|---|"]
    L += [f"| {c} | {a} | {b} | {x:.1%} | {y:.1%} | {k:.2f} |" for c, a, b, x, y, k in rows]
    allr = np.array([[rule[f][c]["score"] for c in CONDITIONS] for f in files])
    allg = np.array([[llm[f][c] for c in CONDITIONS] for f in files])
    L += ["", f"Overall: 3-level agreement {(allr == allg).mean():.1%}; presence agreement "
              f"{((allr > 0) == (allg > 0)).mean():.1%}; presence kappa {kappa(allr > 0, allg > 0):.2f}; "
              f"{len(dis)} presence disagreements over {len(files) * len(CONDITIONS)} decisions."]

    import edv_improvement as E
    truth = E.load()[0]
    y = {c: np.array([truth[(f, c)] for f in files]) for c in CONDITIONS}
    main_c = [c for c in CONDITIONS if y[c].sum() >= 10]
    sc = {k: {c: np.array([s[f][c]["score"] if k == "rule" else s[f][c] for f in files]) for c in CONDITIONS}
          for k, s in (("rule", rule), ("llm", llm))}

    def mean_auc(k, idx):
        return np.mean([auc(sc[k][c][idx][y[c][idx] == 1], sc[k][c][idx][y[c][idx] == 0]) for c in main_c])
    full = np.arange(len(files))
    rng = np.random.default_rng(20261220)
    boots = [rng.integers(0, len(files), len(files)) for _ in range(2000)]
    d = np.array([mean_auc("rule", b) - mean_auc("llm", b) for b in boots])
    L += ["", f"## Report-only AUC against NIH labels (mean over {len(main_c)} conditions with >= 10 positives)", "",
          "| reader | mean AUC |", "|---|---|",
          f"| LLM reader (qwen3.8-edv, stored) | {mean_auc('llm', full):.3f} |",
          f"| rule-based reader | {mean_auc('rule', full):.3f} |", "",
          f"Difference (rules minus LLM): {mean_auc('rule', full) - mean_auc('llm', full):+.3f} "
          f"(95% CI {np.percentile(d, 2.5):+.3f} to {np.percentile(d, 97.5):+.3f}).", "",
          "| condition | positives | AUC LLM | AUC rules |", "|---|---|---|---|"]
    L += [f"| {c} | {int(y[c].sum())} | {auc(sc['llm'][c][y[c] == 1], sc['llm'][c][y[c] == 0]):.3f} | "
          f"{auc(sc['rule'][c][y[c] == 1], sc['rule'][c][y[c] == 0]):.3f} |" for c in main_c]
    L += ["", "## Presence disagreements (first 40)", "", "| condition | image | LLM | rules | rule evidence / report excerpt |",
          "|---|---|---|---|---|"]
    for c, f, g, r in dis[:40]:
        ev = rule[f][c]["evidence"] or reps[f]["report"].replace("\n", " ")[:160]
        L.append(f"| {c} | {f} | {g} | {r} | {ev[:200].replace('|', '/')} |")
    text = "\n".join(L) + "\n"
    if which in ("test", "confirm"):
        tag = sys.argv[2] if len(sys.argv) > 2 else which
        out = RES / f"rule_reader_eval_{tag}_{time.strftime('%Y%m%d-%H%M%S')}.md"
        out.write_text(text, encoding="utf-8")
        print("->", out)
    print(text)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "dev")
