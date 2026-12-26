import argparse
import time
import requests
from explain import check, make_client, overall
from filters import passes
from rank import load_model, rank
from trials import fetch


def main():
    ap = argparse.ArgumentParser(description="Find recruiting trials")
    ap.add_argument("condition")
    ap.add_argument("--age", type=float, required=True)
    ap.add_argument("--sex", choices=["male", "female"], required=True)
    ap.add_argument("--country")
    ap.add_argument("--history", help="short, made-up medical history")
    ap.add_argument("--explain", action="store_true", help="check criteria with Gemini")
    a = ap.parse_args()
    if a.explain and not a.history:
        ap.error("--explain needs --history")
    try:
        trials = fetch(a.condition, a.country, limit=50)
    except requests.RequestException as e:
        raise SystemExit(f"Could not reach ClinicalTrials.gov: {e}")
    matches = [t for t in trials if passes(t, a.age, a.sex)]
    print(f"{len(matches)} of {len(trials)} fetched trials pass age/sex filters\n")
    if a.history:
        print("Top 5 by similarity to the history (not an eligibility check):\n")
        matches = [t for _, t in rank(matches, a.history, load_model())]
    client = make_client() if a.explain else None
    for n, t in enumerate(matches):
        if a.explain and n:
            time.sleep(10)  # stay under the free-tier rate limit
        print(f"{t['id']}  {t['title']}\n  https://clinicaltrials.gov/study/{t['id']}")
        if a.explain:
            patient = (f"Age {a.age:g}, {a.sex}, {a.country or 'country not given'}. "
                       f"Condition: {a.condition}. {a.history}")
            print("  Checking with Gemini (can take a minute)...", flush=True)
            try:
                items = check(t, patient, client)
            except Exception as e:  # network, quota or bad JSON: report and continue
                print(f"  Could not check this trial: {e}\n")
                continue
            print(f"  RESULT: {overall(items).upper()}")
            for i in items:
                print(f"  [{i['verdict']}] ({i.get('type')}) {i.get('criterion')}\n      {i.get('reason')}")
            print()
    print("\nNot medical advice. Confirm with the study team.")


if __name__ == "__main__":
    main()
