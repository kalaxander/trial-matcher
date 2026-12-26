# Architecture
Flow: profile -> API fetch -> hard filter -> embedding rank -> Gemini check (top 5) -> UI

Stack: Python 3.10+, requests, sentence-transformers, google-genai, Streamlit, pytest.

    src/trials.py   API fetch and parsing        (Phase 1)
    src/filters.py  age/sex rules                (Phase 1)
    src/main.py     command line entry           (Phase 1)
    src/rank.py     embedding similarity         (Phase 2)
    src/explain.py  Gemini eligibility reasoning (Phase 3)
    app.py          Streamlit UI                 (Phase 4)
    tests/

Why: embeddings handle negation poorly ("no prior chemotherapy"), so they only rank. Gemini judges eligibility.
