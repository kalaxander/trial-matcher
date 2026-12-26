import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from filters import passes, to_years


def trial(sex="ALL", low="18 Years", high="65 Years"):
    return {"sex": sex, "min_age": low, "max_age": high}


def test_units():
    assert to_years("6 Months") == 0.5
    assert to_years(None) is None


def test_age():
    assert passes(trial(), 18, "male")
    assert passes(trial(), 65.5, "male")
    assert not passes(trial(), 17, "male")
    assert not passes(trial(), 66, "male")
    assert passes(trial(low=None, high=None), 90, "male")


def test_sex():
    assert not passes(trial(sex="FEMALE"), 30, "male")
    assert passes(trial(sex="FEMALE"), 30, "female")
