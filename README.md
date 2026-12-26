# Clinical Trial Matcher

Finds recruiting clinical trials for a patient profile and explains, criterion by criterion,
what the patient's details do and do not answer. Built to be cautious: missing information is never treated as eligible.

**Not medical advice. Use made-up details only; text you enter is sent to Google Gemini.**

## How it works
    profile -> ClinicalTrials.gov API v2 -> age/sex filter -> embedding rank (top 5) -> Gemini criterion check -> app

1. `src/trials.py` fetches recruiting trials. `src/filters.py` applies age and sex rules.
2. `src/rank.py` ranks by similarity to the history. Only inclusion text is embedded, because embeddings handle negation poorly.
3. `src/explain.py` asks Gemini for a verdict per criterion (met / not met / unknown / not applicable) with a quote from the patient text.
   Code then enforces the safety rules below. Models: `gemini-3.8-flash`, falling back to `gemini-3.5-flash-lite` when busy.
4. `app.py` shows one card per trial; unanswered criteria are collapsed as questions for the study team.

Safety rules enforced in code: a "met"/"not met" needs a quote from the patient text; an exclusion is cleared only by an
explicit negation or a contradicting number; the overall result is computed in code, not by the model.
<img width="1352" height="817" alt="image" src="https://github.com/user-attachments/assets/b0c04ab0-9a07-41c7-ae89-86f5279e8c63" />

## Run
    pip install -r requirements.txt
    pytest
    python src/main.py "type 2 diabetes" --age 45 --sex male --country India --history "HbA1c 8.5, on metformin, chronic kidney disease"

App (set your key once, e.g. `setx GEMINI_API_KEY "your_key"`, then open a new terminal; never commit it):

    streamlit run app.py

Planning files used to build it with AI: `PRD.md`, `Architecture.md`, `Rules.md`, `Phases.md`, `Design.md`, `Memory.md`.

## Evaluation (Phase 5)
    python eval/run_eval.py

### Results (16 Dec 2026, three runs)
20 hand-labelled synthetic cases (about 23 criteria). Every answer came from `gemini-3.5-flash-lite`
(`gemini-3.8-flash` was rate-limited on every call).

| Run | Criteria correct | Overall correct | Excluded shown as eligible | The mistake |
|---|---|---|---|---|
| 1 | 21 / 22 (1 case dropped) | 18 / 19 | 0 | "no insulin" read as "uses insulin" |
| 2 (after prompt fix) | 22 / 23 | 19 / 20 | 1 | "chemotherapy 1 year ago" read as outside a 5-year window |
| 3 (temperature 0) | 22 / 23 | 19 / 20 | 0 | silence about insulin read as "no insulin" |

Reading: about one firm wrong verdict per 20 cases, and it is a different case each run, so tuning the prompt
alone does not remove it. Limits: small synthetic set, labels written by the author, the prompt was adjusted
between runs, and only the lighter model was tested. Not a measure of clinical accuracy.

### Final results (17 Dec 2026)
Safety rules at the time of this run: an exclusion is cleared only by an explicit negation or a number where the criterion is
a threshold or time window; an inclusion with a duration is "met" only if the quote contains a time; every "met"/"not met"
needs a quote from the patient text.

| Set | Criteria correct | Overall correct | Firm wrong verdicts | Excluded shown as eligible |
|---|---|---|---|---|
| Original 20 cases (prompt was tuned on these) | 23 / 23 | 20 / 20 | 0 | 0 |
| Held-out 12 cases (written after tuning) | 11 / 12 | 11 / 12 | 0 | 0 |

The one held-out miss is a safe one: "can give informed consent" vs the exclusion "Unable to give informed consent"
returns "unknown" instead of "not met". This is the intended cost of the strict rule.

Two of the safety rules (the type 1 vs type 2 digit loophole, and the duration rule) were added after a real app run
exposed them, not after an evaluation case failed. This shows the evaluation set is too small to catch everything.

Limits:
- Only 35 criteria in 32 synthetic cases, labels written by the author, one run per set.
- 31 of 32 cases were answered by `gemini-3.5-flash-lite`; `gemini-3.8-flash` returned quota errors (429) on almost every call,
  so these numbers mostly describe the lighter model.
- No wrong firm verdicts in 35 criteria does not mean a zero error rate; the true rate could still be several percent.
- Not a measure of clinical accuracy. Real trial results have not been checked by a clinician.

Reproduce: `python eval/run_eval.py` and `python eval/run_eval.py --held-out`.

## Licence
MIT. See `LICENSE`.
