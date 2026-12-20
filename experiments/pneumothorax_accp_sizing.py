"""EXPLORATORY: ACCP-style pneumothorax size (apex-to-cupola distance, > 3 cm = large) on the current X-rays of a
pneumothorax re-score form (default: the cases of logs/pneumothorax_rescore_both_scores_DrFranco_20261115-091129).

Method (automated, NOT validated):
  - pneumothorax region = SIIM-ACR U-Net (experiments/siim_pneumothorax_check.py; weights_only load) probability > 0.5
    on the full-resolution current image;
  - sides split at the spine midline from PSPNet (torchxrayvision ChestX-Det); both sides always measured;
  - apical region = the top half of the lungs (PSPNet lung outline), widened by a margin;
  - per side, the largest pneumothorax component in the apical region; apex-to-cupola distance = the vertical run of
    that component at its highest point (median over the columns within 2% of the image width of the top pixel):
    top = cupola (chest wall), bottom = lung apex (visceral pleura);
  - scale: 0.139 mm per pixel ASSUMED (the 2539 x 3050 images match a 35 x 43 cm detector at 0.139 mm; MIMIC-CXR JPGs
    carry no pixel spacing). Measured in the detector plane, no magnification correction (AP films magnify).
Nothing else changes. Output in logs/ (MIMIC-CXR content).

    .venv/Scripts/python.exe experiments/pneumothorax_accp_sizing.py [fields.json]
"""

import json
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT), str(HERE)]
import anatomical_measurements as A  # noqa: E402
import condition_aware_grounding as G  # noqa: E402
import siim_pneumothorax_check as S  # noqa: E402

LOGS = ROOT / "logs"
MM_PER_PX = 0.139  # assumed (see docstring)
ACCP_LARGE_CM = 3.0
THR = 0.5


def measure_side(mask, x0, x1, y0, y1):
    """Apex-to-cupola run (px) of the largest mask component inside [y0:y1, x0:x1]; None if no component."""
    from scipy import ndimage
    sub = np.zeros_like(mask)
    sub[y0:y1, x0:x1] = mask[y0:y1, x0:x1]
    lab, n = ndimage.label(sub)
    if n == 0:
        return None
    sizes = ndimage.sum(sub, lab, range(1, n + 1))
    k = int(np.argmax(sizes)) + 1
    comp = lab == k
    if sizes[k - 1] < 200:  # ignore specks
        return None
    rows, cols = np.where(comp)
    top = rows.min()
    near = np.unique(cols[rows <= top + 2])
    c0 = int(np.median(near))
    band = max(3, int(0.02 * mask.shape[1]))
    runs, segs = [], []
    for c in range(max(0, c0 - band), min(mask.shape[1], c0 + band + 1)):
        col = comp[:, c]
        if not col.any():
            continue
        t = int(np.argmax(col))
        b = t
        while b + 1 < len(col) and col[b + 1]:
            b += 1
        runs.append(b - t + 1)
        segs.append((c, t, b))
    if not runs:
        return None
    med = float(np.median(runs))
    c, t, b = min(segs, key=lambda s: abs((s[2] - s[1] + 1) - med))
    return {"run_px": med, "seg": (c, t, b), "area_px": int(sizes[k - 1]), "comp": comp}


def main(fields_json):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    meta = json.loads(Path(fields_json).read_text(encoding="utf-8"))
    v26 = {r["title"]: r for r in json.loads((LOGS / "radiologist_requested_plus_edv_scoring_form_v26.json")
                                             .read_text(encoding="utf-8"))}
    N = json.loads(sorted((HERE / "results").glob("anatomical_measurements_nih_*.json"))[-1].read_text(encoding="utf-8"))
    stamp = time.strftime("%Y%m%d-%H%M%S")
    out_pdf = LOGS / f"pneumothorax_accp_sizing_{stamp}.pdf"
    results = []
    with PdfPages(out_pdf) as pdf:
        for t in meta["cases"]:
            cur = Path(v26[t]["image"])
            full = np.array(Image.open(cur).convert("L"))
            small = Image.fromarray(full)
            small.thumbnail((1024, 1024))
            small = np.array(small)
            R = A.measure(A.segment_all(small), N["rot_limit"])
            sy, sx = full.shape[0] / small.shape[0], full.shape[1] / small.shape[1]
            prob, p_cls = S.predict(full)
            mask = prob > THR
            lungs = R["geo"]["lungs"]
            rows, cols = np.where(lungs)
            ly0, ly1 = rows.min() * sy, rows.max() * sy
            lx0, lx1 = cols.min() * sx, cols.max() * sx
            mid = R["geo"].get("mid", (cols.min() + cols.max()) / 2) * sx
            margin = 0.08 * (lx1 - lx0)
            ya, yb = int(max(0, ly0 - margin)), int(ly0 + 0.5 * (ly1 - ly0))
            sides = {"patient's right (image left)": (int(max(0, lx0 - margin)), int(mid)),
                     "patient's left (image right)": (int(mid), int(min(full.shape[1], lx1 + margin)))}
            res = {"title": t, "image": str(cur), "size": full.shape, "classification_p": round(p_cls, 3),
                   "mask_px_total": int(mask.sum()), "max_prob": round(float(prob.max()), 3), "sides": {}}
            meas = {}
            for name, (xa, xb) in sides.items():
                m = measure_side(mask, xa, xb, ya, yb)
                meas[name] = m
                if m is None:
                    res["sides"][name] = {"region": "none above 0.5 in the apical region"}
                else:
                    cm = m["run_px"] * MM_PER_PX / 10
                    res["sides"][name] = {"apex_to_cupola_px": m["run_px"], "apex_to_cupola_cm_est": round(cm, 2),
                                          "accp": "large (> 3 cm)" if cm > ACCP_LARGE_CM else "small (<= 3 cm)",
                                          "region_area_px": m["area_px"]}
            results.append(res)
            # figure: current with probability contour, apical region, measured segment(s); plus the apex zoom
            fig, axs = plt.subplots(1, 2, figsize=(11.7, 8.3), gridspec_kw={"width_ratios": [1, 1.25]})
            for ax, crop in zip(axs, (False, True)):
                ax.imshow(full, cmap="gray")
                ax.contour(prob, levels=[THR], colors="orange", linewidths=1.0)
                ax.plot([sides["patient's right (image left)"][0], sides["patient's left (image right)"][1]],
                        [yb, yb], color="cyan", lw=0.7, ls="--")
                ax.axvline(mid, color="yellow", lw=0.6, ls="--")
                for name, m in meas.items():
                    if m is None:
                        continue
                    c, tt, bb = m["seg"]
                    ax.plot([c, c], [tt, bb], color="red", lw=2)
                    ax.text(c + 15, (tt + bb) / 2, f"{m['run_px'] * MM_PER_PX / 10:.1f} cm (est.)", color="red",
                            fontsize=8, weight="bold")
                if crop:
                    ax.set_xlim(sides["patient's right (image left)"][0], sides["patient's left (image right)"][1])
                    ax.set_ylim(yb, ya)
                ax.axis("off")
            lines = [f"{t}: EXPLORATORY ACCP sizing (apex-to-cupola; > 3 cm = large). Automated, NOT validated.",
                     f"SIIM-ACR model: image-level probability {p_cls:.2f}; highest pixel probability {prob.max():.2f}; "
                     f"orange = probability {THR} contour (model-generated candidate region).",
                     "Red = measured apex-to-cupola run; cyan = lower edge of the apical region; yellow = spine midline. "
                     f"Scale assumed {MM_PER_PX} mm/px (detector plane, no AP magnification correction)."]
            for name, r_ in res["sides"].items():
                lines.append(f"  {name}: " + (", ".join(f"{k} {v}" for k, v in r_.items())))
            fig.text(0.01, 0.99, "\n".join(lines), fontsize=8, va="top", family="monospace")
            pdf.savefig(fig)
            plt.close(fig)
    out_json = out_pdf.with_suffix(".json")
    out_json.write_text(json.dumps({"method": __doc__, "mm_per_px_assumed": MM_PER_PX, "threshold": THR,
                                    "source_form": str(fields_json), "results": results}, indent=1, default=str),
                        encoding="utf-8")
    print(json.dumps(results, indent=1, default=str))
    print(f"-> {out_pdf}\n-> {out_json}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else
         str(LOGS / "pneumothorax_rescore_both_scores_DrFranco_20261115-091129.fields.json"))
