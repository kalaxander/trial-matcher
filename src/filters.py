UNITS = {"year": 1, "month": 1 / 12, "week": 1 / 52, "day": 1 / 365}


def to_years(text):
    """'18 Years' -> 18.0. Returns None if missing or unreadable."""
    try:
        number, unit = text.split()
        return int(number) * UNITS[unit.lower().rstrip("s")]
    except (AttributeError, ValueError, KeyError):
        return None


def passes(trial, age, sex):
    low, high = to_years(trial["min_age"]), to_years(trial["max_age"])
    if low is not None and age < low:
        return False
    # "65 Years" includes someone aged 65.9
    if high is not None and int(age) > high:
        return False
    return trial["sex"] in ("ALL", sex.upper())
