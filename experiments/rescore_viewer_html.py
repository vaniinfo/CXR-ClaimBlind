"""Re-score form as ONE self-contained HTML file per radiologist, with an adjustable image viewer (requested by a
radiologist for pneumothorax: "it would have been better if I could have changed the contrast").

Same cases, reports, highlighting, model outputs and previous scores as experiments/disagreement_rescore_form.py
(the 19-case comparisons where Dr. Franco and Dr. Siddharth gave different verdicts, 3-5 correct / 1-2 incorrect).
Instead of static images, each case has a viewer for the prior and current X-ray:
  - window / level (contrast / brightness): drag with the left mouse button, or the sliders; presets;
  - zoom (mouse wheel, at the cursor) and pan (right-drag, or Shift + left-drag); double-click = reset;
  - invert; an optional contrast-enhanced version (CLAHE, image processing only, precomputed); full screen;
  - the CheXagent box, off by default, only where the original form showed it;
  - prior and current can be linked (same contrast and zoom).
Images are the original full-resolution JPEG bytes (not re-encoded); the CLAHE versions are processed copies.
Caveat (stated in the file): these are 8-bit JPEGs, already windowed once, not the original DICOMs.

Answers are kept in the browser while working and saved with a button as a small .json file that the radiologist
sends back. The file also records which viewer tools were used on each case (stated in the instructions).
No server, no external code, works offline. Nothing else changes. New time-stamped files in logs/ (MIMIC-CXR content,
PhysioNet credentialed DUA: send only to the credentialed radiologists, do not host online).

    .venv/Scripts/python.exe experiments/rescore_viewer_html.py pneumothorax
"""

import base64
import html
import io
import json
import re
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import disagreement_rescore_form as D  # noqa: E402
import focused_conditions_report as FC  # noqa: E402

LOGS = D.LOGS
VIEWER_Q = [
    ("Did adjusting contrast / brightness, zoom or the enhancement help you decide whether {low} is present?",
     ["", "Yes - helpful", "Somewhat", "No", "I did not use them"], "viewer_helpful"),
    ("Did the adjustable viewer change any of your scores?", D.CHANGED_OPTS, "viewer_changed"),
    ("Compared with the static images in the PDF, how confident are you in your scores for this case?",
     ["", "More confident", "About the same", "Less confident"], "viewer_confidence"),
]


def data_url_file(path):
    return "data:image/jpeg;base64," + base64.b64encode(Path(path).read_bytes()).decode()


def data_url_clahe(path):
    from skimage import exposure
    a = np.asarray(Image.open(path).convert("L"), dtype=float) / 255.0
    e = (exposure.equalize_adapthist(a, clip_limit=0.02) * 255).round().astype(np.uint8)
    buf = io.BytesIO()
    Image.fromarray(e).save(buf, format="JPEG", quality=92)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def marked_html(text, cfg):
    """Report text with condition sentences highlighted (same keyword rule as the PDF)."""
    blocks, para = [], []
    for line in text.splitlines():
        st = line.strip()
        if not st:
            continue
        if D.is_header(st, para):
            if para:
                blocks.append(("para", " ".join(para)))
                para = []
            blocks.append(("head", st))
        else:
            para.append(st)
    if para:
        blocks.append(("para", " ".join(para)))
    out = []
    for kind, txt in blocks:
        if kind == "head":
            k = D.classify(txt, cfg)
            out.append(f'<div class="rh">{span(txt, k)}</div>')
        else:
            out.append("<p>" + "".join(span(m.group(), D.classify(m.group(), cfg))
                                       for m in re.finditer(r"[^.]+\.?", txt)) + "</p>")
    return "\n".join(out)


def span(t, k):
    t = html.escape(t)
    return f'<mark class="{k}">{t}</mark>' if k else t


def case_records(cond, cfg, entries, v26, cases, texts):
    """Per case: images, boxes and per-doctor score tables (logic as in disagreement_rescore_form.main)."""
    out = []
    low = cfg["title"].lower()
    for t, diff in cases:
        e0 = next(e for e in entries if e.get("title19") == t and e["condition"] == cond)
        rec = v26[t]
        tx = texts[t]
        per_doc = {}
        for doc, dname in D.DOCTORS.items():
            other = next(d for d in D.DOCTORS if d != doc)
            pick = lambda d_: sorted([e for e in entries if e["doctor"] == d_ and e["condition"] == cond  # noqa: E731
                                      and e.get("title19") == t], key=lambda e: e["form"] != "MIMIC-19")
            mine, theirs = pick(doc), pick(other)
            e19 = mine[0]
            assert e19["form"] == "MIMIC-19"
            stated = e19["row_type"] == "MedGemma stated"
            pp = e19.get("p_present")
            rv = next((r_ for r_ in rec.get("review", []) if r_["finding"] == cond), {})
            loc = e19["name"].split("CheXagent: ")[1].rstrip(")") if "CheXagent: " in e19["name"] else ""
            mg_q = " ".join(f'"{q_}"' for q_, _ in D.condition_sentences(tx["generated_text"], cfg)) or \
                cfg["no_wording"]
            what = {
                "medgemma": (f"MedGemma reported: \"{e19['name'].split(' (')[0]}\". Its {cfg['wording']}: {mg_q}")
                if stated else f"MedGemma did not report {low} (shown as 'Not detected'). Its {cfg['wording']}: {mg_q}",
                "chexagent": (f"CheXagent's check of MedGemma's {low}: {e19['chexagent_shown']} (probability {pp:.2f}"
                              + (f"; support cut-off {rv['support_from']:.2f}" if rv.get("support_from") else "")
                              + (f"; CheXagent located it: {rv['image_location']}; side in MedGemma's report: "
                                 f"{rv['report_side']}" if rv.get("report_side") and rv.get("image_location") else "")
                              + ").") if stated else
                (f"CheXagent found {low} on its own, shown as '{cfg['title']}' in the CheXagent column (probability "
                 f"{pp:.2f}" + (f"; location: {loc}" if loc else "") + ")."),
                "change": f"MedGemma's change vs prior: {e19['change'] or 'not stated'}.",
                "grounding": f"CheXagent's box for {low}: shown with the 'CheXagent box' button on the current X-ray.",
            }
            fmt = lambda es, k: "<br>".join(  # noqa: E731
                f"{e['scores'][k] if e['scores'][k] is not None else 'blank'}"
                + ("" if e["form"] == "MIMIC-19" else f" <span class=form>({D.FORM_NAME[e['form']]})</span>")
                for e in es)
            items = [{"key": k, "label": lab, "what": what[k], "mine": fmt(mine, k), "theirs": fmt(theirs, k),
                      "previous": {e["form"]: e["scores"][k] for e in mine},
                      "other_previous": {e["form"]: e["scores"][k] for e in theirs}}
                     for k, lab in D.COLS if k in e19["asked"]]
            extra = [(D.DOCTORS[e["doctor"]], e) for e in mine[1:] + theirs[1:]]
            per_doc[doc] = {
                "items": items, "other": D.DOCTORS[other],
                "extra": ("First value = 19-case form; a value in brackets = the same finding (same model output) "
                          "scored again on another form: " + "; ".join(
                              f"{n} {D.FORM_NAME[e['form']]} ({e['form_case']})" for n, e in extra) + ".")
                if extra else "",
                "comments": [f'{D.DOCTORS[e["doctor"]]} ({D.FORM_NAME[e["form"]]}): "{e["comment"]}"'
                             for e in mine + theirs if e["comment"]],
                "show_box": stated}
        vp = next((p for p in rec["visual_proof"] if p["finding"] == cond and p.get("boxes")), None)
        boxes = [b["box_normalized"] for b in vp["boxes"]] if vp else []
        out.append({"title": t, "diff": diff, "projection": e0["projection"] or "not recorded",
                    "prior": e0["prior"], "current": e0["current"], "boxes": boxes,
                    "truth_html": marked_html(tx["truth_text"], cfg), "gen_html": marked_html(tx["generated_text"], cfg),
                    "per_doc": per_doc})
    # same image file used in two cases (e.g. one case's prior = another case's current): say so on the page
    import hashlib
    key = lambda f: hashlib.sha256(Path(f).read_bytes()).hexdigest()  # noqa: E731  (same image, different folders)
    seen = {}
    for c in out:
        for w in ("prior", "current"):
            seen.setdefault(key(c[w]), []).append((c["title"], w))
    for c in out:
        c["shared"] = [f"The {w} X-ray here is the same image as the {w2} X-ray of {t2}."
                       for w in ("prior", "current")
                       for t2, w2 in seen[key(c[w])] if t2 != c["title"]]
    return out


CSS = """
*{box-sizing:border-box} body{margin:0;font:14px/1.4 Segoe UI,Arial,sans-serif;color:#222;background:#f3f4f6}
header{background:#1f3a5f;color:#fff;padding:8px 14px;display:flex;gap:14px;align-items:center;flex-wrap:wrap}
header h1{font-size:17px;margin:0 12px 0 0} header .tab{background:#2f5687;border:0;color:#fff;padding:6px 12px;
border-radius:4px;cursor:pointer;font-size:14px} header .tab.on{background:#fff;color:#1f3a5f;font-weight:600}
header .save{margin-left:auto;background:#1b8a3a;color:#fff;border:0;padding:7px 14px;border-radius:4px;
font-weight:600;cursor:pointer} .dua{font-size:11px;color:#ffd38a}
.page{display:none;padding:10px 14px} .page.on{display:block}
.intro{max-width:980px;background:#fff;padding:16px 22px;border-radius:6px} .intro li{margin:4px 0}
.case{display:grid;grid-template-columns:minmax(0,1fr) 430px;gap:12px}
.viewers{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.vw{background:#000;border-radius:4px;display:flex;flex-direction:column;min-width:0}
.vw .bar{background:#262b33;color:#ddd;font-size:12px;padding:4px 6px;display:flex;flex-wrap:wrap;gap:4px 8px;
align-items:center} .vw .bar b{color:#fff;font-size:13px;margin-right:4px}
.vw .bar button,.vw .bar select{background:#3a414c;color:#eee;border:1px solid #555;border-radius:3px;
font-size:12px;padding:2px 6px;cursor:pointer} .vw .bar button.on{background:#c98a12;color:#000}
.vw .bar input[type=range]{width:90px} .vw canvas{width:100%;height:68vh;display:block;cursor:crosshair}
.vw .read{color:#9ab;font-size:11px;padding:2px 6px}
.vw:fullscreen canvas{height:calc(100vh - 60px)}
.global{grid-column:1/3;font-size:12px;color:#444;display:flex;gap:16px;align-items:center;flex-wrap:wrap}
.reports{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:10px}
.rep{background:#fff;border-radius:6px;padding:8px 12px;font-size:13px;max-height:40vh;overflow:auto}
.rep h3{margin:0 0 4px;font-size:13px} .rep p{margin:4px 0} .rh{font-weight:600;margin-top:6px}
mark.pos{background:#ffe14d} mark.mention{background:#cfe3ff}
.side{background:#fff;border-radius:6px;padding:10px 12px;max-height:calc(100vh - 70px);overflow:auto;
position:sticky;top:8px} .side h2{font-size:15px;margin:2px 0 6px}
table.sc{width:100%;border-collapse:collapse;font-size:12.5px} table.sc th{text-align:left;font-size:12px;
border-bottom:1px solid #ccc;padding:3px} table.sc td{vertical-align:top;padding:4px 3px;border-bottom:1px solid #eee}
.mine{font-weight:700} .theirs{font-weight:700;color:#7a3b00} .form{font-weight:400;color:#777;font-size:11px}
.what{font-size:12px;color:#444} select.ans{width:100%;font-size:12.5px;padding:2px;background:#eef5ff}
select.ans.done{background:#e6f6ea} .q{margin:10px 0 2px;font-size:13px} textarea{width:100%;min-height:70px;
font:13px Segoe UI,Arial} .note{font-size:12px;color:#555;font-style:italic} .warn{color:#b00020}
.legend mark{padding:0 4px} .status{font-size:12px;margin-top:8px;color:#1b6e30}
"""

JS = r"""
const DATA = JSON.parse(document.getElementById('data').textContent);
const STORE = 'rescore_viewer:' + DATA.form_id;
let saved = JSON.parse(localStorage.getItem(STORE) || '{}');
const answers = saved.answers || {}; const usage = saved.usage || {};
function persist(){ localStorage.setItem(STORE, JSON.stringify({answers, usage})); }
function use(caseId, what, v){ usage[caseId] = usage[caseId] || {}; const u = usage[caseId];
  if (v === undefined) u[what] = (u[what] || 0) + 1; else u[what] = Math.max(u[what] || 0, v); persist(); }

// ---------------- tabs
const tabs = [...document.querySelectorAll('.tab')], pages = [...document.querySelectorAll('.page')];
let activeCase = null, caseStart = Date.now();
function tick(){ if (activeCase) { const u = usage[activeCase] = usage[activeCase] || {};
    u.seconds_on_case = (u.seconds_on_case || 0) + Math.round((Date.now() - caseStart) / 1000); }
  caseStart = Date.now(); persist(); }
function show(i){ tick();
  tabs.forEach((t, j) => t.classList.toggle('on', i === j)); pages.forEach((p, j) => p.classList.toggle('on', i === j));
  activeCase = pages[i].dataset.case || null; caseStart = Date.now(); persist();
  viewers.filter(v => v.caseId === activeCase).forEach(v => { v.resize(); }); }
tabs.forEach((t, i) => t.onclick = () => show(i));

// ---------------- viewer
class Viewer {
  constructor(root, caseId, which, srcs, boxes){
    this.root = root; this.caseId = caseId; this.which = which; this.srcs = srcs; this.boxes = boxes;
    this.cv = root.querySelector('canvas'); this.ctx = this.cv.getContext('2d');
    this.wc = 127.5; this.ww = 255; this.inv = false; this.mode = 'orig'; this.showBox = false;
    this.z = 1; this.cx = 0.5; this.cy = 0.5; this.gray = {}; this.dirty = true; this.peer = null;
    const q = s => root.querySelector(s);
    this.sW = q('.sw'); this.sL = q('.sl'); this.read = q('.read');
    this.sW.oninput = () => { this.ww = +this.sW.value; this.changed('contrast_changes'); };
    this.sL.oninput = () => { this.wc = 255 - +this.sL.value; this.changed('contrast_changes'); };
    q('.preset').onchange = e => { const [w, c] = e.target.value.split(',').map(Number);
      this.ww = w; this.wc = c; e.target.selectedIndex = 0; this.changed('preset_used'); };
    q('.inv').onclick = () => { this.inv = !this.inv; this.changed('invert_used'); };
    q('.enh').onclick = () => { this.mode = this.mode === 'orig' ? 'clahe' : 'orig'; this.load().then(() =>
      this.changed('enhancement_used')); };
    const bx = q('.box'); if (bx) bx.onclick = () => { this.showBox = !this.showBox; use(caseId, 'box_toggled');
      this.draw(); };
    q('.rst').onclick = () => this.reset(true);
    q('.fs').onclick = () => { use(caseId, 'fullscreen_used'); root.requestFullscreen ? root.requestFullscreen() : 0; };
    document.addEventListener('fullscreenchange', () => setTimeout(() => this.resize(), 50));
    this.bindMouse(); this.load();
  }
  load(){ const key = this.mode; if (this.gray[key]) { this.dirty = true; this.draw(); return Promise.resolve(); }
    return new Promise(res => { const im = new Image(); im.onload = () => {
      const c = document.createElement('canvas'); c.width = im.naturalWidth; c.height = im.naturalHeight;
      const x = c.getContext('2d'); x.drawImage(im, 0, 0); const d = x.getImageData(0, 0, c.width, c.height).data;
      const g = new Uint8Array(c.width * c.height); for (let i = 0; i < g.length; i++) g[i] = d[i * 4];
      this.gray[key] = g; this.W = c.width; this.H = c.height;
      this.proc = this.proc || document.createElement('canvas'); this.proc.width = this.W; this.proc.height = this.H;
      this.img = this.proc.getContext('2d').createImageData(this.W, this.H);
      this.dirty = true; this.resize(); res(); }; im.src = this.srcs[key]; }); }
  lut(){ const L = new Uint8ClampedArray(256), lo = this.wc - this.ww / 2;
    for (let v = 0; v < 256; v++){ let o = (v - lo) / this.ww * 255; o = Math.max(0, Math.min(255, o));
      L[v] = this.inv ? 255 - o : o; } return L; }
  render(){ const g = this.gray[this.mode]; if (!g) return; const L = this.lut(), d = this.img.data;
    for (let i = 0, j = 0; i < g.length; i++, j += 4){ const v = L[g[i]]; d[j] = d[j+1] = d[j+2] = v; d[j+3] = 255; }
    this.proc.getContext('2d').putImageData(this.img, 0, 0); this.dirty = false; }
  resize(){ const r = this.cv.getBoundingClientRect(), dpr = window.devicePixelRatio || 1;
    if (!r.width) return; this.cv.width = Math.round(r.width * dpr); this.cv.height = Math.round(r.height * dpr);
    this.draw(); }
  fit(){ return Math.min(this.cv.width / this.W, this.cv.height / this.H); }
  draw(){ if (!this.W || !this.cv.width) return; if (this.dirty) this.render();
    if (this.raf) return; this.raf = requestAnimationFrame(() => { this.raf = null; const c = this.ctx, s = this.fit() * this.z;
      c.setTransform(1, 0, 0, 1, 0, 0); c.fillStyle = '#000'; c.fillRect(0, 0, this.cv.width, this.cv.height);
      c.setTransform(s, 0, 0, s, this.cv.width / 2 - this.cx * this.W * s, this.cv.height / 2 - this.cy * this.H * s);
      c.imageSmoothingEnabled = this.z < 2; c.drawImage(this.proc, 0, 0);
      if (this.showBox) { c.strokeStyle = 'red'; c.lineWidth = 3 / s * (window.devicePixelRatio || 1);
        for (const [x1, y1, x2, y2] of this.boxes) c.strokeRect(x1 / 100 * this.W, y1 / 100 * this.H,
          (x2 - x1) / 100 * this.W, (y2 - y1) / 100 * this.H); }
      this.sW.value = this.ww; this.sL.value = 255 - this.wc;
      this.read.textContent = `contrast (window) ${Math.round(this.ww)}  brightness (level) ${Math.round(255 - this.wc)}` +
        `  zoom ${this.z.toFixed(1)}x  ${this.inv ? ' inverted' : ''}${this.mode === 'clahe' ? '  ENHANCED (CLAHE)' : ''}`;
      this.root.querySelector('.inv').classList.toggle('on', this.inv);
      this.root.querySelector('.enh').classList.toggle('on', this.mode === 'clahe');
      const bx = this.root.querySelector('.box'); if (bx) bx.classList.toggle('on', this.showBox); }); }
  changed(what){ this.ww = Math.max(2, Math.min(512, this.ww)); this.wc = Math.max(-128, Math.min(383, this.wc));
    use(this.caseId, what); this.dirty = true; this.draw(); this.sync(); }
  reset(user){ this.wc = 127.5; this.ww = 255; this.inv = false; this.z = 1; this.cx = 0.5; this.cy = 0.5;
    if (user) use(this.caseId, 'reset'); this.dirty = true; this.draw(); this.sync(); }
  sync(){ const p = this.peer; if (!p || !linked(this.caseId) || this._syncing) return; p._syncing = true;
    p.wc = this.wc; p.ww = this.ww; p.inv = this.inv; p.z = this.z; p.cx = this.cx; p.cy = this.cy;
    p.dirty = true; p.draw(); p._syncing = false; }
  bindMouse(){ const cv = this.cv; let drag = null;
    cv.oncontextmenu = e => e.preventDefault();
    cv.onmousedown = e => { drag = {x: e.clientX, y: e.clientY, pan: e.button !== 0 || e.shiftKey,
      wc: this.wc, ww: this.ww, cx: this.cx, cy: this.cy}; e.preventDefault(); };
    window.addEventListener('mouseup', () => drag = null);
    window.addEventListener('mousemove', e => { if (!drag) return; const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
      if (drag.pan) { const s = this.fit() * this.z / (window.devicePixelRatio || 1);
        this.cx = drag.cx - dx / s / this.W; this.cy = drag.cy - dy / s / this.H; use(this.caseId, 'pan_used');
        this.draw(); this.sync(); }
      else { this.ww = drag.ww + dx; this.wc = drag.wc + dy; this.changed('contrast_changes'); } });
    cv.onwheel = e => { e.preventDefault(); const r = cv.getBoundingClientRect(), dpr = window.devicePixelRatio || 1;
      const s = this.fit() * this.z, mx = (e.clientX - r.left) * dpr, my = (e.clientY - r.top) * dpr;
      const ix = (mx - cv.width / 2) / s / this.W + this.cx, iy = (my - cv.height / 2) / s / this.H + this.cy;
      this.z = Math.max(1, Math.min(16, this.z * (e.deltaY < 0 ? 1.2 : 1 / 1.2)));
      const s2 = this.fit() * this.z; this.cx = ix - (mx - cv.width / 2) / s2 / this.W;
      this.cy = iy - (my - cv.height / 2) / s2 / this.H; use(this.caseId, 'max_zoom', +this.z.toFixed(1));
      this.draw(); this.sync(); };
    cv.ondblclick = () => this.reset(true); }
}
function linked(caseId){ const el = document.querySelector(`.link[data-case="${caseId}"]`); return el && el.checked; }
const viewers = [];
for (const c of DATA.cases){
  const pair = ['prior', 'current'].map(w => new Viewer(document.getElementById(`v_${c.id}_${w}`), c.id, w,
    DATA.images[c.img[w]], w === 'current' && c.show_box ? c.boxes : []));
  pair[0].peer = pair[1]; pair[1].peer = pair[0]; viewers.push(...pair);
}
window.addEventListener('resize', () => viewers.forEach(v => v.resize()));

// ---------------- answers
document.querySelectorAll('.ans').forEach(el => {
  if (answers[el.name] !== undefined) el.value = answers[el.name];
  const mark = () => el.classList.toggle('done', !!el.value);
  mark(); el.addEventListener('input', () => { answers[el.name] = el.value; mark(); persist(); }); });
function missing(){ return [...document.querySelectorAll('select.ans')].filter(el => !el.value).map(el => el.dataset.label); }
document.querySelector('.save').onclick = () => {
  tick();
  const m = missing(); if (m.length && !confirm(`${m.length} question(s) not answered yet:\n\n` + m.join('\n') +
    '\n\nSave anyway? (You can open this file again later and continue.)')) return;
  const out = {form_id: DATA.form_id, condition: DATA.condition, doctor: DATA.doctor, saved_at: new Date().toISOString(),
    answers, viewer_usage: usage, unanswered: m};
  const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([JSON.stringify(out, null, 1)],
    {type: 'application/json'})); a.download = DATA.answers_file; a.click(); persist();
  document.querySelectorAll('.status').forEach(s => s.textContent = 'Saved ' + new Date().toLocaleTimeString() +
    ` as ${DATA.answers_file} (in your Downloads folder). Please e-mail that file back.`); };
show(0);
"""


def page_html(cfg, cond, dname, doc, recs, stamp):
    low = cfg["title"].lower()
    other_name = next(v for k, v in D.DOCTORS.items() if k != doc)
    tabs = ['<button class="tab">Instructions</button>'] + [
        f'<button class="tab">{html.escape(r["title"].replace(" of 19", ""))}</button>' for r in recs]
    intro = f"""
<div class="page"><div class="intro">
<h2>{cfg['title']} re-review with an adjustable viewer - {dname}</h2>
<p>Thank you for the earlier scores. A radiologist asked to be able to change the contrast instead of reading a
static image.
This file shows the same {len(recs)} {low} finding{'s' if len(recs) != 1 else ''} from the 19-case form, with an
adjustable viewer. On these findings you and {other_name} gave different verdicts earlier (one scored 3-5, the other
1-2). Both radiologists' previous scores are shown. Please give your own score on the same 1-5 scale; you may keep your
earlier score or change it.</p>
<h3>Viewer</h3><ul>
<li><b>Contrast / brightness (window / level):</b> drag with the left mouse button (left-right = contrast width,
up-down = brightness), or use the sliders and presets.</li>
<li><b>Zoom:</b> mouse wheel, at the cursor. <b>Pan:</b> right-drag, or Shift + left-drag. <b>Double-click</b> = reset.</li>
<li><b>Invert</b> (black-white), <b>Full screen</b>, and <b>Link prior + current</b> (same contrast and zoom on both).</li>
<li><b>Enhanced (CLAHE):</b> an optional contrast-enhanced copy (image processing only, no AI model). It can exaggerate
edges and skin folds; please judge on the original image too.</li>
<li><b>CheXagent box:</b> off by default; the button shows the same red box as on the original form (model-generated
candidate location), only where the original form showed it.</li>
<li>Image left = patient's right.</li>
<li class="warn">Limitation: these are the full-resolution 8-bit JPEG images from the dataset (already windowed once
and compressed), not the original DICOM files, so the adjustable range is smaller than on PACS.</li></ul>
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
When finished, press <b>Save answers</b> (top right). A small file <code>{html.escape(answers_name(cond, dname, stamp))}
</code> is saved to your Downloads folder; please e-mail it back. The saved file also records which viewer tools you used
on each case (contrast, zoom, invert, enhancement, time on the case) and nothing else.</p>
<p class="warn">Contains MIMIC-CXR images and reports (PhysioNet credentialed data use agreement): do not distribute or
upload.</p></div></div>"""
    pages = [intro]
    for i, r in enumerate(recs):
        cid = f"c{i + 1}"
        P = r["per_doc"][doc]
        has_box = P["show_box"] and bool(r["boxes"])

        def vw(w, label):
            box = '<button class="box" title="Red box as on the original form">CheXagent box</button>' \
                if (w == "current" and has_box) else ""
            return f"""<div class="vw" id="v_{cid}_{w}"><div class="bar"><b>{label}</b>
<select class="preset" title="Contrast presets"><option>presets</option><option value="255,127.5">default</option>
<option value="160,80">dark areas (lung)</option><option value="110,70">dark areas, high contrast</option>
<option value="160,175">bright areas</option></select>
contrast<input class="sw" type="range" min="2" max="512" step="1">
brightness<input class="sl" type="range" min="-128" max="383" step="1">
<button class="inv">Invert</button><button class="enh">Enhanced (CLAHE)</button>{box}
<button class="rst">Reset</button><button class="fs">Full screen</button></div>
<canvas></canvas><div class="read"></div></div>"""
        rows = []
        for it in P["items"]:
            nm = f"{cid}_{it['key']}"
            opts = "".join(f"<option>{html.escape(o)}</option>" for o in D.SCORE_OPTS)
            rows.append(f"""<tr><td><b>{html.escape(it['label'])}</b><div class="what">{html.escape(it['what'])}</div></td>
<td class="mine">{it['mine']}</td><td class="theirs">{it['theirs']}</td>
<td><select class="ans" name="{nm}" data-label="{html.escape(r['title'])}: {html.escape(it['label'])}">{opts}</select></td></tr>""")
        qs = []
        for q, opts, key in VIEWER_Q:
            q = q.format(low=low)
            o = "".join(f"<option>{html.escape(x)}</option>" for x in opts)
            qs.append(f"""<div class="q">{html.escape(q)}</div><select class="ans" name="{cid}_{key}"
data-label="{html.escape(r['title'])}: {html.escape(q)}">{o}</select>""")
        notes = "".join(f'<p class="note">{html.escape(x)}</p>' for x in [P["extra"]] + r["shared"] if x)
        coms = ("<p><b>Previous comments:</b> " + html.escape("; ".join(P["comments"])) + "</p>") if P["comments"] else ""
        pages.append(f"""
<div class="page" data-case="{cid}"><div class="case"><div>
<div class="viewers">{vw('prior', 'Prior')}{vw('current', 'Current')}
<div class="global"><label><input type="checkbox" class="link" data-case="{cid}" checked> Link prior + current
(same contrast and zoom)</label><span>MIMIC-CXR; projection: {html.escape(r['projection'])}</span>
<span>Left-drag = contrast/brightness, wheel = zoom, right-drag = pan, double-click = reset</span></div></div>
<div class="reports"><div class="rep"><h3>GROUND TRUTH REPORT</h3>{r['truth_html']}</div>
<div class="rep"><h3>GENERATED REPORT (MedGemma)</h3>{r['gen_html']}</div></div></div>
<div class="side"><h2>{html.escape(r['title'])} - {cfg['title']}</h2>
<p class="note">Each score (1-5) rated how correct the model output was. Model outputs are exactly as shown on the
original form.</p>
<table class="sc"><tr><th>What was scored</th><th>{dname}<br>previous</th><th style="color:#7a3b00">{other_name}<br>previous
</th><th>{dname}<br>NEW score</th></tr>{''.join(rows)}</table>{notes}{coms}
<h2 style="margin-top:12px">About the adjustable viewer</h2>{''.join(qs)}
<div class="q">Comment (optional)</div><textarea class="ans" name="{cid}_comment"></textarea>
<div class="status"></div></div></div></div>""")
    return tabs, pages


def answers_name(cond, dname, stamp):
    return f"{cond.replace(' ', '_')}_viewer_answers_{dname.replace('Dr. ', 'Dr')}_{stamp}.json"


def main(cond):
    cfg = D.CONFIG[cond]
    if cond not in FC.CONDS:
        FC.CONDS = FC.CONDS + (cond,)
    entries, _, v26, _, _ = FC.restore()
    cases = D.selected_cases(entries, cond)
    print("selected:", cases)
    texts = D.report_texts(v26, [t for t, _ in cases])
    recs = case_records(cond, cfg, entries, v26, cases, texts)
    # each image stored once, matched by content (one case's prior can be another case's current, in another folder)
    import hashlib
    sha = {r[w]: hashlib.sha256(Path(r[w]).read_bytes()).hexdigest() for r in recs for w in ("prior", "current")}
    uniq = {}
    for p, h in sha.items():
        if h not in uniq:
            uniq[h] = (data_url_file(p), data_url_clahe(p))
    hid = {h: f"im{k}" for k, h in enumerate(uniq)}
    ids = {p: hid[h] for p, h in sha.items()}
    stamp = time.strftime("%Y%m%d-%H%M%S")
    for doc, dname in D.DOCTORS.items():
        form_id = f"{cond.replace(' ', '_')}_viewer_{dname.replace('Dr. ', 'Dr')}_{stamp}"
        data = {"form_id": form_id, "condition": cond, "doctor": dname,
                "answers_file": answers_name(cond, dname, stamp),
                "cases": [{"id": f"c{i + 1}", "title": r["title"], "boxes": r["boxes"],
                           "show_box": r["per_doc"][doc]["show_box"] and bool(r["boxes"]),
                           "img": {w: ids[r[w]] for w in ("prior", "current")}} for i, r in enumerate(recs)],
                "images": {hid[h]: {"orig": u[0], "clahe": u[1]} for h, u in uniq.items()}}
        tabs, pages = page_html(cfg, cond, dname, doc, recs, stamp)
        data_json = json.dumps(data).replace("</", "<\\/")  # no "</script>" inside the data block
        doc_html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{cfg['title']} re-review - {dname}</title>
<style>{CSS}</style></head><body>
<header><h1>{cfg['title']} re-review - {dname}</h1>{''.join(tabs)}
<span class="dua">MIMIC-CXR (PhysioNet DUA): do not distribute</span><button class="save">Save answers</button></header>
{''.join(pages)}
<script type="application/json" id="data">{data_json}</script>
<script>{JS}</script></body></html>"""
        out = LOGS / f"{form_id}.html"
        out.write_text(doc_html, encoding="utf-8")
        meta = {"condition": cond, "doctor": dname, "html": str(out), "answers_file": answers_name(cond, dname, stamp),
                "cases": [r["title"] for r in recs],
                "fields": [{"field": f"c{i + 1}_{it['key']}", "title": r["title"], "item": it["key"], "doctor": dname,
                            "shown": it["what"], "previous": it["previous"], "other_previous": it["other_previous"]}
                           for i, r in enumerate(recs) for it in r["per_doc"][doc]["items"]]
                + [{"field": f"c{i + 1}_{k}", "title": r["title"], "item": k, "doctor": dname,
                    "question": q.format(low=cfg["title"].lower())}
                   for i, r in enumerate(recs) for q, _, k in VIEWER_Q]
                + [{"field": f"c{i + 1}_comment", "title": r["title"], "item": "comment", "doctor": dname}
                   for i, r in enumerate(recs)],
                "images": {r["title"]: {"prior": r["prior"], "current": r["current"]} for r in recs}}
        out.with_suffix(".fields.json").write_text(json.dumps(meta, indent=1, default=str), encoding="utf-8")
        print(f"-> {out} ({out.stat().st_size / 1e6:.1f} MB)\n-> {out.with_suffix('.fields.json')}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "pneumothorax")
