import os
import re

MODEL = "all-MiniLM-L6-v2"


def chunks(trial):
    """Title plus inclusion lines. Exclusions are left out: similarity ignores negation."""
    inclusion = re.split(r"exclusion criteria", trial["criteria"], flags=re.I)[0]
    lines = [l.strip(" *-\t") for l in inclusion.splitlines()]
    return [trial["title"]] + [l for l in lines
                               if l and not l.lower().startswith("inclusion criteria")]


def load_model():
    os.environ["USE_TF"] = "0"  # PyTorch only; avoids a Keras 3 import error
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(MODEL)


def rank(trials, history, model, top=5):
    """Score each trial by its three best-matching chunks."""
    if not trials:
        return []
    query = model.encode(history, normalize_embeddings=True)
    scored = []
    for t in trials:
        sims = model.encode(chunks(t), normalize_embeddings=True) @ query
        best = sorted(sims, reverse=True)[:3]
        scored.append((float(sum(best) / len(best)), t))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return scored[:top]
