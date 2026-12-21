"""Rule-based report reader (rules frozen 2026-12-20 after one development pass; see rule_reader_eval.py): which of the 13 study conditions a chest X-ray report states, with no language model.

Exploratory alternative to the LLM report reader (comparison_edv_pdf.ground_truth_locations with the local Qwen reader). It
follows the same definitions given to the LLM reader:
- synonyms and descriptions count ("atelectatic changes" = atelectasis, "heart is enlarged" = cardiomegaly);
- negated ("no pneumothorax"), resolved, or prior-only conditions are not present;
- vascular congestion is not pulmonary edema; scarring is not atelectasis;
  subcutaneous emphysema is not emphysema (amendment A1 of the E4 protocol);
- hedged wording (may, possible, could, suggest, likely, ...) gives "possible".
Output per condition, as the LLM reader's: score 1.0 (stated), 0.5 (possible) or 0.0 (not stated), plus the sentence
that triggered it as evidence. Negation and hedging are judged within the clause of the mention (NegEx-style).

    from rule_reader import read_report
    read_report("Small left pleural effusion. No pneumothorax.")
"""
import re

CONDITIONS = ["cardiomegaly", "pleural effusion", "pneumothorax", "consolidation", "pulmonary edema", "atelectasis",
              "pneumonia", "infiltration", "emphysema", "nodule", "mass", "fibrosis", "pleural thickening"]

# Positive mentions (regex, case-insensitive)
TERMS = {
    "cardiomegaly": [r"cardiomegaly", r"cardiac enlargement", r"enlarged (?:heart|cardiac silhouette|cardiac size)",
                     r"(?:heart|cardiac silhouette|cardiac size|heart size)(?: \w+){0,3} (?:is|are|appears|remains)"
                     r"(?: \w+){0,2} enlarged", r"enlargement of the (?:heart|cardiac silhouette)"],
    "pleural effusion": [r"(?<!pericardial )effusions?", r"layering fluid", r"pleural fluid", r"hydrothorax"],
    "pneumothorax": [r"pneumothora(?:x|ces)", r"hydropneumothorax"],
    "consolidation": [r"consolidat\w*", r"airspace (?:disease|opacit\w+|process)"],
    "pulmonary edema": [r"(?<!soft tissue )(?<!subcutaneous )(?<!soft-tissue )edema", r"oedema"],
    "atelectasis": [r"atelecta\w+", r"volume loss", r"(?:lobe|lung|lobar|segmental) collapse", r"collaps(?:e|ed) (?:of the )?(?:\w+ )?"
                    r"(?:lobe|lung)"],
    "pneumonia": [r"pneumonia", r"pneumonitis"],
    "infiltration": [r"infiltrat\w*"],
    "emphysema": [r"(?<!subcutaneous )(?<!soft tissue )(?<!soft-tissue )(?<!interstitial )emphysema\w*"],
    "nodule": [r"nodul\w*"],
    "mass": [r"(?<!body )masse?s?\b(?! effect)", r"mass-?like"],
    "fibrosis": [r"fibros\w+", r"fibrotic"],
    "pleural thickening": [r"pleural thickening", r"thicken\w* (?:of the )?pleura\w*", r"pleural plaques?"],
}
TERM_RX = {c: re.compile(r"\b(?:" + "|".join(t) + r")", re.I) for c, t in TERMS.items()}

# Negation before the mention (within its clause) and after it
PRE_NEG = re.compile(r"\b(?:no|not|without|negative for|free of|absence of|absent|resolution of|resolved|clear of|"
                     r"rule out|ruled out|nor|neither)\b", re.I)
POST_NEG = re.compile(r"^[^.;]{0,40}?\b(?:is|are|has|have)? ?(?:not (?:seen|identified|present|visualized|evident|"
                      r"appreciated|demonstrated)|absent|(?:has |have )?resolved|no longer (?:seen|present|visible))\b",
                      re.I)
HEDGE = re.compile(r"\b(?:possible|possibly|may|might|could|likely|probabl[ey]|suggest\w*|suspicious|suspected|"
                   r"concerning|question\w*|cannot be excluded|can ?not be (?:excluded|ruled out)|cannot exclude|"
                   r"versus|vs\.?|differential|equivocal|uncertain|consider|presumed|consistent with|compatible with)\b",
                   re.I)
# Words that end a negation's reach inside a sentence
CLAUSE_BREAK = re.compile(r"\b(?:but|however|although|though|except|with the exception of|whereas|while)\b|[;:]",
                          re.I)
# A "Prior chest X-ray:" section that starts a line or bullet (not a header such as "Comparison of current chest
# X-ray to prior chest X-ray:"); it runs until the next section label. Fix of 2026-12-20, found on the test set (the
# frozen first version removed everything after such headers); results after this fix are test-informed.
PRIOR_BLOCK = re.compile(r"(?:^|\n)[ \t]*(?:[*-][ \t]*)?\*{0,2}prior (?:chest x-rays?|study|radiograph|image|exam\w*)"
                         r"[^:\n]{0,30}:\*{0,2}(.*?)(?=\n[ \t]*(?:[*-][ \t]*)?\*{0,2}(?:current|interval|impression|"
                         r"findings|comparison)\b|\Z)", re.I | re.S)
# Mentions that describe only the prior study ("the previously seen effusion", "on the prior study there was ...")
PRIOR_ONLY = re.compile(r"\b(?:previously (?:seen|noted|described|demonstrated)|on the prior|in the prior|"
                        r"prior study (?:showed|demonstrated))\b", re.I)


def _sentences(text):
    text = PRIOR_BLOCK.sub(" ", text)           # drop "Prior chest X-ray: ..." blocks (prior-only content)
    text = re.sub(r"\*\*|\*|#", " ", text)
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if s.strip()]


def _clause(sentence, start, end):
    """The part of the sentence around a mention, bounded by clause breaks."""
    left = sentence[:start]
    breaks = list(CLAUSE_BREAK.finditer(left))
    lo = breaks[-1].end() if breaks else 0
    right = sentence[end:]
    nxt = CLAUSE_BREAK.search(right)
    hi = end + (nxt.start() if nxt else len(right))
    return sentence[lo:start], sentence[end:hi]


def _judge(sentence, m):
    before, after = _clause(sentence, m.start(), m.end())
    if PRE_NEG.search(before) or POST_NEG.search(after):
        return 0.0
    if PRIOR_ONLY.search(before):
        return 0.0
    return 0.5 if HEDGE.search(before) or HEDGE.search(after[:60]) else 1.0


def read_report(text):
    """{condition: {"score": 1.0 | 0.5 | 0.0, "evidence": sentence}} for the 13 conditions."""
    out = {c: {"score": 0.0, "evidence": ""} for c in CONDITIONS}
    for s in _sentences(text):
        for c, rx in TERM_RX.items():
            for m in rx.finditer(s):
                if c == "pleural effusion" and re.search(r"pericardial", s[max(0, m.start() - 15):m.start()], re.I):
                    continue
                score = _judge(s, m)
                if score > out[c]["score"]:
                    out[c] = {"score": score, "evidence": s}
    return out
