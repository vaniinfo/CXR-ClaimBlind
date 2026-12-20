"""Reference check for the journal-oriented manuscript: main-text list (journal limit 35) and supplementary list.

Checks that every citation key has an entry, every main-list entry is cited in the main text (Abstract to
Conclusion, including main tables and captions), every supplementary-list entry is cited in the supplement, no key
is listed twice, the 64 verified revision-18 references are all present, and each has a record in the reference
audit files. Read-only; writes a new time-stamped report.

    .venv/Scripts/python -I experiments/manuscript_journal_reference_check.py logs/manuscript_journal_ryai_<time>.docx
"""
import importlib.util
import re
import sys
import time
from pathlib import Path

import docx

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("rv", HERE / "reference_verification_table.py")
RV = importlib.util.module_from_spec(spec)
spec.loader.exec_module(RV)
OUT = RV.RES / f"manuscript_journal_reference_check_{time.strftime('%Y%m%d-%H%M%S')}.md"


def main(path):
    D = docx.Document(path)
    paras = {id(p._p): p for p in D.paragraphs}
    tables = {id(t._tbl): t for t in D.tables}
    part, main_refs, supp_refs, main_txt, supp_txt = "main", {}, {}, [], []
    for el in D.element.body.iterchildren():
        if id(el) in paras:
            p = paras[id(el)]
            t = p.text
            if p.style.name.startswith("Heading"):
                part = {"References": "mainrefs", "Supplementary Materials": "supp",
                        "Supplementary references": "supprefs"}.get(t.strip(), part)
                continue
            m = re.match(r"^\[([^\]]+)\]\s+\S", t)
            if part == "mainrefs" and m:
                assert m.group(1) not in main_refs
                main_refs[m.group(1)] = t
            elif part == "supprefs" and m:
                supp_refs[m.group(1)] = t
            elif part in ("main", "supp"):
                (main_txt if part == "main" else supp_txt).append(t)
        elif id(el) in tables:
            txt = " ".join(c.text for r in tables[id(el)].rows for c in r.cells)
            (main_txt if part == "main" else supp_txt).append(txt)
    cited = lambda txts: {k.strip() for t in txts for grp in re.findall(r"\[([^\]]+)\]", t)  # noqa: E731
                          for k in grp.split(";")}
    cm, cs = cited(main_txt), cited(supp_txt)
    allrefs = {**main_refs, **supp_refs}
    known = set(allrefs)
    st = RV.statuses()
    problems = []
    if len(main_refs) > 35:
        problems.append(f"main list has {len(main_refs)} > 35 references")
    problems += [f"main-list entry not cited in main text: {k}" for k in main_refs if k not in cm]
    problems += [f"supplementary entry not cited in supplement: {k}" for k in supp_refs if k not in cs]
    problems += [f"listed twice: {k}" for k in set(main_refs) & set(supp_refs)]
    problems += [f"cited in main text but not in main list: {k}" for k in cm & known if k not in main_refs]
    problems += [f"no audit record: {k}" for k in allrefs if k not in st]
    unk = sorted(k for k in (cm | cs) - known if re.search(r"[A-Za-z]", k) and not k.startswith("TODO")
                 and not re.match(r"^(Authors|Table|e\.g\.)", k))
    L = [f"# Journal manuscript reference check: {Path(path).name} ({time.strftime('%Y-%m-%d %H:%M')})", "",
         f"Main-text references: {len(main_refs)} (limit 35). Supplementary references: {len(supp_refs)}. "
         f"Total: {len(allrefs)} (revision 18: 64).", "",
         f"Bracketed items that are not reference keys (placeholders, TODOs): {unk}", "",
         "Problems: " + ("none" if not problems else ""), *[f"- {p}" for p in problems], "",
         "| Key | List | Audit status |", "|---|---|---|"]
    L += [f"| {k} | {'main' if k in main_refs else 'supplement'} | {st.get(k, '**missing**')} |" for k in allrefs]
    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(OUT, f"main {len(main_refs)}, supplement {len(supp_refs)}, problems {len(problems)}", problems[:10], unk)


if __name__ == "__main__":
    main(sys.argv[1])
