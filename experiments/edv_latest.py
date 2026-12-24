"""Rerun the study's 499-pair NIH analysis (experiments/edv_trained.py) with the LATEST fine-tuned MedGemma.

The study's own functions are reused unchanged (same pairs, prompt, placeholders, greedy decoding, reader prompts,
AUC and bootstrap); only the model folder and the input/output files are pointed elsewhere. The frozen study results
in experiments/results/ are never written: everything goes to experiments/results/edv_latest_<revision>/.

Steps (resumable; each skips pairs already done):
    .venv-medgemma/Scripts/python experiments/edv_latest.py generate   # reports with the latest model
    .venv/Scripts/python experiments/edv_latest.py read                # latest-model reports, CXR_READER_MODEL
    .venv/Scripts/python experiments/edv_latest.py read_base           # the base model's saved reports, same reader
    .venv/Scripts/python experiments/edv_latest.py analyze             # mean AUC, CheXagent combinations, comparison language
    .venv/Scripts/python experiments/edv_latest.py read_old            # the OLD fine-tuned model's saved reports, same reader
    .venv/Scripts/python experiments/edv_latest.py compare             # base vs old fine-tuned vs new fine-tuned, one table
    .venv-medgemma/Scripts/python experiments/edv_latest.py generate_base_same  # base MedGemma 1.5 4B, SAME prompt and setup
    .venv/Scripts/python experiments/edv_latest.py read_base_same      # read those reports, same reader
    (then compare again: it adds "Base, same prompt" when its labels are complete)

Model folder: CXR_MEDGEMMA_LATEST in .env (default <CXR_MODEL_ROOT>/medgemma_trained_c1639f9); revision in REVISION.
Base model for the same-prompt run: CXR_MEDGEMMA_BASE in .env (default <CXR_MODEL_ROOT>/medgemma_1.5_4b_it_9185054),
google/medgemma-1.5-4b-it at BASE_REVISION. It gets exactly the fine-tuned prompt, placeholders and decoding, so the
only difference from the fine-tuned runs is the weights.
"""

import sys as _sys, pathlib as _pathlib  # noqa: E401
_root = str(_pathlib.Path(__file__).resolve().parents[1])  # repository root, for medrax.paths
_root in _sys.path or _sys.path.append(_root)
from medrax import paths as cxr_paths  # noqa: E402  machine-specific locations (see .env.example)
import json
import os
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import edv_trained as T  # noqa: E402

REVISION = "c1639f97cb7a532968fdb37b12e17eff349a4cd7"  # vaniinfoorg/medgemma_trained, uploaded 2026-12-20
MODEL = os.environ.get("CXR_MEDGEMMA_LATEST", f"{cxr_paths.MODELS}/medgemma_trained_c1639f9")
OUT = T.RESULTS / f"edv_latest_{REVISION[:7]}"
REPORTS, LABELS = OUT / "reports.jsonl", OUT / "labels.jsonl"
BASE_LABELS = OUT / f"base_labels_{cxr_paths.READER_MODEL.replace(':', '_')}.jsonl"
OLD_LABELS = OUT / f"old_finetuned_labels_{cxr_paths.READER_MODEL.replace(':', '_')}.jsonl"
FROZEN = {T.REPORTS, T.LABELS, T.REPORT}
OLD_REPORTS = T.REPORTS  # the old fine-tuned model's (revision e346cb1) saved study reports, read only
# Checked 2026-12-23: the e346cb1 weights equal google/medgemma-1.5-4b-it (91850547) tensor for tensor (its only extra
# tensor, lm_head, copies embed_tokens), and generate_base_same reproduces all 499 e346cb1 reports word for word.
# So 'old fine-tuned' results show the effect of the prompt, not of training.
BASE_REVISION = "91850547d9f0b2fdd21aa7c5f4f3d1a8a52c243b"  # google/medgemma-1.5-4b-it
BASE_MODEL = os.environ.get("CXR_MEDGEMMA_BASE", f"{cxr_paths.MODELS}/medgemma_1.5_4b_it_{BASE_REVISION[:7]}")
BASE_SAME_REPORTS = OUT / "base_sameprompt_reports.jsonl"
BASE_SAME_LABELS = OUT / f"base_sameprompt_labels_{cxr_paths.READER_MODEL.replace(':', '_')}.jsonl"

# Explicit change statements (stricter than the study's CHANGE word list, which also counts "prior" or "compared")
EXPLICIT = re.compile(r"interval|unchanged|stable|improv|worsen|resolv|no (significant )?change|\bnew\b", re.I)


def point(reports, labels, report_md=None, reports_read_only=False):
    for p in ((labels, report_md) if reports_read_only else (reports, labels, report_md)):
        assert p is None or p not in FROZEN, f"refusing to write a frozen study file: {p}"
    T.MODEL, T.REPORTS, T.LABELS = MODEL, reports, labels
    if report_md:
        T.REPORT = report_md


def compare():
    """Base MedGemma vs old fine-tuned (e346cb1) vs new fine-tuned (latest) on the 499 NIH pairs, all three read by
    the same reader. Same AUC method as the study (mean over conditions with >= 10 positives, paired image-level
    bootstrap, same seed); report + CheXagent uses the study's combination (half report score, half CheXagent
    percentile, two-image reading A)."""
    import numpy as np
    import edv_improvement as E
    import edv_longitudinal as L
    from maira_score_nih import auc
    C = E.CONDITIONS
    files = [p["current"] for p in json.loads(T.PAIRS.read_text(encoding="utf-8"))]
    jl = lambda path: {json.loads(x)["current"]: json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()}  # noqa: E731
    models = {"Base MedGemma 1.5 4B (Google)": (L.REPORTS, BASE_LABELS),
              "Old fine-tuned (e346cb1)": (OLD_REPORTS, OLD_LABELS),
              f"New fine-tuned ({REVISION[:7]})": (REPORTS, LABELS)}
    same = "Base, same prompt as fine-tuned"
    if BASE_SAME_LABELS.exists() and len(jl(BASE_SAME_LABELS)) >= len(files):
        models[same] = (BASE_SAME_REPORTS, BASE_SAME_LABELS)
    rep, lab, skipped = {}, {}, []
    for m, (rp, lp) in list(models.items()):
        if not lp.exists() or len(jl(lp)) < len(files):  # unfinished read: leave this model out and say so
            skipped.append(f"{m} ({len(jl(lp)) if lp.exists() else 0} of {len(files)} reports read)")
            del models[m]
            continue
        rep[m], lab[m] = jl(rp), jl(lp)
    if len(models) < 2:
        raise SystemExit("fewer than two models have complete labels; run the read steps first")
    truth = E.load()[0]
    a, pr = jl(L.CHEX_A), jl(L.CHEX_PRIOR)
    keep = {c: np.array([a[f]["p_present"][c] is not None and pr[f]["p_present"][c] is not None for f in files])
            for c in C}  # the study's analysis set (as in edv_trained.analyze)
    y = {c: np.array([truth[(f, c)] for f in files])[keep[c]] for c in C}
    main_c = [c for c in C if y[c].sum() >= 10]
    pct = lambda v: np.searchsorted(np.sort(v), v, side="right") / len(v)  # noqa: E731
    chex = {c: np.array([a[f]["p_present"][c] for f, k in zip(files, keep[c]) if k], float) for c in C}
    systems = {}
    for m in models:
        sc = {c: np.array([lab[m][f]["labels"][c]["score"] for f, k in zip(files, keep[c]) if k], float) for c in C}
        systems[m] = sc
        systems[m + " + CheXagent"] = {c: 0.5 * sc[c] + 0.5 * pct(chex[c]) for c in C}
    n_c = {c: len(y[c]) for c in C}

    def aucs(idx):
        return {s: {c: auc(v[c][idx[c]][y[c][idx[c]] == 1], v[c][idx[c]][y[c][idx[c]] == 0]) for c in C}
                for s, v in systems.items()}
    full = aucs({c: np.arange(n_c[c]) for c in C})
    rng = np.random.default_rng(T.SEED)
    pos_of = {c: np.cumsum(keep[c]) - 1 for c in C}
    boots = []
    for _ in range(T.N_BOOT):
        b = rng.integers(0, len(files), len(files))
        boots.append(aucs({c: pos_of[c][b][keep[c][b]] for c in C}))
    mean = lambda d, s: np.nanmean([d[s][c] for c in main_c])  # noqa: E731

    def ci(vals):
        lo, hi = np.percentile([v for v in vals if np.isfinite(v)], [2.5, 97.5])
        return lo, hi

    names = list(models)
    lines = ["# Base vs old fine-tuned vs new fine-tuned MedGemma: 499 NIH prior-current pairs", "",
             f"Generated {time.strftime('%Y-%m-%d %H:%M:%S')} by experiments/edv_latest.py compare. Same pairs, prompt "
             f"and decoding as the study; all three models' reports read by {cxr_paths.READER_MODEL}. Mean AUC over the "
             f"{len(main_c)} conditions with at least 10 positives; paired 95% CIs from {T.N_BOOT} image-level "
             f"bootstrap resamples (seed {T.SEED}).", "",
             "## Report style", "", "| | " + " | ".join(names) + " |", "|---|" + "---|" * len(names)]
    def row(title, fn):
        lines.append(f"| {title} | " + " | ".join(fn(m) for m in names) + " |")
    cnt = lambda m, rx: sum(bool(rx.search(rep[m][f]["report"])) for f in files)  # noqa: E731
    row("Comparison language (study word list)", lambda m: f"{cnt(m, T.CHANGE)} of {len(files)} "
        f"({100 * cnt(m, T.CHANGE) / len(files):.1f}%)")
    row("Explicit change statement", lambda m: f"{cnt(m, EXPLICIT)} of {len(files)} "
        f"({100 * cnt(m, EXPLICIT) / len(files):.1f}%)")
    def most_common(m):
        t = [rep[m][f]["report"].strip() for f in files]
        return max(t.count(x) for x in set(t))
    row("Most frequent word-for-word identical report", lambda m: f"{most_common(m)} of {len(files)}")
    row("Median report length (words)", lambda m: f"{int(np.median([len(rep[m][f]['report'].split()) for f in files]))}")
    row("Conditions stated per report (mean)", lambda m: f"{np.mean([sum(v['score'] > 0 for v in lab[m][f]['labels'].values()) for f in files]):.2f}")
    lines += ["", "## Finding presence (mean AUC)", "", "| | Report alone | Report + CheXagent |", "|---|---|---|"]
    for m in names:
        cell = []
        for s in (m, m + " + CheXagent"):
            lo, hi = ci([mean(b, s) for b in boots])
            cell.append(f"{mean(full, s):.3f} [{lo:.3f}-{hi:.3f}]")
        lines.append(f"| {m} | {cell[0]} | {cell[1]} |")
    lines += ["", "## Paired differences", "", "| comparison | difference [95% CI] |", "|---|---|"]
    base, old, new = (next((m for m in names if m.startswith(k)), None) for k in ("Base MedGemma", "Old", "New"))
    base, old, new = (m or "(not available)" for m in (base, old, new))  # missing models drop out of the pairs below
    pairs = [("New fine-tuned minus old fine-tuned (report alone)", new, old),
             ("New fine-tuned minus base (report alone)", new, base),
             ("Old fine-tuned minus base (report alone)", old, base),
             ("New fine-tuned minus old fine-tuned (+ CheXagent)", new + " + CheXagent", old + " + CheXagent"),
             ("CheXagent added to new fine-tuned", new + " + CheXagent", new),
             ("CheXagent added to old fine-tuned", old + " + CheXagent", old),
             ("CheXagent added to base", base + " + CheXagent", base)]
    if same in names:  # base with the identical prompt and setup: isolates the effect of fine-tuning
        pairs += [("New fine-tuned minus base same prompt (report alone)", new, same),
                  ("Old fine-tuned minus base same prompt (report alone)", old, same),
                  ("Base same prompt minus base own prompt (report alone)", same, base),
                  ("New fine-tuned minus base same prompt (+ CheXagent)", new + " + CheXagent", same + " + CheXagent"),
                  ("CheXagent added to base same prompt", same + " + CheXagent", same)]
    for title, s1, s2 in pairs:
        if s1 not in systems or s2 not in systems:
            continue
        lo, hi = ci([mean(b, s1) - mean(b, s2) for b in boots])
        lines.append(f"| {title} | {mean(full, s1) - mean(full, s2):+.3f} [{lo:+.3f} to {hi:+.3f}] |")
    lines += ["", "## Per condition (AUC, report alone)", "", "| condition | positives | " + " | ".join(names) + " |",
              "|---|---|" + "---|" * len(names)]
    for c in C:
        flag = "" if c in main_c else " (fewer than 10 positives)"
        lines.append(f"| {c}{flag} | {int(y[c].sum())} | " + " | ".join(f"{full[m][c]:.3f}" for m in names) + " |")
    lines += ["", "Notes: the base model ran in Ollama with its own prompt (quantization not recorded); both fine-tuned models ran bf16 with "
              "the study prompt and placeholders for the prior report and indication. "
              + (f"'{same}' is google/medgemma-1.5-4b-it ({BASE_REVISION[:7]}) run exactly like the fine-tuned models "
                 "(same prompt, placeholders, bf16, greedy, 512 tokens). " if same in names else "") +
              "NIH labels describe only the "
              "current image, so they cannot check change statements. A difference whose CI includes 0 is not "
              "enough evidence of a difference; it does not show the models are equal."
              + (" Left out because their reading is not finished: " + "; ".join(skipped) + "." if skipped else "")]
    md = OUT / f"compare_base_old_new_{time.strftime('%Y%m%d-%H%M%S')}.md"
    md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print("->", md)


def main(step):
    OUT.mkdir(parents=True, exist_ok=True)
    meta = OUT / "run_info.json"
    if not meta.exists():
        meta.write_text(json.dumps({"model_folder": MODEL, "revision": REVISION, "reader": cxr_paths.READER_MODEL,
                                    "started": time.strftime("%Y-%m-%d %H:%M:%S")}, indent=1), encoding="utf-8")
    if step == "generate":
        point(REPORTS, LABELS)
        T.generate()
    elif step == "read":
        point(REPORTS, LABELS)
        T.read()
    elif step == "read_base":
        import edv_longitudinal as L
        point(L.REPORTS, BASE_LABELS)  # the base model's saved reports (read only), labels to a new file
        T.read()
    elif step == "read_old":
        point(OLD_REPORTS, OLD_LABELS, reports_read_only=True)  # saved reports are only read; labels go to a new file
        T.read()
    elif step == "generate_base_same":
        point(BASE_SAME_REPORTS, BASE_SAME_LABELS)
        T.MODEL = BASE_MODEL  # same prompt, placeholders and decoding as the fine-tuned runs; only the weights differ
        info = OUT / "base_sameprompt_run_info.json"
        if not info.exists():
            info.write_text(json.dumps({"model": "google/medgemma-1.5-4b-it", "revision": BASE_REVISION,
                                        "model_folder": BASE_MODEL, "prompt": "edv_trained.generate (fine-tuned format)",
                                        "started": time.strftime("%Y-%m-%d %H:%M:%S")}, indent=1), encoding="utf-8")
        T.generate()
    elif step == "read_base_same":
        point(BASE_SAME_REPORTS, BASE_SAME_LABELS)
        T.read()
    elif step == "compare":
        compare()
    elif step == "analyze":
        import edv_longitudinal as L
        md = OUT / f"edv_latest_{time.strftime('%Y%m%d-%H%M%S')}.md"
        point(REPORTS, LABELS, md)
        L.LABELS = BASE_LABELS  # base labels from the same reader as the latest model's
        T.analyze()
        files = [p["current"] for p in json.loads(T.PAIRS.read_text(encoding="utf-8"))]
        jl = lambda path: {json.loads(x)["current"]: json.loads(x)["report"]  # noqa: E731
                           for x in path.read_text(encoding="utf-8").splitlines()}
        new, base = jl(REPORTS), jl(L.REPORTS)
        dup = max(sum(new[f].strip() == t for f in files) for t in {new[f].strip() for f in files})
        extra = ["", "## Added for the latest model", "",
                 f"- Model folder {MODEL}, Hugging Face revision {REVISION}; reader {cxr_paths.READER_MODEL} for both "
                 "the latest model's and the base model's reports.",
                 f"- Explicit change statements (interval, unchanged, stable, improved, worse, resolved, new, no change): "
                 f"latest {sum(bool(EXPLICIT.search(new[f])) for f in files)} of {len(files)}, "
                 f"base {sum(bool(EXPLICIT.search(base[f])) for f in files)} of {len(files)}.",
                 f"- Most frequent identical report: {dup} of {len(files)} reports are word for word the same."]
        with md.open("a", encoding="utf-8") as f:
            f.write("\n".join(extra) + "\n")
        print("\n".join(extra))
        print("->", md)
    else:
        raise SystemExit("step: generate | read | read_base | analyze | read_old | compare | generate_base_same | "
                         "read_base_same")


if __name__ == "__main__":
    main(sys.argv[1])
