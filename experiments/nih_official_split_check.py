"""Compare the NIH ChestX-ray14 images used in this study with NIH's official train_val / test split lists.

The lists were downloaded from the official NIH Clinical Center Box share (https://nihcc.app.box.com/v/ChestXray-NIHCC;
files train_val_list.txt and test_list.txt); pass the folder holding them. Membership in the official training split
does not establish that any model was trained on an image: CheXagent's paper says only that official or traditional
splits were followed, and the CheXagent-2-3b checkpoint documents no training data. Read-only; writes a new
time-stamped report.

    .venv/Scripts/python -I experiments/nih_official_split_check.py <folder with the two lists>
"""
import sys as _sys, pathlib as _pathlib  # noqa: E401
_root = str(_pathlib.Path(__file__).resolve().parents[1])  # repository root, for medrax.paths
_root in _sys.path or _sys.path.append(_root)
from medrax import paths as cxr_paths  # noqa: E402  machine-specific locations (see .env.example)
import hashlib
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
OUT = RES / f"nih_official_split_check_{time.strftime('%Y%m%d-%H%M%S')}.md"


def main(folder):
    folder = Path(folder)
    lists = {}
    L = [f"# NIH ChestX-ray14: our images vs the official split ({time.strftime('%Y-%m-%d %H:%M')})", "",
         "Official lists: NIH Clinical Center Box share https://nihcc.app.box.com/v/ChestXray-NIHCC "
         "(downloaded 2026-12-07).", ""]
    for name in ("train_val_list.txt", "test_list.txt"):
        b = (folder / name).read_bytes()
        lists[name] = {x.strip() for x in b.decode().splitlines() if x.strip()}
        L.append(f"- `{name}`: {len(lists[name]):,} images; SHA-256 {hashlib.sha256(b).hexdigest()}")
    tv, te = lists["train_val_list.txt"], lists["test_list.txt"]
    split = json.loads((RES / "split_nih_70_30.json").read_text(encoding="utf-8"))
    pairs = json.loads((RES / "edv_long_pairs.json").read_text(encoding="utf-8"))
    groups = {
        "Development, random (3,500)": [k for k, v in split["random"].items() if v == "dev"],
        "Test, random (1,500)": [k for k, v in split["random"].items() if v == "test"],
        "Development, enriched (420)": [k for k, v in split["supplement"].items() if v == "dev"],
        "Test, enriched (180)": [k for k, v in split["supplement"].items() if v == "test"],
        "499 pairs: current images": [p["current"] for p in pairs],
        "499 pairs: prior images": [p["prior"] for p in pairs],
    }
    try:
        import openpyxl
        ws = openpyxl.load_workbook((cxr_paths.DATA + r"/doctor_response/doctor_responses.xlsx"), read_only=True,
                                    data_only=True)["All rows"]
        rows = list(ws.iter_rows(values_only=True))
        H = rows[0]
        rv = {(r[H.index("Prior image")], r[H.index("Current image")]) for r in rows[1:]
              if r[0] and r[H.index("Dataset")] == "NIH ChestX-ray14"}
        groups["Radiologist review: NIH current images (20)"] = [c for _, c in rv]
        groups["Radiologist review: NIH prior images (20)"] = [p for p, _ in rv]
    except Exception as e:  # workbook unavailable
        L.append(f"(Radiologist workbook not read: {e})")
    L += ["", "| Group | Images | In official train_val | In official test | In neither |", "|---|---|---|---|---|"]
    for g, ims in groups.items():
        s = {Path(i).name for i in ims}
        a, b = len(s & tv), len(s & te)
        L.append(f"| {g} | {len(s)} | {a} ({100 * a / len(s):.1f}%) | {b} ({100 * b / len(s):.1f}%) | "
                 f"{len(s) - a - b} |")
    L += ["", "Interpretation: CheXagent's paper (arXiv:2401.12208 v2) lists ChestXray14 among its source datasets "
              "and states that official or traditional splits were followed. Images in the official train_val list "
              "may therefore have been available for CheXagent training; images in the official test list should "
              "not have been, if the stated policy was applied to the released checkpoint. Neither is confirmed for "
              "CheXagent-2-3b, whose model card documents no training data.", ""]
    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(OUT)


if __name__ == "__main__":
    main(sys.argv[1])
