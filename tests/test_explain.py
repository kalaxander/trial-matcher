import sys
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from explain import check, overall


def item(kind, verdict):
    return {"type": kind, "verdict": verdict}


def test_overall():
    assert overall([]) == "needs more information"
    assert overall([item("exclusion", "met")]) == "likely not eligible"
    assert overall([item("inclusion", "not met")]) == "likely not eligible"
    assert overall([item("inclusion", "unknown")]) == "needs more information"
    assert overall([item("inclusion", "met"), item("exclusion", "not met")]) == "no conflicts found"


def test_bad_verdict_becomes_unknown():
    reply = SimpleNamespace(text='[{"type": "inclusion", "verdict": "yes"}]')
    client = SimpleNamespace(models=SimpleNamespace(generate_content=lambda **kw: reply))
    assert check({"criteria": "x"}, "y", client)[0]["verdict"] == "unknown"


def test_not_applicable_does_not_disqualify():
    items = [item("inclusion", "met"), item("inclusion", "not applicable")]
    assert overall(items) == "no conflicts found"


def test_falls_back_when_busy():
    from explain import MODELS, generate

    class Busy(Exception):
        code = 503

    def call(model, **kw):
        if model == MODELS[0]:
            raise Busy()
        return "ok"

    client = SimpleNamespace(models=SimpleNamespace(generate_content=call))
    assert generate(client, "p", sleep=lambda s: None) == "ok"


def test_verdict_needs_quote_from_patient_text():
    def run(evidence):
        text = '[{"type": "exclusion", "verdict": "not met", "evidence": "%s"}]' % evidence
        reply = SimpleNamespace(text=text)
        client = SimpleNamespace(models=SimpleNamespace(generate_content=lambda **kw: reply))
        return check({"criteria": "x"}, "Age 45, male. on metformin, no insulin", client)[0]["verdict"]

    assert run("no insulin") == "not met"
    assert run("on metformin") == "unknown"  # silence must not clear an exclusion
    assert run("only metformin") == "unknown"
    assert run("") == "unknown"


def test_exclusion_cleared_only_by_negation_or_number():
    from explain import rules_out
    assert rules_out({"evidence": "has never smoked", "criterion": "Current smoker"})
    assert rules_out({"evidence": "blood pressure 120/80", "criterion": "BP above 160/100"})
    assert not rules_out({"evidence": "HbA1c 9.0", "criterion": "Current use of insulin"})
    assert not rules_out({"evidence": "on metformin", "criterion": "Current use of insulin"})
    # "type 2" must not clear "type 1": both contain digits but the criterion is not a threshold
    assert not rules_out({"evidence": "type 2 diabetes", "criterion": "1. History of type 1 diabetes"})
    assert not rules_out({"evidence": "type 2 diabetes", "criterion": "Type 1 diabetes mellitus (T1D)"})


def test_duration_needs_a_time_in_the_quote():
    from explain import needs_duration
    c = "Diagnosed with type 2 diabetes at least 180 days before screening"
    assert needs_duration({"criterion": c, "evidence": "type 2 diabetes"})
    assert not needs_duration({"criterion": c, "evidence": "diagnosed 3 years ago"})
    assert not needs_duration({"criterion": "Age 18 years or above", "evidence": "Age 45"})


def test_blank_criterion_becomes_empty_string():
    reply = SimpleNamespace(text='[{"type": "inclusion", "verdict": "unknown"}]')
    client = SimpleNamespace(models=SimpleNamespace(generate_content=lambda **kw: reply))
    assert check({"criteria": "x"}, "y", client)[0]["criterion"] == ""


def test_quota_error_is_not_retried_on_same_model():
    from explain import MODELS, generate
    calls = []

    class Quota(Exception):
        code = 429

    def call(model, **kw):
        calls.append(model)
        if model == MODELS[0]:
            raise Quota("quota")
        return "ok"

    client = SimpleNamespace(models=SimpleNamespace(generate_content=call))
    assert generate(client, "p", sleep=lambda s: None) == "ok"
    assert calls == [MODELS[0], MODELS[1]]


def test_wait_uses_the_delay_google_asks_for():
    from explain import wait_time
    assert 30 <= wait_time("... 'retryDelay': '30s' ...", 0) <= 31
    assert 4 <= wait_time("503 busy", 0) <= 5 and 8 <= wait_time("503 busy", 1) <= 9
