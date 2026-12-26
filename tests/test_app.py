import sys
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "src"))
pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest


def test_app_runs_end_to_end(monkeypatch):
    import explain, rank, trials
    t = {"id": "NCT1", "title": "Kidney study", "sex": "ALL", "min_age": "18 Years",
         "max_age": None, "criteria": "Inclusion Criteria:\n* Adult"}
    items = [{"type": "inclusion", "criterion": "Adult", "verdict": "met", "reason": "45"},
             {"type": "exclusion", "criterion": "Dialysis", "verdict": "unknown", "reason": "?"}]
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    monkeypatch.setattr(trials, "fetch", lambda *a, **k: [t])
    monkeypatch.setattr(rank, "load_model", lambda: SimpleNamespace(
        encode=lambda x, normalize_embeddings=True: __import__("numpy").ones(
            (1 if isinstance(x, str) else len(x),))[0] * __import__("numpy").ones(2)
        if isinstance(x, str) else __import__("numpy").ones((len(x), 2))))
    monkeypatch.setattr(explain, "make_client", lambda: object())
    monkeypatch.setattr(explain, "check", lambda *a, **k: items)
    monkeypatch.setattr(time, "sleep", lambda s: None)
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    assert not at.exception
    at.button[0].click().run()
    assert not at.exception, at.exception
    text = " ".join(m.value for m in at.markdown)
    assert "NEEDS MORE INFORMATION" in text and "Requirement met" in text
    assert not at.warning  # a failed check would show a warning card


def test_failed_check_shows_reason_and_retry(monkeypatch):
    import explain, rank, trials
    t = {"id": "NCT2", "title": "T", "sex": "ALL", "min_age": None, "max_age": None, "criteria": ""}
    def boom(*a, **k):
        raise Exception("429 RESOURCE_EXHAUSTED")
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    monkeypatch.setattr(trials, "fetch", lambda *a, **k: [t])
    monkeypatch.setattr(rank, "load_model", lambda: SimpleNamespace(
        encode=lambda x, normalize_embeddings=True: __import__("numpy").ones(2) if isinstance(x, str)
        else __import__("numpy").ones((len(x), 2))))
    monkeypatch.setattr(explain, "make_client", lambda: object())
    monkeypatch.setattr(explain, "check", boom)
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    at.button[0].click().run()
    assert any("rate limit" in w.value for w in at.warning)
    assert any(b.label == "Retry this trial" for b in at.button)
