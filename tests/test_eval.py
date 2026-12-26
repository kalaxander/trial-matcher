import sys
from pathlib import Path
root = Path(__file__).parents[1]
sys.path.insert(0, str(root / "src"))
sys.path.insert(0, str(root / "eval"))
from cases import CASES, HELD_OUT
from run_eval import score, summarize


def test_cases_are_well_formed():
    assert len(CASES) == 20 and len(HELD_OUT) == 12
    for name, age, sex, cond, hist, criteria, expected in CASES + HELD_OUT:
        assert expected and all(sub in criteria for sub, _, _ in expected), name


def test_score_and_summary():
    items = [{"criterion": "BMI of 27 or higher", "verdict": "met"}]
    rows = score(items, [("BMI", "inclusion", "unknown"), ("zzz", "exclusion", "unknown")])
    assert rows[0][3] == "met" and rows[1][3] == "missing"
    s = summarize([{"rows": rows, "want_overall": "likely not eligible",
                    "got_overall": "no conflicts found"}])
    assert s["unsafe_firm_wrong"] == 1 and s["excluded_shown_eligible"] == 1
