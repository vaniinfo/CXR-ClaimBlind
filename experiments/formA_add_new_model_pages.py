"""Add the new MedGemma version's reports to a COPY of a scored radiologist form, one added page after each case.

The original PDF is never modified. Every original page, form field and score is kept as is; a new page is inserted
after each case page showing, side by side, the report from the scored page (text as extracted from that page) and
the report the new model version wrote for the same prior and current images, then a table of "MedGemma finding"
and "MedGemma change (vs prior)" for both versions, both read by the same reader (experiments/formA_new_model_read.py).

    python experiments/formA_add_new_model_pages.py <scored form.pdf> <form record .json> <reports dir>
        <with-context reports dir> <reader .json> <out.pdf> <revision>

The reports dirs hold case_NN.json files written by experiments/demo_medgemma_report.py; a case found in the
with-context dir (new model given the prior report and indication) is shown instead of the no-context one.
"""

import sys as _sys, pathlib as _pathlib  # noqa: E401
_root = str(_pathlib.Path(__file__).resolve().parents[1])  # repository root, for medrax.paths
_root in _sys.path or _sys.path.append(_root)
from medrax import paths as cxr_paths  # noqa: E402  machine-specific locations (see .env.example)
import io
import json
import re
import sys
from pathlib import Path

from fpdf import FPDF
from pypdf import PdfReader, PdfWriter


SECTION = re.compile(r"^(\*\*)?(FINDINGS|IMPRESSION|Comparison of Current and Prior Chest X-rays|Impression)\b", re.I)


def scored_report(page_text):
    """The 'Generated Report' block of a scored page, with the PDF's hard line wraps joined back into paragraphs."""
    a, b = page_text.find("Generated Report"), page_text.find("Finding Comparison")
    lines = page_text[a + len("Generated Report"):b].strip().splitlines()
    out = []
    for ln in lines:
        ln = ln.strip()
        if out and ln and not SECTION.match(ln) and not ln.startswith(("*", "-", "•")) and not out[-1].endswith(":"):
            out[-1] += " " + ln
        else:
            out.append(ln)
    return "\n".join(out)


CHANGE = {"new": "New", "unchanged": "Unchanged", "worse": "Worse", "better": "Better", "resolved": "Resolved",
          "no change stated": "No change stated"}


def added_page(title, old, new, meta, revision, rd, reader_model, with_context):
    """rd: this case's entry of the reader JSON (experiments/formA_new_model_read.py)."""
    pdf = FPDF(unit="pt", format=(595.28, 841.89))
    pdf.add_font("A", "", cxr_paths.FONTS + "/arial.ttf")
    pdf.add_font("A", "B", cxr_paths.FONTS + "/arialbd.ttf")
    pdf.set_margins(28, 28, 28)
    pdf.set_auto_page_break(False)
    pdf.add_page()
    w = pdf.w - 56
    pdf.set_font("A", "B", 13)
    pdf.cell(w, 18, f"{title}: new model version (added page)", new_x="LMARGIN", new_y="NEXT")
    pdf.set_fill_color(255, 244, 214)
    pdf.set_font("A", "", 8.5)
    given = ("the same prior and current images as the previous page, plus this study's prior report and clinical "
             "indication from the case list") if with_context else \
        ("the same prior and current images as the previous page, with no prior report and no indication"
         + (" (not available for this case)" if "MIMIC" in title else ""))
    pdf.multi_cell(w, 11, (
        f"Added on 2026-12-20, after scoring. NOT part of the radiologist's scores on the previous page. "
        f"Model: trained MedGemma, Hugging Face revision {revision}. It was given {given}. "
        f"No radiologist has reviewed this report."), fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(6)
    col, gap, y0 = (w - 12) / 2, 12, pdf.get_y()
    for k, (head, text) in enumerate([("Old version: report on the scored page (as shown)", old),
                                      (f"New version report ({revision})", new)]):
        x = 28 + k * (col + gap)
        pdf.set_xy(x, y0)
        pdf.set_font("A", "B", 9.5)
        pdf.multi_cell(col, 12, head, new_x="LEFT", new_y="NEXT")
        pdf.set_font("A", "", 8.5)
        pdf.multi_cell(col, 10.5, text.replace("**", ""), new_x="LEFT", new_y="NEXT")
        if k == 0:
            y_left = pdf.get_y()
    pdf.set_y(max(y_left, pdf.get_y()) + 10)
    pdf.set_font("A", "B", 9.5)
    pdf.cell(w, 13, "MedGemma findings and MedGemma change (vs prior): old version vs new version",
             new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("A", "", 8.5)
    pdf.set_fill_color(235, 235, 235)
    conds = sorted(set(rd["old"]) | set(rd["new"]))
    with pdf.table(col_widths=(w * 0.29, w * 0.165, w * 0.29, w * 0.165), line_height=11, text_align="LEFT",
                   first_row_as_headings=True) as t:
        t.row(["MedGemma finding (old version)", "MedGemma change (vs prior), old",
               f"MedGemma finding (new {revision})", "MedGemma change (vs prior), new"])
        for c in conds:
            o, n = rd["old"].get(c), rd["new"].get(c)
            t.row([o["name"] if o else "- (not stated)", CHANGE.get(o["change"], o["change"]) if o else "",
                   n["name"] if n else "- (not stated)", CHANGE.get(n["change"], n["change"]) if n else ""])
        if not conds:
            t.row(["(none of the 13 study conditions stated)", "", "(none of the 13 study conditions stated)", ""])
    pdf.ln(3)
    pdf.set_font("A", "", 7.5)
    pdf.multi_cell(w, 9, (
        f"Both reports in this table were read by the same local reader ({reader_model}) with the study's "
        f"13-condition reading and change prompts. The scored page was read when the form was built, "
        f"so its rows can differ slightly from this table. A change counts only if "
        f"the reader's quote is found in the report; otherwise it is 'No change stated'."), new_x="LMARGIN",
        new_y="NEXT")
    pdf.multi_cell(w, 9, f"Images: current {meta['current']}; prior {meta['prior']}. "
                         f"Generation time {meta['seconds']} s. Greedy decoding, up to 512 new tokens.")
    # the same prior and current images the model was given (the scored page has the full-size versions)
    y, img_w = pdf.get_y() + 8, (w - 12) / 2
    room = pdf.h - 28 - y - 14
    if room > 120:
        from PIL import Image
        for k, (label, path) in enumerate([("Prior", meta["prior"]), ("Current", meta["current"])]):
            im = Image.open(path).convert("L")
            im.thumbnail((900, 900))
            ratio = im.height / im.width
            iw = min(img_w, room / ratio)
            x = 28 + k * (img_w + 12) + (img_w - iw) / 2
            pdf.set_xy(x, y)
            pdf.set_font("A", "B", 9)
            pdf.cell(iw, 12, label, align="C")
            buf = io.BytesIO()
            im.save(buf, "JPEG", quality=85)
            pdf.image(buf, x=x, y=y + 13, w=iw)
    return pdf.output()


def main():
    src, record, rep_dir, ctx_dir, reader_json, out, revision = sys.argv[1:8]
    out = Path(out)
    if out.exists():
        raise SystemExit(f"{out} already exists; not overwriting")
    reader = PdfReader(src)
    cases = json.loads(Path(record).read_text(encoding="utf-8"))
    rj = json.loads(Path(reader_json).read_text(encoding="utf-8"))
    rds = {c["case"]: c for c in rj["cases"]}
    assert len(cases) == len(reader.pages) == len(rds), (len(cases), len(reader.pages), len(rds))
    writer = PdfWriter(clone_from=reader)
    for k in range(len(cases), 0, -1):  # insert from the back so earlier page indexes stay valid
        text = reader.pages[k - 1].extract_text()
        title = text.splitlines()[0].split("(")[0].strip()
        assert title == f"Case {k} of {len(cases)}", title
        ctx = Path(ctx_dir) / f"case_{k:02d}.json"
        meta = json.loads((ctx if ctx.exists() else Path(rep_dir) / f"case_{k:02d}.json").read_text(encoding="utf-8"))
        old = scored_report(text)
        rd = rds[k]
        assert rd["old_report"] == old and rd["new_report"] == meta["report"], f"reader JSON does not match case {k}"
        data = added_page(text.splitlines()[0].strip(), old, meta["report"], meta, revision, rd, rj["reader"],
                          ctx.exists())
        writer.insert_page(PdfReader(io.BytesIO(bytes(data))).pages[0], index=k)
    with open(out, "wb") as f:
        writer.write(f)
    print(f"{len(cases)} pages added -> {out}")


if __name__ == "__main__":
    main()
