import json
import random
import re
import time

MODELS = ("gemini-3.8-flash", "gemini-3.5-flash-lite")  # second is the fallback
RETRY = (429, 500, 503, 504)
LAST_MODEL = None  # which model answered the most recent call
VERDICTS = ("met", "not met", "unknown", "not applicable")

PROMPT = """Check a patient against each eligibility criterion of a clinical trial.
Return a JSON list of objects with keys:
"type": "inclusion" or "exclusion"
"criterion": the criterion text, copied from the trial
"verdict": "met" (the statement is true of the patient), "not met" (it is false), "unknown", or "not applicable"
(the criterion is about a different group, e.g. a pregnancy test for a male patient)
"reason": one plain-English sentence
"evidence": for "met" or "not met", the exact words copied from the PATIENT text that prove it; otherwise ""
Use "not met" only when the patient text clearly contradicts the criterion.
Something not mentioned is "unknown", never "not met" (e.g. "on metformin" does not mean "only metformin").
"met" and "not met" describe the criterion statement itself, not whether the patient may join.
Example: exclusion "Current use of insulin": patient "no insulin" -> "not met"; patient "uses insulin" -> "met".
If a criterion has several parts and any part is unknown, answer "unknown". Do not guess.

PATIENT: {patient}

CRITERIA:
{criteria}
"""


NEGATION = re.compile(r"\b(no|not|never|without|none|denies|denied|negative|absent)\b|n't", re.I)


COMPARE = re.compile(r"[<>≤≥]|\b(at least|at most|above|below|over|under|within|more than|less than|between|greater|exceed\w*)\b", re.I)


def rules_out(item):
    """True if an exclusion may be cleared: the quote negates it, or gives a number
    where the criterion itself is numeric."""
    proof = str(item.get("evidence") or "")
    if NEGATION.search(proof):
        return True
    crit = re.sub(r"^\s*\d+[.)]\s*", "", str(item.get("criterion", "")))  # drop list numbering
    # a number clears an exclusion only when the criterion is itself a threshold or window
    return bool(re.search(r"\d", proof) and re.search(r"\d", crit) and COMPARE.search(crit))


DURATION = re.compile(r"\d+\s*(day|week|month|year)s?\b", re.I)
AGE_WORDS = re.compile(r"\b(age|aged|old|older|younger)\b", re.I)
TIME_WORD = re.compile(r"\b(day|week|month|year)s?\b|\bago\b|\bsince\b|\b(19|20)\d\d\b", re.I)


def needs_duration(item):
    """A requirement with a duration (e.g. 'for at least 180 days') cannot be met by a quote with no time in it."""
    crit = str(item.get("criterion", ""))
    return bool(DURATION.search(crit) and not AGE_WORDS.search(crit)
                and not TIME_WORD.search(str(item.get("evidence") or "")))


def make_client():
    from google import genai
    return genai.Client(http_options={"timeout": 120_000})  # ms; reads GEMINI_API_KEY


def wait_time(error, attempt):
    """Use the delay Google asks for if it gives one, else exponential backoff with jitter."""
    asked = re.search(r"retry\w*delay\D{0,10}(\d+(?:\.\d+)?)s", str(error), re.I)
    base = float(asked.group(1)) if asked else 4 * 2 ** attempt
    return min(base, 90) + random.uniform(0, 1)


def generate(client, prompt, passes=2, sleep=time.sleep):
    """Server errors (5xx): back off and retry. Quota errors (429): retrying the same model
    only uses more quota, so move to the next model and wait once between passes."""
    global LAST_MODEL
    for p in range(passes):
        waits = []
        for model in MODELS:
            for attempt in range(2):
                try:
                    reply = client.models.generate_content(
                        model=model, contents=prompt,
                        config={"response_mime_type": "application/json", "temperature": 0})
                    LAST_MODEL = model
                    print(f"  (answered by {model})")
                    return reply
                except Exception as e:
                    if getattr(e, "code", None) not in RETRY:
                        raise
                    last = e
                    print(f"  {model} returned {e.code}", flush=True)
                    if e.code == 429:
                        waits.append(wait_time(e, p))
                        break
                    sleep(wait_time(e, attempt))
        if p < passes - 1:
            sleep(max(waits or [wait_time(last, p)]))
    raise last


def check(trial, patient, client):
    reply = generate(client, PROMPT.format(patient=patient, criteria=trial["criteria"]))
    items = json.loads(reply.text)
    blank = 0
    for item in items:
        item["criterion"] = str(item.get("criterion") or "").strip()
        blank += not item["criterion"]
        if item.get("verdict") not in VERDICTS:
            item["verdict"] = "unknown"
        if item["verdict"] in ("met", "not met"):
            proof = str(item.get("evidence") or "").strip().lower()
            if not proof or proof not in patient.lower():  # no quote from the patient text
                item["verdict"] = "unknown"
                item["reason"] = "Not confirmed by the patient text. " + str(item.get("reason", ""))
            elif item.get("type") == "exclusion" and item["verdict"] == "not met" and not rules_out(item):
                item["verdict"] = "unknown"
                item["reason"] = "Not cleared: the patient text does not explicitly rule this out. " + str(item.get("reason", ""))
            elif item.get("type") == "inclusion" and item["verdict"] == "met" and needs_duration(item):
                item["verdict"] = "unknown"
                item["reason"] = "Duration not confirmed by the patient text. " + str(item.get("reason", ""))
    if blank:
        print(f"  note: {blank} criteria came back without text")
    return items


def overall(items):
    """Decided in code, not by the model."""
    if not items:
        return "needs more information"
    for i in items:
        bad = "met" if i.get("type") == "exclusion" else "not met"
        if i.get("type") in ("inclusion", "exclusion") and i["verdict"] == bad:
            return "likely not eligible"
    if any(i["verdict"] == "unknown" or i.get("type") not in ("inclusion", "exclusion")
           for i in items):
        return "needs more information"
    return "no conflicts found"
