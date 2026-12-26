# Phases
1. Fetch + age/sex filter + CLI. Done when tests pass and a live search lists trials.
2. Rank with a local embedding model (all-MiniLM-L6-v2).
3. Gemini criterion-by-criterion check (model gemini-3.8-flash), JSON output.
4. Streamlit UI.
5. Evaluate on 20 synthetic cases and write the README results.
