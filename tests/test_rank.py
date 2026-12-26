import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
import numpy as np
from rank import chunks, rank


class FakeModel:
    def encode(self, text, normalize_embeddings=True):
        def vec(s):
            return np.array([1.0, 0.0] if "kidney" in s.lower() else [0.0, 1.0])
        return vec(text) if isinstance(text, str) else np.array([vec(s) for s in text])


def trial(title, criteria=""):
    return {"title": title, "criteria": criteria}


def test_exclusions_not_embedded():
    t = trial("A", "Inclusion Criteria:\n* Adult\nExclusion Criteria:\n* Kidney disease")
    assert chunks(t) == ["A", "Adult"]


def test_order():
    result = rank([trial("Teeth"), trial("Kidney study")], "kidney disease", FakeModel())
    assert result[0][1]["title"] == "Kidney study"
