# PRD: Clinical Trial Matcher
## Problem
Trial eligibility text is long and hard for patients to read.
## Users
Patients, caregivers, and students exploring recruiting trials.
## Features (v1)
1. Input: condition, age, sex, country, short medical history.
2. Fetch recruiting trials from ClinicalTrials.gov API v2.
3. Hard filter on age and sex.
4. Rank by relevance to the history.
5. Per criterion verdict (met / not met / unknown) in plain English, using Gemini.
## Non-goals
Medical advice, enrolment, accounts, storing patient data.
## Success
On 20 hand-labelled synthetic cases: 85%+ criterion verdict accuracy, and no excluded patient shown as eligible.
