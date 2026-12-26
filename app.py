import os
import sys
import time
from pathlib import Path

import requests
import streamlit as st

sys.path.insert(0, str(Path(__file__).parent / "src"))
import explain as gemini  # not 'explain': run() has a parameter of that name
from explain import check, make_client, overall
from filters import passes
from rank import load_model, rank
from trials import fetch

RESULT_COLOR = {"likely not eligible": "red", "needs more information": "orange",
                "no conflicts found": "green"}


def clean(text, limit=220):
    text = " ".join(str(text).split())
    for ch in "*_`[]$":
        text = text.replace(ch, " ")
    return text if len(text) <= limit else text[:limit].rstrip() + "..."


def label(item):
    """Wording that makes exclusion criteria readable."""
    v, kind = item["verdict"], item.get("type")
    if kind == "exclusion":
        return ("Exclusion applies", "red") if v == "met" else ("Exclusion does not apply", "green")
    return ("Requirement met", "green") if v == "met" else ("Requirement not met", "red")


@st.cache_resource
def get_model():
    return load_model()


def run(condition, age, sex, country, history, explain):
    trials = fetch(condition, country or None, limit=50)
    matches = [t for t in trials if passes(t, age, sex)]
    ranked = rank(matches, history, get_model()) if history else [(0, t) for t in matches[:5]]
    patient = f"Age {age:g}, {sex}, {country or 'country not given'}. Condition: {condition}. {history}"
    client = make_client() if explain else None
    results, bar = [], st.progress(0.0, text="Starting...")
    for n, (_, trial) in enumerate(ranked):
        entry = {"trial": trial, "items": None, "error": None}
        if explain:
            bar.progress(n / len(ranked), text=f"Checking trial {n + 1} of {len(ranked)} with Gemini...")
            if n:
                time.sleep(10)  # stay under the free-tier rate limit
            try:
                entry["items"] = check(trial, patient, client)
                entry["model"] = gemini.LAST_MODEL
            except Exception as e:
                entry["error"] = str(e)
        results.append(entry)
    bar.empty()
    return {"fetched": len(trials), "passed": len(matches), "results": results,
            "patient": patient if explain else None}


def friendly(err):
    if "429" in err:
        return "Google's free-tier rate limit was reached."
    if "503" in err or "504" in err:
        return "Google's servers are busy."
    return "Something went wrong."


def show(entry, patient=None):
    t, items = entry["trial"], entry["items"]
    with st.container(border=True):
        st.markdown(f"**{clean(t['title'], 200)}**")
        st.markdown(f"[{t['id']} on ClinicalTrials.gov](https://clinicaltrials.gov/study/{t['id']})")
        if entry["error"]:
            st.warning(f"Could not check this trial. {friendly(entry['error'])}")
            if patient and st.button("Retry this trial", key=f"retry-{t['id']}"):
                try:
                    entry["items"] = check(t, patient, make_client())
                    entry["model"], entry["error"] = gemini.LAST_MODEL, None
                except Exception as e:
                    entry["error"] = str(e)
                st.rerun()
            return
        if items is None:
            st.caption("Eligibility check not run.")
            return
        result = overall(items)
        st.markdown(f"Result: :{RESULT_COLOR[result]}[**{result.upper()}**]")
        if entry.get("model"):
            st.caption(f"Checked by {entry['model']}")
        decided = [i for i in items if i["verdict"] in ("met", "not met")]
        unknown = [i for i in items if i["verdict"] == "unknown"]
        for i in decided:
            text, color = label(i)
            st.markdown(f":{color}[**{text}**] - {clean(i.get('criterion'))}")
            st.caption(clean(i.get("reason"), 300))
        if unknown:
            with st.expander(f"Ask the study team ({len(unknown)} not answered by your details)"):
                for i in unknown:
                    st.markdown(f"- {clean(i.get('criterion') or i.get('reason') or '(text missing)', 180)}")


st.set_page_config(page_title="Clinical Trial Matcher", layout="wide")
st.title("Clinical Trial Matcher")
st.info("Not medical advice. Confirm with the study team. Use made-up details only: "
        "the history you type is sent to Google Gemini.")

with st.sidebar:
    with st.form("patient"):
        condition = st.text_input("Condition", "type 2 diabetes")
        age = st.number_input("Age", 0, 120, 45)
        sex = st.selectbox("Sex", ["male", "female"])
        country = st.text_input("Country", "India")
        history = st.text_area("Short medical history", "HbA1c 8.5, on metformin, chronic kidney disease")
        explain = st.checkbox("Check criteria with Gemini", value=True)
        go = st.form_submit_button("Find trials")

if go:
    if not condition.strip():
        st.error("Enter a condition.")
    elif explain and not os.environ.get("GEMINI_API_KEY"):
        st.error("GEMINI_API_KEY is not set. Set it in the terminal, then restart the app.")
    else:
        try:
            st.session_state["out"] = run(condition.strip(), float(age), sex,
                                          country.strip(), history.strip(), explain)
        except requests.RequestException as e:
            st.error(f"Could not reach ClinicalTrials.gov: {e}")

out = st.session_state.get("out")
if out:
    st.caption(f"{out['passed']} of {out['fetched']} fetched recruiting trials pass the age and sex filters. "
               "Showing the top 5 by similarity to the history.")
    for entry in out["results"]:
        show(entry, out.get("patient"))
else:
    st.write("Fill in the form on the left and press **Find trials**.")
