"""Regression tests for reference_sentence_audit.classify (run: .venv/Scripts/python.exe experiments/test_reference_sentence_audit.py
or with pytest)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reference_sentence_audit as RA  # noqa: E402

CASES = [
    # (condition, sentence, expected category, expected present sides or None, expected absent sides or None)
    # --- user-specified regressions (focal v2 pages 3, 4 and 9)
    ("pneumothorax", "There is no appreciable left pleural air or fluid collection.", "explicitly absent", None, {"left"}),
    ("pneumothorax", "A persisting left pneumothorax is suspected.", "possible/uncertain", None, None),
    ("pneumothorax", "A persisting left pneumothorax is nonetheless suspected.", "possible/uncertain", None, None),
    # --- equivalent patterns
    ("pleural effusion", "There is no appreciable left pleural air or fluid collection.", "explicitly absent", None,
     {"left"}),
    ("pneumothorax", "Suspected small right pneumothorax.", "possible/uncertain", None, None),
    ("pneumothorax", "We cannot exclude a small left apical pneumothorax.", "possible/uncertain", None, None),
    ("pneumothorax", "Lucency at the right apex may represent a small pneumothorax.", "possible/uncertain", None, None),
    ("pneumothorax", "No right pneumothorax; small left pneumothorax is again seen.", "explicitly present", {"left"},
     {"right"}),
    ("pneumothorax", "There is a tiny right apical pneumothorax and possible tiny loculated pneumothorax at the base "
                     "of the right lung.", "explicitly present", {"right"}, None),
    ("pneumothorax", "There is no pleural air.", "explicitly absent", None, None),
    # --- earlier tests (v2)
    ("pleural effusion", "There is no focal consolidation, effusion, or pneumothorax.", "explicitly absent", None, None),
    ("pleural effusion", "Otherwise, no significant change in bilateral pleural effusions.", "explicitly present", None,
     None),
    ("pleural effusion", "The lungs are hyperinflated but clear of consolidation or effusion.", "explicitly absent", None,
     None),
    ("pleural effusion", "Small left pleural effusion. No right effusion.", "explicitly present", {"left"}, {"right"}),
    ("pleural effusion", "Minimal blunting of the right costophrenic angle is again noted.", "possible/uncertain", None,
     None),
    ("atelectasis", "Right lower lobe volume loss.", "possible/uncertain", None, None),
    ("consolidation", "Left upper lobe opacity suggesting pneumonia.", "possible/uncertain", None, None),
    ("pneumothorax", "A lucency along the left mediastinum could represent medial pneumothorax.", "possible/uncertain",
     None, None),
    ("pneumothorax", "There is no pleural effusion or pneumothorax.", "explicitly absent", None, None),
    ("consolidation", "No new consolidation.", "possible/uncertain", None, None),
    ("pleural effusion", "Small pericardial effusion.", "not mentioned", None, None),
    ("atelectasis", "Linear left basilar opacity suggestive of atelectasis or scarring.", "possible/uncertain", None,
     None),
    ("pneumothorax", "Tiny right apical pneumothorax.", "explicitly present", {"right"}, None),
    ("pleural effusion", "Bilateral pleural effusions have resolved.", "explicitly absent", None, None),
    ("atelectasis", "Worsening opacification of the left hemithorax.", "not mentioned", None, None),
    ("pleural effusion", "No right pleural effusion.", "explicitly absent", None, {"right"}),
    ("consolidation", "No pneumothorax, but there is a right lower lobe consolidation.", "explicitly present", {"right"},
     None),
    ("pneumothorax", "There is no pneumothorax, effusion or consolidation.", "explicitly absent", None, None),
    ("pleural effusion", "There is no evidence of pneumonia or pleural effusion.", "explicitly absent", None, None),
    ("pneumothorax", "Small left pneumothorax cannot be excluded.", "possible/uncertain", None, None),
    ("pleural effusion", "No pleural effusions or pulmonary edema.", "explicitly absent", None, None),
    ("pleural effusion", "Left effusion is likely.", "possible/uncertain", None, None),
]


def test_cases():
    failures = []
    for cond, sent, cat, pres, absn in CASES:
        r = RA.classify(cond, sent)
        ok = r["category"] == cat
        if pres is not None:
            ok &= {s for s in r["present_sides"] if not s.startswith("possible")} == pres
        if absn is not None:
            ok &= r["absent_sides"] - {"unspecified"} == absn
        if not ok:
            failures.append(f"{cond} | {sent} -> {r['category']} present={r['present_sides']} absent={r['absent_sides']}")
    assert not failures, "\n".join(failures)


if __name__ == "__main__":
    try:
        test_cases()
        print(f"all {len(CASES)} cases passed ({RA.RULES_VERSION})")
    except AssertionError as e:
        print("FAILED:\n" + str(e))
        sys.exit(1)
