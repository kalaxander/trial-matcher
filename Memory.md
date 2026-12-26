# Memory (update after every session)
## Status
Phase 1 done: tests and live search verified on the user's PC.
Phase 2 done: verified on the user's PC.
Phase 3 runs on the real Gemini API (4 of 5 trials returned, 5th hung).
Fixed: male patients failed female-only criteria; added 'not applicable' and a 120 s timeout.
Phase 3 verified on real runs (all 5 trials). Fixed: model said 'not met' when the history was merely silent; verdicts now need a quote from the patient text.
Added 10 s pause between trials and longer retry waits for 429s. NCT07754461 still needs a clean rerun.
Got 503/504 from gemini-3.8-flash; added retry and fallback to gemini-3.5-flash-lite.
Phase 4 done: Streamlit app.py (sidebar form, cards, collapsed unknowns). Headless test passes; not yet opened in a real browser.
Phase 4 verified in browser by the user (cards, collapsed unknowns work).
Strict guard evaluated: original 23/23, 20/20; held-out 10/11 (one safe miss, consent wording). 0 firm wrong, 0 excluded shown eligible. Models: 26/31 lite, 5/31 3.8-flash. README updated. PROJECT COMPLETE for v1.
Phase 5 first run: 21/22 criteria correct, 18/19 overall, 0 excluded shown eligible, but 1 case dropped (503) and ~17/19 answered by the lite fallback (429s on 3.8-flash). Only failure: 'no insulin' read as 'met' (negation). Prompt now has a negation example; runner retries, waits 20 s, records model per case. Rerun done: 22/23 criteria, 19/20 overall, but 1 excluded patient shown eligible ('chemotherapy 1 year ago' vs 'prior chemo within 5 years' read as not met). All 20 answered by 3.5-flash-lite (3.8-flash 429 every call). Temperature set to 0; README results written. Run 3: 22/23, 19/20, 0 excluded shown eligible; failure = silence about insulin read as 'not met'. Three runs, three different single failures: prompt tuning is whack-a-mole.
## Decisions
- Chose STRICT guard: an exclusion is 'not met' only with explicit negation or contradicting number (code, in explain.py). Reason: a false all-clear is worse than a longer questions list.
- Project: Clinical Trial Matcher.
- LLM: Gemini (user has a Gemini key).
- Unparseable or missing age limits do not exclude a trial.
## Next
Optional: show the answering model in the app, add more held-out cases, rerun when 3.8-flash quota is free.
Open question: does 'has type 2 diabetes' mean the type 1 exclusion is 'not met', or 'unknown'?

Found via app output: strict rule leaked on 'type 2' vs 'type 1' (digits in both). Fixed: list numbers stripped; a number clears an exclusion only if the criterion has a threshold/window word. Added held-out case; eval not rerun since.
App now shows the answering model per card. README rewritten and .gitignore added for GitHub. License not chosen (user's call).

App fixes from user's screenshot: blank 'Ask the study team' bullets (falls back to reason), friendly error + Retry button, duration guard (inclusion 'met' on a duration needs a time in the quote). Cause of blank criteria not confirmed. Evals not rerun.

Retry logic changed: 429 goes straight to the other model (retrying same model wastes quota), wait honours Google's retryDelay, 5xx backs off exponentially with jitter. Rejected batching trials into one prompt. Not tested against live API.

FINAL eval (17 Dec 2026): original 23/23, 20/20; held-out 11/12, 11/12; 0 firm wrong, 0 excluded shown eligible. 31/32 cases answered by lite (3.8-flash 429). README updated. v1 ready to publish; user chooses licence.
Memory: LICENSE (MIT, 'Akshat') and CI workflow added; verified in clean venv.
