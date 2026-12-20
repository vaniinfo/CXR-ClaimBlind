"""Reference verification table for a built manuscript: one row per reference, with the citing locations, the first
citing sentence, the DOI / identifier / URL in the reference string, and the verification status recorded in the
reference audit files (results/reference_audit_G*_20261207.md). Read-only; writes a new time-stamped report.

    .venv/Scripts/python -I experiments/reference_verification_table.py logs/manuscript_v15_<time>.docx
"""
import re
import sys
import time
from pathlib import Path

import docx

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
OUT = RES / f"reference_verification_table_{time.strftime('%Y%m%d-%H%M%S')}.md"
ALIAS = {"Jin 2026": "Verification Mirage", "Roy 2026": "Deference", "Wolf 2025": "Other Left", "Dhuliawala 2023": "CoVe",
         "CheXagent-2": "CheXagent-2-3b", "Diagnostic LR": "Diagnostic LR"}
# keys verified outside the agent files (this session): Crossref record checked directly
EXTRA = {"Newcombe 1998": "verified (Crossref: Stat Med 17(8):873-890)",
         "RAD-DINO": "verified (G1a, suggested encoder reference)",
         "Fagerland 2015": "verified (G4, optional key)",
         "Dalla Serra 2023": "verified (G3)"}


def statuses():
    st = {}
    for f in sorted(RES.glob("reference_audit_G*_20261207.md")):
        for ln in f.read_text(encoding="utf-8").splitlines():
            m = re.match(r"^\| ([^|]+?) \| ([^|]+?) \|", ln)
            if not m or m.group(1) in ("Key", "key", "---"):
                continue
            k = re.sub(r"\s*\(.*\)$", "", m.group(1).strip())
            k = ALIAS.get(k, k)
            s = m.group(2).strip()
            if re.search(r"verified|corrected|resolved|unresolved", s, re.I) and k not in st:
                st[k] = f"{s} ({f.stem.split('_')[2]})"
            elif re.search(r"\| *(Verified|Corrected)", ln) and k not in st:
                st[k] = re.search(r"\| *((?:Verified|Corrected)[^|]*)\|", ln).group(1).strip() + f" ({f.stem.split('_')[2]})"
    st.update({k: v for k, v in EXTRA.items() if k not in st})
    return st


def main(path):
    D = docx.Document(path)
    paras = [p for p in D.paragraphs]
    refs, sec, body = {}, "Front", []
    for p in paras:
        t = p.text
        if p.style.name.startswith("Heading"):
            sec = t.split()[0].rstrip(".") if t[:1].isdigit() or (t[:1] == "S" and t[1:2].isdigit()) else t.strip()
            continue
        m = re.match(r"^\[([^\]]+)\]\s+(.*)", t)
        if m and sec.startswith("S11"):
            refs[m.group(1)] = m.group(2)
            continue
        body.append((sec, t))
    for tb in D.tables:
        for r in tb.rows:
            for c in r.cells:
                body.append(("Table", c.text))
    st = statuses()
    L = [f"# Reference verification table: {Path(path).name} ({time.strftime('%Y-%m-%d %H:%M')})", "",
         "Status from the reference audit files (`results/reference_audit_G1a/G2/G3/G4_20261207.md`): each publication was "
         "checked against arXiv, the publisher or proceedings page, Crossref or PubMed, and each citing sentence against "
         "the paper's full text where it was accessible. 'Corrected' means the reference string and/or the citing "
         "sentence was changed in revision 15 as the audit recommended.", "",
         f"References: {len(refs)}.", "",
         "| Key | Identifier (DOI / arXiv / URL) | Cited in | Claim (first citing sentence, abridged) | Status |",
         "|---|---|---|---|---|"]
    uncited = []
    for k, ref in refs.items():
        ids = re.findall(r"doi:\S+|arXiv:\S+|https?://\S+", ref)
        locs, claim = [], ""
        for s, t in body:
            if re.search(r"\[[^\]]*" + re.escape(k) + r"[^\]]*\]", t):
                if s not in locs:
                    locs.append(s)
                if not claim:
                    for sent in re.split(r"(?<=[.;])\s+", t):
                        if k in sent:
                            claim = sent[:160].replace("|", "/")
                            break
        if not locs:
            uncited.append(k)
        L.append(f"| {k} | {'; '.join(i.rstrip('.,') for i in ids[:2]) or '–'} | {', '.join(locs) or '**not cited**'} | "
                 f"{claim or '–'} | {st.get(k, '**no audit record**')} |")
    L += ["", f"References not cited in the text: {', '.join(uncited) or 'none'}.",
          f"References without an audit record: {', '.join(k for k in refs if k not in st) or 'none'}.", ""]
    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(OUT, len(refs), "refs;", "uncited:", uncited, "; no record:", [k for k in refs if k not in st])


if __name__ == "__main__":
    main(sys.argv[1])
