"""Pneumothorax re-review with the ORIGINAL DICOM images (12-bit) in an adjustable viewer, one self-contained HTML
file per radiologist, with the previous scores shown so they can re-grade.

Why: a radiologist said the static 8-bit images in the PDF were hard to judge for pneumothorax ("Hard to guess w/o
higher res", "contrast needed"). The team supplied the DICOMs for the MIMIC-CXR pairs the doctors scored.

Cases: every MIMIC-CXR pneumothorax finding the radiologists scored (19-case form Comparisons 8, 9, 10 and Form C
cases 1, 8, 9, 11). Each DICOM is matched to the JPEG the doctor scored by pixel correlation (must be >= 0.95, same
orientation); the match is recorded. Comparison 10's JPEGs match none of the supplied DICOMs: shown from the JPEG,
labelled as such.

Scores shown: the doctor's own previous scores on every form; the colleague's previous scores only where both
scored the case before (Comparisons 8-10). A case the doctor never scored (Form C for Dr. Siddharth) is a first read:
no previous scores of the colleague are shown, so the read is not anchored. Recorded as first_read in .fields.json.

Pixels: 12-bit DICOM values packed losslessly into WebP (high byte in red, low byte in green); the page checks each
decoded image against a checksum and warns if the browser altered any pixel. CheXagent boxes: as on the original
forms (19-case: stored coordinates; Form C: recovered from the annotated images in the form's build folder, since
the coordinates were not stored). Original data, scores and forms are not changed; new time-stamped files in logs/
(MIMIC-CXR, PhysioNet credentialed DUA: send only to the credentialed radiologists, do not host online).

    .venv/Scripts/python.exe experiments/rescore_viewer_dicom.py
"""

import sys as _sys, pathlib as _pathlib  # noqa: E401
_root = str(_pathlib.Path(__file__).resolve().parents[1])  # repository root, for medrax.paths
_root in _sys.path or _sys.path.append(_root)
from medrax import paths as cxr_paths  # noqa: E402  machine-specific locations (see .env.example)
import base64
import hashlib
import html
import io
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import disagreement_rescore_form as D  # noqa: E402
import focused_conditions_report as FC  # noqa: E402
from rescore_viewer_html import CSS as CSS0, marked_html, VIEWER_Q  # noqa: E402

COND = "pneumothorax"
DICOM_DIR = Path((cxr_paths.DATA + "/doctor_response/drive-download-20261124T121242Z-1-001"))
WORKBOOK = Path((cxr_paths.DATA + "/doctor_response/doctor_responses.xlsx"))
LOGS = D.LOGS
OUT = Path((cxr_paths.DATA + "/doctor_response"))  # generated forms go next to the doctors' returned files
CACHE = LOGS / "dicom_viewer_cache"
FORM_C_ANNOTATED = HERE.parent / "temp" / "mimic_heldout_2_g55jkib3"
# Form C pneumothorax boxes, recovered from the red rectangles labelled "pneumothorax" in the annotated images the
# form showed (box edges traced in pixels, 1800 x 1498 image, converted to 0-100 coordinates).
FORM_C_BOXES = {"Case 1 of 20": ("vqa_grounding_80eb0dc6_small.png", [[24.0, 10.0, 46.0, 24.0]]),
                "Case 9 of 20": ("vqa_grounding_96044f9d_small.png", [[54.0, 16.0, 73.0, 28.0]])}
SHORT = {"MIMIC-19": "19-case form", "A": "Form A", "B": "Form B", "C": "Form C"}


# ------------------------------------------------------------------ images
def corr_small(a):
    x = np.asarray(Image.fromarray(a.astype(np.float32)).resize((128, 128), Image.BILINEAR), dtype=np.float64)
    x -= x.mean()
    return x / (np.linalg.norm(x) + 1e-9)


def read_dicom(path):
    import pydicom
    d = pydicom.dcmread(path)
    a = d.pixel_array.astype(np.float64) * float(getattr(d, "RescaleSlope", 1) or 1) + \
        float(getattr(d, "RescaleIntercept", 0) or 0)
    if d.PhotometricInterpretation == "MONOCHROME1":
        a = a.max() - a
    a = np.clip(np.round(a), 0, 4095).astype(np.uint16)
    meta = {k: str(getattr(d, k, "")) for k in ("ViewPosition", "Rows", "Columns", "BitsStored",
                                                 "PhotometricInterpretation", "WindowCenter", "WindowWidth")}
    return a, meta


def encode(job):
    """(key, kind, path) -> cached data URLs + checksum + presets. kind 'dicom' (12-bit) or 'jpeg' (8-bit)."""
    key, kind, path = job
    CACHE.mkdir(parents=True, exist_ok=True)
    out = CACHE / f"{key}.json"
    if out.exists():
        return key, json.loads(out.read_text(encoding="utf-8"))
    if kind == "dicom":
        v, meta = read_dicom(path)
    else:
        v = (np.asarray(Image.open(path).convert("L"), dtype=np.float64) * 4095 / 255).round().astype(np.uint16)
        meta = {"source": "8-bit JPEG"}
    rgb = np.zeros(v.shape + (3,), np.uint8)
    rgb[..., 0], rgb[..., 1] = v >> 8, v & 255
    b = io.BytesIO()
    Image.fromarray(rgb).save(b, format="WEBP", lossless=True, quality=100, method=6)
    # round-trip check in Python before the browser check
    back = np.asarray(Image.open(io.BytesIO(b.getvalue())).convert("RGB")).astype(np.uint16)
    assert np.array_equal((back[..., 0] << 8) | back[..., 1], v), key
    from skimage import exposure
    lo, hi = np.percentile(v, [0.5, 99.5])
    f = np.clip((v - lo) / max(hi - lo, 1), 0, 1)
    e = (exposure.equalize_adapthist(f, clip_limit=0.02) * 255).round().astype(np.uint8)
    bc = io.BytesIO()
    Image.fromarray(e).save(bc, format="JPEG", quality=92)
    p = lambda q: float(np.percentile(v, q))  # noqa: E731
    win = lambda a_, b_: [round(b_ - a_), round((a_ + b_) / 2)]  # noqa: E731  [width, centre]
    rec = {"orig": "data:image/webp;base64," + base64.b64encode(b.getvalue()).decode(),
           "clahe": "data:image/jpeg;base64," + base64.b64encode(bc.getvalue()).decode(),
           "kind": kind, "w": int(v.shape[1]), "h": int(v.shape[0]),
           "checksum": int(v.astype(np.uint64).sum() % (2 ** 32)),
           "presets": {"start": win(p(0.5), p(99.5)), "header": [4096, 2048], "dark": win(p(1), p(55)),
                       "bright": win(p(45), p(99.5))},
           "meta": meta}
    out.write_text(json.dumps(rec), encoding="utf-8")
    return key, rec


# ------------------------------------------------------------------ cases
def workbook_rows():
    import openpyxl
    ws = openpyxl.load_workbook(WORKBOOK, read_only=True, data_only=True)["All rows"]
    rows = list(ws.iter_rows(values_only=True))
    h = rows[0]
    return [dict(zip(h, r)) for r in rows[1:]]


def page_texts(pdf, page, title):
    from pypdf import PdfReader
    x = PdfReader(str(pdf)).pages[page - 1].extract_text()
    assert x.lstrip().startswith(title), (title, x[:60])
    g, gen, fc = x.index("Ground Truth Report"), x.index("Generated Report"), x.index("Finding Comparison")
    return {"truth_text": x[g + len("Ground Truth Report"):gen], "generated_text": x[gen + len("Generated Report"):fc]}


def build_cases():
    cfg = D.CONFIG[COND]
    if COND not in FC.CONDS:
        FC.CONDS = FC.CONDS + (COND,)
    entries, _, v26, _, _ = FC.restore()
    mimic = [e for e in entries if e["condition"] == COND and (e["form"] in ("MIMIC-19", "C") or e.get("title19"))]
    wb = {(r["Doctor"], r["Form"], int(r["Case"])): r for r in workbook_rows()
          if str(r["Condition"]).lower() == COND}
    groups = {}
    for e in mimic:  # one case = one image pair; 19-case findings re-scored on forms A/B join their 19-case title
        groups.setdefault(e.get("title19") or f"Form C {e['form_case']}", []).append(e)
    order = sorted(groups, key=lambda t: (not t.startswith("Comparison"), int(t.split()[1 if t.startswith("Comp")
                                                                                    else 3])))
    dicoms = {f.stem: f for f in DICOM_DIR.rglob("*.dcm")}
    small = {}
    cases = []
    for t in order:
        es = groups[t]
        base = next((e for e in es if e["form"] in ("MIMIC-19", "C")), es[0])
        is19 = t.startswith("Comparison")
        pdf, page = (D.FORM19_PDF, v26[t]["page"]) if is19 else (base["pdf"], base["page"])
        tx = page_texts(pdf, page, t if is19 else base["form_case"])
        imgs = {}
        for w in ("prior", "current"):  # which DICOM is this JPEG? (pixel correlation, same orientation)
            j = corr_small(np.asarray(Image.open(base[w]).convert("L"), dtype=np.float64))
            best = (0.0, None)
            for stem, f in dicoms.items():
                if stem not in small:
                    small[stem] = corr_small(read_dicom(f)[0].astype(np.float64))
                r = float((small[stem] * j).sum())
                best = max(best, (r, stem))
            r, stem = best
            imgs[w] = {"jpeg": str(base[w]), "dicom": str(dicoms[stem]) if r >= 0.95 else None,
                       "dicom_id": stem if r >= 0.95 else None, "match_r": round(r, 4)}
        if is19:
            vp = next((p for p in v26[t]["visual_proof"] if p["finding"] == COND and p.get("boxes")), None)
            boxes, box_src = ([b["box_normalized"] for b in vp["boxes"]] if vp else []), "19-case form build record"
        else:
            fn, boxes = FORM_C_BOXES.get(base["form_case"], (None, []))
            box_src = f"recovered from {FORM_C_ANNOTATED.name}/{fn}" if fn else ""
        per_doc = {}
        for doc in D.DOCTORS:
            mine = sorted([e for e in es if e["doctor"] == doc], key=lambda e: e["form"] not in ("MIMIC-19", "C"))
            per_doc[doc] = mine
        cases.append({"title": t, "label": t.replace(" of 19", "") if is19 else f"Form C case {t.split()[3]}",
                      "entries": es, "base": base, "texts": tx, "images": imgs, "boxes": boxes, "box_src": box_src,
                      "per_doc": per_doc, "wb": wb,
                      "truth_html": marked_html(tx["truth_text"], cfg), "gen_html": marked_html(tx["generated_text"], cfg)})
    return cfg, cases


def describe(cfg, c, e):
    """What the model outputs were on the form, for one scored row."""
    low = cfg["title"].lower()
    wbr = c["wb"].get((e["doctor"], e["form"], int(e["form_case"].split()[1]))) or {}
    cut = wbr.get("Support cut-off")
    mg_q = " ".join(f'"{q}"' for q, _ in D.condition_sentences(c["texts"]["generated_text"], cfg)) or cfg["no_wording"]
    rt = e["row_type"]
    pp = e.get("p_present")
    if rt == "MedGemma stated":
        med = f"MedGemma reported: \"{e['name']}\". Its {cfg['wording']}: {mg_q}"
        chx = (f"CheXagent's check of MedGemma's {low}: {e['chexagent_shown']} (probability {pp:.2f}"
               + (f"; support cut-off {float(cut):.2f}" if cut not in (None, "", "-") else "") + ").")
    elif rt == "CheXagent only":
        med = f"MedGemma did not report {low} (shown as 'Not detected'). Its {cfg['wording']}: {mg_q}"
        chx = f"CheXagent found {low} on its own (not in MedGemma's report), probability {pp:.2f}."
    else:  # missed by both
        med = f"MedGemma did not report {low} (shown as 'Not detected'), although the reference report mentions it."
        chx = f"CheXagent did not detect {low} (shown as 'Not detected'; probability {pp:.2f})."
    return {"medgemma": med, "chexagent": chx,
            "change": f"MedGemma's change vs prior: {e['change'] or 'not stated'}.",
            "grounding": f"CheXagent's box for {low}: shown with the 'CheXagent box' button on the current X-ray."}


def score_txt(es, k):
    return "<br>".join(f"{e['scores'][k] if e['scores'][k] is not None else 'blank'}"
                       f" <span class=form>({SHORT[e['form']]})</span>" for e in es if k in e["asked"]) or "-"


# ------------------------------------------------------------------ page
CSS = CSS0 + """
.kind{font-size:11px;padding:1px 6px;border-radius:3px;margin-left:6px} .kind.dicom{background:#1b8a3a;color:#fff}
.kind.jpeg{background:#c98a12;color:#000} .first{background:#fff4d6;border:1px solid #e0b84d;padding:6px 8px;
border-radius:4px;font-size:12.5px} .bad{background:#b00020;color:#fff;padding:6px 10px;display:none}
.vw .bar label{font-size:12px} header .load{background:#2f5687;color:#fff;border:1px solid #9bb;padding:7px 12px;
border-radius:4px;cursor:pointer} header .prog{margin-left:auto;font-size:12px;color:#cfe} header .save{margin-left:0}
header .keep{font-size:11px;color:#cfe;flex-basis:100%;text-align:right}
"""

JS = r"""
const DATA = JSON.parse(document.getElementById('data').textContent);
const STORE = 'rescore_dicom:' + DATA.form_id;
// answers are kept in the browser (localStorage) and survive a page refresh; if the browser blocks storage for
// local files, a note asks the doctor to use Save / Load answers instead.
let storeOK = true, saved = {};
try { localStorage.setItem(STORE + ':test', '1'); storeOK = localStorage.getItem(STORE + ':test') === '1';
  saved = JSON.parse(localStorage.getItem(STORE) || '{}'); } catch (e) { storeOK = false; }
const answers = saved.answers || {}; const usage = saved.usage || {};
let lastCase = saved.last_case || 0;
function persist(){ if (!storeOK) return; try { localStorage.setItem(STORE, JSON.stringify({answers, usage,
  last_case: lastCase, kept_at: new Date().toISOString()})); } catch (e) { storeOK = false; storeNote(); } }
function storeNote(){ document.querySelectorAll('.keep').forEach(k => k.textContent = storeOK ?
  'Answers are kept in this browser (also after a refresh).' :
  'This browser does not keep answers after a refresh: press Save answers often, and use Load answers to continue.'); }
function use(caseId, what, v){ usage[caseId] = usage[caseId] || {}; const u = usage[caseId];
  if (v === undefined) u[what] = (u[what] || 0) + 1; else u[what] = Math.max(u[what] || 0, v); persist(); }
const tabs = [...document.querySelectorAll('.tab')], pages = [...document.querySelectorAll('.page')];
let activeCase = null, caseStart = Date.now();
function tick(){ if (activeCase) { const u = usage[activeCase] = usage[activeCase] || {};
    u.seconds_on_case = (u.seconds_on_case || 0) + Math.round((Date.now() - caseStart) / 1000); }
  caseStart = Date.now(); persist(); }
function show(i){ tick();
  tabs.forEach((t, j) => t.classList.toggle('on', i === j)); pages.forEach((p, j) => p.classList.toggle('on', i === j));
  activeCase = pages[i].dataset.case || null; caseStart = Date.now(); lastCase = i; persist();
  viewers.forEach(v => v.caseId === activeCase ? v.activate() : v.release()); }
tabs.forEach((t, i) => t.onclick = () => show(i));

// decoded 12-bit pixels, shared by every viewer that shows the same image
const decoded = {};
function decode(id, mode){ const k = id + ':' + mode; if (decoded[k]) return decoded[k];
  const im = DATA.images[id];
  return decoded[k] = new Promise(res => { const el = new Image(); el.onload = () => {
    const c = document.createElement('canvas'); c.width = el.naturalWidth; c.height = el.naturalHeight;
    const x = c.getContext('2d', {willReadFrequently: true, colorSpace: 'srgb'}); x.drawImage(el, 0, 0);
    const d = x.getImageData(0, 0, c.width, c.height).data, n = c.width * c.height, g = new Uint16Array(n);
    let sum = 0;
    if (mode === 'orig') { for (let i = 0; i < n; i++){ const v = (d[i*4] << 8) | d[i*4+1]; g[i] = v; sum = (sum + v) >>> 0; }
      if (sum !== im.checksum) { DATA.bad = (DATA.bad || []).concat(id); use('integrity', 'checksum_mismatch');
        document.querySelectorAll('.bad').forEach(b => { b.style.display = 'block'; }); }
      console.log('pixel-check ' + id + ' ' + (sum === im.checksum ? 'OK' : 'MISMATCH') + ' ' + c.width + 'x' + c.height); }
    else { for (let i = 0; i < n; i++) g[i] = Math.round(d[i*4] * 4095 / 255); }
    res({g, W: c.width, H: c.height}); }; el.src = mode === 'orig' ? im.orig : im.clahe; }); }

class Viewer {
  constructor(root, caseId, which, imgId, boxes){
    Object.assign(this, {root, caseId, which, imgId, boxes}); this.im = DATA.images[imgId];
    this.cv = root.querySelector('canvas'); this.ctx = this.cv.getContext('2d');
    [this.ww, this.wc] = this.im.presets.start; this.inv = false; this.mode = 'orig'; this.showBox = false;
    this.z = 1; this.cx = 0.5; this.cy = 0.5; this.dirty = true; this.peer = null; this.active = false;
    const q = s => root.querySelector(s); this.sW = q('.sw'); this.sL = q('.sl'); this.read = q('.read');
    this.sW.oninput = () => { this.ww = +this.sW.value; this.changed('contrast_changes'); };
    this.sL.oninput = () => { this.wc = 4095 - +this.sL.value; this.changed('contrast_changes'); };
    q('.preset').onchange = e => { const v = e.target.value; e.target.selectedIndex = 0; if (!v) return;
      [this.ww, this.wc] = this.mode === 'clahe' ? [4096, 2048] : this.im.presets[v]; this.changed('preset_' + v); };
    q('.inv').onclick = () => { this.inv = !this.inv; this.changed('invert_used'); };
    q('.enh').onclick = () => { this.mode = this.mode === 'orig' ? 'clahe' : 'orig';
      [this.ww, this.wc] = this.mode === 'clahe' ? [4096, 2048] : this.im.presets.start;
      this.load().then(() => this.changed('enhancement_used')); };
    const bx = q('.box'); if (bx) bx.onclick = () => { this.showBox = !this.showBox; use(caseId, 'box_toggled'); this.draw(); };
    q('.rst').onclick = () => this.reset(true);
    q('.fs').onclick = () => { use(caseId, 'fullscreen_used'); root.requestFullscreen ? root.requestFullscreen() : 0; };
    document.addEventListener('fullscreenchange', () => setTimeout(() => this.resize(), 50));
    this.bindMouse(); }
  activate(){ this.active = true; this.load(); }
  release(){ this.active = false; this.img = null; this.proc = null; this.px = null; }  // free memory off-screen
  load(){ return decode(this.imgId, this.mode).then(p => { if (!this.active) return;
      this.px = p; this.W = p.W; this.H = p.H;
      this.proc = this.proc || document.createElement('canvas'); this.proc.width = this.W; this.proc.height = this.H;
      this.img = this.proc.getContext('2d').createImageData(this.W, this.H); this.dirty = true; this.resize(); }); }
  lut(){ const L = new Uint8ClampedArray(4096), lo = this.wc - this.ww / 2;
    for (let v = 0; v < 4096; v++){ let o = (v - lo) / this.ww * 255; o = o < 0 ? 0 : o > 255 ? 255 : o;
      L[v] = this.inv ? 255 - o : o; } return L; }
  render(){ if (!this.px || !this.img) return; const g = this.px.g, L = this.lut(), d = this.img.data;
    for (let i = 0, j = 0; i < g.length; i++, j += 4){ const v = L[g[i]]; d[j] = d[j+1] = d[j+2] = v; d[j+3] = 255; }
    this.proc.getContext('2d').putImageData(this.img, 0, 0); this.dirty = false; }
  resize(){ const r = this.cv.getBoundingClientRect(), dpr = window.devicePixelRatio || 1;
    if (!r.width) return; this.cv.width = Math.round(r.width * dpr); this.cv.height = Math.round(r.height * dpr); this.draw(); }
  fit(){ return Math.min(this.cv.width / this.W, this.cv.height / this.H); }
  draw(){ if (!this.W || !this.cv.width || !this.proc) return; if (this.dirty) this.render();
    if (this.raf) return; this.raf = requestAnimationFrame(() => { this.raf = null; if (!this.proc) return;
      const c = this.ctx, s = this.fit() * this.z;
      c.setTransform(1, 0, 0, 1, 0, 0); c.fillStyle = '#000'; c.fillRect(0, 0, this.cv.width, this.cv.height);
      c.setTransform(s, 0, 0, s, this.cv.width / 2 - this.cx * this.W * s, this.cv.height / 2 - this.cy * this.H * s);
      c.imageSmoothingEnabled = this.z < 2; c.drawImage(this.proc, 0, 0);
      if (this.showBox) { c.strokeStyle = 'red'; c.lineWidth = 3 / s * (window.devicePixelRatio || 1);
        for (const [x1, y1, x2, y2] of this.boxes) c.strokeRect(x1 / 100 * this.W, y1 / 100 * this.H,
          (x2 - x1) / 100 * this.W, (y2 - y1) / 100 * this.H); }
      this.sW.value = this.ww; this.sL.value = 4095 - this.wc;
      this.read.textContent = `window ${Math.round(this.ww)}  level ${Math.round(this.wc)}  (of 0-4095)` +
        `  zoom ${this.z.toFixed(1)}x${this.inv ? '  inverted' : ''}${this.mode === 'clahe' ? '  ENHANCED (CLAHE, 8-bit)' : ''}`;
      this.root.querySelector('.inv').classList.toggle('on', this.inv);
      this.root.querySelector('.enh').classList.toggle('on', this.mode === 'clahe');
      const bx = this.root.querySelector('.box'); if (bx) bx.classList.toggle('on', this.showBox); }); }
  changed(what){ this.ww = Math.max(4, Math.min(8192, this.ww)); this.wc = Math.max(-1024, Math.min(5119, this.wc));
    use(this.caseId, what); this.dirty = true; this.draw(); this.sync(); }
  reset(user){ [this.ww, this.wc] = this.mode === 'clahe' ? [4096, 2048] : this.im.presets.start; this.inv = false;
    this.z = 1; this.cx = 0.5; this.cy = 0.5; if (user) use(this.caseId, 'reset'); this.dirty = true; this.draw(); this.sync(); }
  sync(){ const p = this.peer; if (!p || this._syncing) return; const lk = link(this.caseId); p._syncing = true;
    if (lk.view) { p.z = this.z; p.cx = this.cx; p.cy = this.cy; }
    if (lk.contrast && p.mode === this.mode) { p.ww = this.ww; p.wc = this.wc; p.inv = this.inv; p.dirty = true; }
    if (lk.view || lk.contrast) p.draw(); p._syncing = false; }
  bindMouse(){ const cv = this.cv; let drag = null;
    cv.oncontextmenu = e => e.preventDefault();
    cv.onmousedown = e => { drag = {x: e.clientX, y: e.clientY, pan: e.button !== 0 || e.shiftKey,
      wc: this.wc, ww: this.ww, cx: this.cx, cy: this.cy}; e.preventDefault(); };
    window.addEventListener('mouseup', () => drag = null);
    window.addEventListener('mousemove', e => { if (!drag || !this.W) return; const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
      if (drag.pan) { const s = this.fit() * this.z / (window.devicePixelRatio || 1);
        this.cx = drag.cx - dx / s / this.W; this.cy = drag.cy - dy / s / this.H; use(this.caseId, 'pan_used');
        this.draw(); this.sync(); }
      else { this.ww = drag.ww + dx * 8; this.wc = drag.wc + dy * 8; this.changed('contrast_changes'); } });
    cv.onwheel = e => { e.preventDefault(); if (!this.W) return; const r = cv.getBoundingClientRect(), dpr = window.devicePixelRatio || 1;
      const s = this.fit() * this.z, mx = (e.clientX - r.left) * dpr, my = (e.clientY - r.top) * dpr;
      const ix = (mx - cv.width / 2) / s / this.W + this.cx, iy = (my - cv.height / 2) / s / this.H + this.cy;
      this.z = Math.max(1, Math.min(16, this.z * (e.deltaY < 0 ? 1.2 : 1 / 1.2)));
      const s2 = this.fit() * this.z; this.cx = ix - (mx - cv.width / 2) / s2 / this.W;
      this.cy = iy - (my - cv.height / 2) / s2 / this.H; use(this.caseId, 'max_zoom', +this.z.toFixed(1));
      this.draw(); this.sync(); };
    cv.ondblclick = () => this.reset(true); }
}
function link(caseId){ const q = s => document.querySelector(`${s}[data-case="${caseId}"]`);
  return {view: q('.linkv') && q('.linkv').checked, contrast: q('.linkc') && q('.linkc').checked}; }
const viewers = [];
for (const c of DATA.cases){
  const pair = ['prior', 'current'].map(w => new Viewer(document.getElementById(`v_${c.id}_${w}`), c.id, w,
    c.img[w], w === 'current' && c.show_box ? c.boxes : []));
  pair[0].peer = pair[1]; pair[1].peer = pair[0]; viewers.push(...pair);
}
window.addEventListener('resize', () => viewers.forEach(v => v.resize()));
document.querySelectorAll('.ans').forEach(el => {
  if (answers[el.name] !== undefined) el.value = answers[el.name];
  const mark = () => el.classList.toggle('done', !!el.value);
  const keep = () => { answers[el.name] = el.value; mark(); persist(); count(); };
  mark(); el.addEventListener('input', keep); el.addEventListener('change', keep); });
function count(){ const all = [...document.querySelectorAll('select.ans')];
  document.querySelectorAll('.prog').forEach(p => p.textContent = `${all.filter(e => e.value).length} of ${all.length} scores answered`); }
window.addEventListener('beforeunload', () => { tick(); persist(); });
function missing(){ return [...document.querySelectorAll('select.ans')].filter(el => !el.value).map(el => el.dataset.label); }
document.querySelector('.save').onclick = () => {
  tick();
  const m = missing();  // partial saves are allowed: no prompt, the file lists what is still open
  const now = new Date().toISOString(), label = cid => { const k = DATA.cases.findIndex(c => c.id === cid);
    return k >= 0 ? tabs[k].textContent : cid; };
  const rows = [['form_id', 'doctor', 'saved_at', 'case_id', 'case', 'field', 'item', 'previous_score', 'answer']];
  const row = (cid, field, item, prev, ans) => rows.push([DATA.form_id, DATA.doctor, now, cid, cid ? label(cid) : '',
    field, item, prev, ans]);
  document.querySelectorAll('.ans').forEach(el => row(el.dataset.cid, el.name, el.dataset.item, el.dataset.prev || '',
    el.value));
  for (const [cid, u] of Object.entries(usage)) for (const [k, v] of Object.entries(u)) row(cid, 'usage:' + k,
    'viewer usage', '', v);
  row('', '_summary', 'complete', '', m.length ? 'no' : 'yes');
  row('', '_summary', 'scores still open', '', m.length);
  row('', '_summary', 'pixel check failed', '', (DATA.bad || []).join(' ') || 'none');
  const q = v => { v = v == null ? '' : String(v); return /[",\r\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; };
  const csv = '\ufeff' + rows.map(r => r.map(q).join(',')).join('\r\n') + '\r\n';
  const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([csv], {type: 'text/csv;charset=utf-8'}));
  a.download = DATA.answers_file; a.click(); persist();
  document.querySelectorAll('.status').forEach(s => s.textContent = 'Saved ' + new Date().toLocaleTimeString() +
    ` as ${DATA.answers_file} (Downloads folder)` + (m.length ? ` - ${m.length} score(s) still open; you can continue ` +
    'later and save again.' : ' - all scores answered. Please e-mail that file back.')); };
// Load answers: read a saved answers file back (continue after a refresh, in another browser or on another computer)
document.querySelector('.load').onclick = () => document.querySelector('.loadfile').click();
document.querySelector('.loadfile').onchange = e => { const f = e.target.files[0]; if (!f) return;
  f.text().then(t => { const recs = parseCSV(t.replace(/^\ufeff/, '')), h = recs.shift() || [];
    const col = k => h.indexOf(k), iF = col('field'), iA = col('answer'), iC = col('case_id'), iI = col('form_id');
    if (iF < 0 || iA < 0) { alert('This is not an answers file from this form.'); return; }
    const fid = (recs[0] || [])[iI];
    if (fid && fid !== DATA.form_id && !confirm('This answers file was saved from a different form (' + fid +
      '). Load it anyway?')) return;
    let n = 0;
    for (const r of recs) { const fld = r[iF], v = r[iA];
      if (fld && fld.startsWith('usage:')) { const cid = r[iC]; usage[cid] = usage[cid] || {};
        usage[cid][fld.slice(6)] = isNaN(+v) ? v : +v; }
      else if (fld && document.querySelector(`.ans[name="${fld}"]`)) { answers[fld] = v; if (v) n++; } }
    document.querySelectorAll('.ans').forEach(el => { if (answers[el.name] !== undefined) { el.value = answers[el.name];
      el.classList.toggle('done', !!el.value); } });
    persist(); count(); document.querySelectorAll('.status').forEach(s => s.textContent =
      `Loaded ${n} answers from ${f.name}.`); });
  e.target.value = ''; };
function parseCSV(t){ const out = []; let row = [], cur = '', inQ = false;
  for (let i = 0; i < t.length; i++){ const ch = t[i];
    if (inQ) { if (ch === '"') { if (t[i + 1] === '"') { cur += '"'; i++; } else inQ = false; } else cur += ch; }
    else if (ch === '"') inQ = true; else if (ch === ',') { row.push(cur); cur = ''; }
    else if (ch === '\n' || ch === '\r') { if (ch === '\r' && t[i + 1] === '\n') i++; row.push(cur); out.push(row);
      row = []; cur = ''; }
    else cur += ch; }
  if (cur || row.length) { row.push(cur); out.push(row); } return out; }
storeNote(); count();
const hm = location.hash.match(/case=(\d+)/);  // #case=N opens case N; otherwise the case open before a refresh
show(hm ? +hm[1] - 1 : Math.min(lastCase, pages.length - 1));
"""


def answers_name(dname, stamp):
    return f"{COND}_dicom_viewer_answers_{dname.replace('Dr. ', 'Dr')}_{stamp}.csv"


def page_html(cfg, doc, dname, cases, img_ids, stamp):
    low = cfg["title"].lower()
    other = next(d for d in D.DOCTORS if d != doc)
    oname = D.DOCTORS[other]
    n_dicom = sum(all(c["images"][w]["dicom"] for w in ("prior", "current")) for c in cases)
    tabs = [f'<button class="tab">{html.escape(c["label"])}</button>'
                                                            for c in cases]
    first = [c["label"] for c in cases if not c["per_doc"][doc]]
    intro = f"""
<div class="page"><div class="intro">
<h2>{cfg['title']} re-review with the original DICOM images - {dname}</h2>
<p>Thank you for the earlier scores. A radiologist said the static images in the PDF were hard to judge for
{low}. We have now obtained the original DICOM files. This file shows the {len(cases)} MIMIC-CXR {low} findings
that were scored on the earlier forms, in an adjustable viewer.
{n_dicom} of the {len(cases)} cases use the original DICOM images (12-bit: 4,096 grey levels, against 256 in the PDF).
Comparison 10 is shown from the same JPEG as before, because its DICOM files were not available (marked in orange).</p>
<p>Your previous scores are shown next to each question{f', with {oname}&#39;s previous scores where you both scored the case' if any(c['per_doc'][other] and c['per_doc'][doc] for c in cases) else ''}.
Please give your score on the same 1-5 scale. You may keep your earlier score or change it.</p>
{('<p class="first"><b>New cases for you:</b> ' + html.escape(', '.join(first)) + ' were scored before by ' + oname +
  ' only. For these there is no previous score of yours, and ' + oname + '&#39;s scores are not shown, so that '
  'your read is independent.</p>') if first else ''}
<h3>Viewer</h3><ul>
<li><b>Contrast / brightness (window / level):</b> drag with the left mouse button (left-right = window width,
up-down = level), or use the sliders. Values are in the DICOM's own 0-4095 scale.</li>
<li><b>Presets:</b> start view (0.5-99.5% of this image's values); DICOM header window (full range); dark areas (lungs);
bright areas (mediastinum, bone). Presets are computed from each image's values, not by any AI model.</li>
<li><b>Zoom:</b> mouse wheel, at the cursor (up to 16x; at 2x and above, pixels are shown without smoothing).
<b>Pan:</b> right-drag, or Shift + left-drag. <b>Double-click</b> = reset.</li>
<li><b>Link:</b> zoom/pan of prior and current are linked by default; contrast linking is off by default, because the
two exposures can differ.</li>
<li><b>Invert</b>, <b>Full screen</b>. <b>Enhanced (CLAHE):</b> an optional contrast-enhanced 8-bit copy (image
processing only, no AI model). It can exaggerate edges and skin folds; please judge on the original image too.</li>
<li><b>CheXagent box:</b> off by default; the button shows the same box as on the original form (a model-generated
candidate location), only where the form showed it.</li>
<li>Image left = patient's right. Images are shown in the same orientation as on the forms.</li>
<li>The page checks that every DICOM image was decoded without any pixel change. If a red warning appears at the top,
please tell us.</li></ul>
<h3>Scores</h3>
<p>Scale: 5 completely correct, 4 mostly correct, 3 partially correct, 2 mostly incorrect, 1 completely incorrect;
N/A = not applicable or cannot be assessed.</p>
<p><b>Agree</b>: the automated image check supports the finding (score at or above the support cut-off, a likelihood
ratio of at least 5, and it locates the finding on the reported side). <b>Not agree</b>: the evidence is too weak (below
the support cut-off), leans against it, places it on the opposite side, or could not locate it.</p>
<p class="legend">Report highlighting (automatic; please read the full report): <mark class="pos">{cfg['legend'][0]}</mark>
<mark class="mention">{cfg['legend'][1]}</mark></p>
<h3>Saving</h3>
<p>Your answers are kept in this browser while you work (you can close and reopen this file on the same computer).
When finished, press <b>Save answers</b> (top right). A small file <code>{html.escape(answers_name(dname, stamp))}</code>
is saved to your Downloads folder; please e-mail it back. The saved file also records which viewer tools you used on
each case (contrast, presets, zoom, invert, enhancement, time on the case) and nothing else.</p>
<p>This file is large (it contains the full-resolution images) and may take several seconds to open; each case takes a
moment to appear the first time it is shown.</p>
<p class="warn">Contains MIMIC-CXR images and reports (PhysioNet credentialed data use agreement): do not distribute or
upload.</p></div></div>"""
    pages = []  # no instructions page (team request); the per-case notes and header carry what is needed
    for i, c in enumerate(cases):
        cid = f"c{i + 1}"
        mine, theirs = c["per_doc"][doc], c["per_doc"][other]
        show_theirs = bool(mine and theirs)
        ref = mine[0] if mine else c["base"]
        stated = ref["row_type"] == "MedGemma stated"
        has_box = stated and bool(c["boxes"])
        kinds = {w: ("dicom" if c["images"][w]["dicom"] else "jpeg") for w in ("prior", "current")}

        def vw(w, label):
            box = '<button class="box" title="Box as on the original form">CheXagent box</button>' \
                if (w == "current" and has_box) else ""
            k = kinds[w]
            tag = f'<span class="kind {k}">{"DICOM 12-bit" if k == "dicom" else "JPEG 8-bit (no DICOM)"}</span>'
            return f"""<div class="vw" id="v_{cid}_{w}"><div class="bar"><b>{label}</b>{tag}
<select class="preset" title="Window presets"><option value="">presets</option><option value="start">start view</option>
<option value="header">DICOM header window</option><option value="dark">dark areas (lungs)</option>
<option value="bright">bright areas</option></select>
window<input class="sw" type="range" min="4" max="8192" step="1">
level<input class="sl" type="range" min="-1024" max="5119" step="1">
<button class="inv">Invert</button><button class="enh">Enhanced (CLAHE)</button>{box}
<button class="rst">Reset</button><button class="fs">Full screen</button></div>
<canvas></canvas><div class="read"></div></div>"""
        what = describe(cfg, c, ref)
        rows = []
        for k, lab in D.COLS:
            if k not in ref["asked"]:
                continue
            nm = f"{cid}_{k}"
            opts = "".join(f"<option>{html.escape(o)}</option>" for o in D.SCORE_OPTS)
            prev_mine = score_txt(mine, k) if mine else "<i>new case</i>"
            prev_plain = "; ".join(f"{e['scores'][k] if e['scores'][k] is not None else 'blank'} ({SHORT[e['form']]})"
                                   for e in mine if k in e["asked"]) if mine else "new case"
            prev_theirs = f'<td class="theirs">{score_txt(theirs, k)}</td>' if show_theirs else ""
            rows.append(f"""<tr><td><b>{html.escape(lab)}</b><div class="what">{html.escape(what[k])}</div></td>
<td class="mine">{prev_mine}</td>{prev_theirs}
<td><select class="ans" name="{nm}" data-label="{html.escape(c['label'])}: {html.escape(lab)}" data-cid="{cid}"
data-item="{html.escape(lab)}" data-prev="{html.escape(prev_plain)}">{opts}</select></td></tr>""")
        qs = []
        for q, opts, key in VIEWER_Q:
            q = q.format(low=low)
            o = "".join(f"<option>{html.escape(x)}</option>" for x in opts)
            qs.append(f"""<div class="q">{html.escape(q)}</div><select class="ans" name="{cid}_{key}"
data-label="{html.escape(c['label'])}: {html.escape(q)}">{o}</select>""")
        coms = [f'{D.DOCTORS[e["doctor"]]} ({SHORT[e["form"]]}): "{e["comment"]}"'
                for e in mine + (theirs if show_theirs else []) if e["comment"]]
        coms = [" / ".join(s.strip() for s in x.splitlines() if s.strip()) for x in coms]  # line breaks -> " / "
        notes = []
        if not mine:
            notes.append(f"New case for you: scored before by {oname} only; their scores are not shown.")
        elif len(mine) > 1:
            notes.append("You scored this same finding (same model output) on two forms; both scores are listed.")
        notes += c["shared"]
        notes_html = "".join(f'<p class="note">{html.escape(x)}</p>' for x in notes)
        com_html = ("<p><b>Previous comments:</b> " + html.escape("; ".join(coms)) + "</p>") if coms else ""
        th_theirs = f'<th style="color:#7a3b00">{oname}<br>previous</th>' if show_theirs else ""
        pages.append(f"""
<div class="page" data-case="{cid}"><div class="bad">Warning: an image on this page was not decoded exactly. Please
tell us which browser you used.</div><div class="case"><div>
<div class="viewers">{vw('prior', 'Prior')}{vw('current', 'Current')}
<div class="global"><label><input type="checkbox" class="linkv" data-case="{cid}" checked> Link zoom / pan</label>
<label><input type="checkbox" class="linkc" data-case="{cid}"> Link contrast</label>
<span>MIMIC-CXR; projection: {html.escape(ref['projection'] or 'not recorded')}</span>
<span>Left-drag = window/level, wheel = zoom, right-drag = pan, double-click = reset</span></div></div>
<div class="reports"><div class="rep"><h3>GROUND TRUTH REPORT</h3>{c['truth_html']}</div>
<div class="rep"><h3>GENERATED REPORT (MedGemma)</h3>{c['gen_html']}</div></div></div>
<div class="side"><h2>{html.escape(c['label'])} - {cfg['title']}</h2>
<p class="note">Each score (1-5) rated how correct the model output was. Model outputs are exactly as shown on the
original form.</p>
<table class="sc"><tr><th>What was scored</th><th>{dname}<br>previous</th>{th_theirs}<th>{dname}<br>NEW score</th></tr>
{''.join(rows)}</table>{notes_html}{com_html}
<div class="q" style="margin-top:12px">Comment (optional)</div><textarea class="ans" name="{cid}_comment" data-cid="{cid}" data-item="Comment"></textarea>
<div class="status"></div></div></div></div>""")
    return tabs, pages


def main():
    cfg, cases = build_cases()
    for c in cases:
        print(c["label"], {w: (v["dicom_id"], v["match_r"]) for w, v in c["images"].items()}, "boxes", c["boxes"])
    # shared images (same DICOM, or same JPEG content) across cases
    key = lambda v: v["dicom_id"] or "jpg_" + hashlib.sha256(Path(v["jpeg"]).read_bytes()).hexdigest()[:16]  # noqa
    seen = {}
    for c in cases:
        for w in ("prior", "current"):
            seen.setdefault(key(c["images"][w]), []).append((c["label"], w))
    for c in cases:
        c["shared"] = [f"The {w} X-ray here is the same image as the {w2} X-ray of {t2}."
                       for w in ("prior", "current") for t2, w2 in seen[key(c["images"][w])] if t2 != c["label"]]
    jobs = {}
    for c in cases:
        for w in ("prior", "current"):
            v = c["images"][w]
            jobs[key(v)] = (key(v), "dicom" if v["dicom"] else "jpeg", v["dicom"] or v["jpeg"])
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=6) as ex:
        enc = dict(ex.map(encode, jobs.values()))
    print(f"encoded {len(enc)} images in {time.time() - t0:.0f} s")
    ids = {k: f"im{n}" for n, k in enumerate(enc)}
    # --stamp YYYYmmdd-HHMMSS rebuilds an existing pair in place (overwrites those two files; team request)
    stamp = sys.argv[sys.argv.index("--stamp") + 1] if "--stamp" in sys.argv else time.strftime("%Y%m%d-%H%M%S")
    for doc, dname in D.DOCTORS.items():
        form_id = f"{COND}_dicom_viewer_{dname.replace('Dr. ', 'Dr')}_{stamp}"
        data = {"form_id": form_id, "condition": COND, "doctor": dname, "answers_file": answers_name(dname, stamp),
                "cases": [{"id": f"c{i + 1}", "title": c["title"], "boxes": c["boxes"],
                           "show_box": (c["per_doc"][doc] or [c["base"]])[0]["row_type"] == "MedGemma stated"
                           and bool(c["boxes"]),
                           "img": {w: ids[key(c["images"][w])] for w in ("prior", "current")}}
                          for i, c in enumerate(cases)],
                "images": {ids[k]: {x: v[x] for x in ("orig", "clahe", "checksum", "presets", "w", "h", "kind")}
                           for k, v in enc.items()}}
        tabs, pages = page_html(cfg, doc, dname, cases, ids, stamp)
        data_json = json.dumps(data).replace("</", "<\\/")
        doc_html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{cfg['title']} DICOM re-review - {dname}</title>
<style>{CSS}</style></head><body>
<header><h1>{cfg['title']} DICOM re-review - {dname}</h1>{''.join(tabs)}
<span class="dua">MIMIC-CXR (PhysioNet DUA): do not distribute</span><span class="prog"></span><button class="load" title="Read a saved answers file back in, to continue where you left off">Load answers</button><input type="file" class="loadfile" accept=".csv,text/csv" hidden><button class="save" title="Saves a small answers file to your Downloads folder. You can save part-way and save again later; please e-mail the final file back.">Save answers</button><span class="keep"></span></header>
<div class="bad">Warning: an image was not decoded exactly in this browser. Please tell us which browser you used.</div>
{''.join(pages)}
<script type="application/json" id="data">{data_json}</script>
<script>{JS}</script></body></html>"""
        out = OUT / f"{form_id}.html"
        out.write_text(doc_html, encoding="utf-8")
        meta = {"condition": COND, "doctor": dname, "html": str(out), "answers_file": answers_name(dname, stamp),
                "dicom_dir": str(DICOM_DIR),
                "cases": [{"field_prefix": f"c{i + 1}", "label": c["label"], "title": c["title"],
                           "first_read": not c["per_doc"][doc],
                           "colleague_scores_shown": bool(c["per_doc"][doc] and c["per_doc"][next(
                               d for d in D.DOCTORS if d != doc)]),
                           "images": c["images"], "boxes": c["boxes"], "box_source": c["box_src"],
                           "previous": [{"form": e["form"], "form_case": e["form_case"], "row_type": e["row_type"],
                                         "shown": e["name"], "scores": e["scores"], "comment": e["comment"]}
                                        for e in c["per_doc"][doc]],
                           "items": [k for k, _ in D.COLS if k in (c["per_doc"][doc] or [c["base"]])[0]["asked"]]}
                          for i, c in enumerate(cases)],
                "image_checksums": {ids[k]: {"source": jobs[k][2], "kind": v["kind"], "checksum": v["checksum"],
                                             "size": [v["w"], v["h"]], "presets": v["presets"], "meta": v["meta"]}
                                    for k, v in enc.items()},
                "questions": []}  # viewer questions removed (team request); only scores and a comment
        out.with_suffix(".fields.json").write_text(json.dumps(meta, indent=1, default=str), encoding="utf-8")
        print(f"-> {out} ({out.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
