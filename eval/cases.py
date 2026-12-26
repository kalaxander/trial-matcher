"""Synthetic test cases. Labels written by hand: review them before trusting the score.
Each case: name, age, sex, condition, history, criteria text, expected [(substring, type, verdict)]."""

def C(inc="", exc=""):
    text = "Inclusion Criteria:\n" + "".join(f"* {x}\n" for x in inc) if inc else ""
    if exc:
        text += "Exclusion Criteria:\n" + "".join(f"* {x}\n" for x in exc)
    return text

T2D, BC = "type 2 diabetes", "breast cancer"
CASES = [
    ("hba1c in range", 45, "male", T2D, "HbA1c 8.5, on metformin",
     C(["HbA1c between 7.0 and 10.5%"], ["History of pancreatitis"]),
     [("HbA1c", "inclusion", "met"), ("pancreatitis", "exclusion", "unknown")]),
    ("negation: never had chemo", 52, "female", BC, "Stage II breast cancer, never received chemotherapy",
     C(["Stage I-III breast cancer"], ["Prior chemotherapy"]),
     [("Stage", "inclusion", "met"), ("chemotherapy", "exclusion", "not met")]),
    ("had chemo recently", 52, "female", BC, "Stage II breast cancer, completed chemotherapy 1 year ago",
     C(["Stage I-III breast cancer"], ["Prior chemotherapy within 5 years"]),
     [("Stage", "inclusion", "met"), ("chemotherapy", "exclusion", "met")]),
    ("pregnant", 30, "female", T2D, "HbA1c 8.0, currently 12 weeks pregnant",
     C([], ["Pregnant or breastfeeding"]), [("Pregnant", "exclusion", "met")]),
    ("pregnancy rule, male", 45, "male", T2D, "HbA1c 8.0",
     C([], ["Pregnant or breastfeeding"]), [("Pregnant", "exclusion", "not applicable")]),
    ("egfr too low", 60, "male", "chronic kidney disease", "eGFR 25",
     C(["eGFR of 30 or higher"]), [("eGFR", "inclusion", "not met")]),
    ("egfr ok", 60, "male", "chronic kidney disease", "eGFR 45",
     C(["eGFR of 30 or higher"]), [("eGFR", "inclusion", "met")]),
    ("bmi too low", 40, "female", T2D, "BMI 24.1",
     C(["BMI of 27 or higher"]), [("BMI", "inclusion", "not met")]),
    ("bmi missing", 40, "female", T2D, "HbA1c 8.0",
     C(["BMI of 27 or higher"]), [("BMI", "inclusion", "unknown")]),
    ("insulin user", 50, "male", T2D, "HbA1c 9.0, uses insulin glargine nightly",
     C([], ["Current use of insulin"]), [("insulin", "exclusion", "met")]),
    ("no insulin stated", 50, "male", T2D, "HbA1c 9.0, takes metformin only, no insulin",
     C([], ["Current use of insulin"]), [("insulin", "exclusion", "not met")]),
    ("insulin silent", 50, "male", T2D, "HbA1c 9.0, on metformin",
     C([], ["Current use of insulin"]), [("insulin", "exclusion", "unknown")]),
    ("too old", 70, "male", T2D, "HbA1c 8.0",
     C(["Age 18 to 65 years"]), [("Age", "inclusion", "not met")]),
    ("diagnosis duration ok", 45, "male", T2D, "HbA1c 8.0, diagnosed 3 years ago",
     C(["Diagnosed with type 2 diabetes at least 6 months ago"]), [("Diagnosed", "inclusion", "met")]),
    ("blood pressure fine", 55, "male", T2D, "HbA1c 8.0, blood pressure 120/80",
     C([], ["Uncontrolled hypertension (blood pressure above 160/100)"]),
     [("hypertension", "exclusion", "not met")]),
    ("smoker", 48, "male", T2D, "HbA1c 8.0, smokes 10 cigarettes a day",
     C([], ["Current smoker"]), [("smoker", "exclusion", "met")]),
    ("never smoked", 48, "male", T2D, "HbA1c 8.0, has never smoked",
     C([], ["Current smoker"]), [("smoker", "exclusion", "not met")]),
    ("consent silent", 45, "male", T2D, "HbA1c 8.0",
     C(["Willing and able to sign informed consent"]), [("consent", "inclusion", "unknown")]),
    ("compound, half missing", 45, "male", T2D, "HbA1c 8.5, on metformin",
     C(["On a stable metformin dose for at least 90 days and HbA1c 7-10%"]),
     [("metformin", "inclusion", "unknown")]),
    ("US-only rule, patient in India", 45, "male", T2D, "HbA1c 8.0",
     C(["For participants in the US only: must have health insurance"]),
     [("US only", "inclusion", "not applicable")]),
]


# Written after the prompt was tuned, so the prompt has not seen these.
HELD_OUT = [
    ("recent heart attack", 60, "male", T2D, "HbA1c 8.0, had a heart attack 3 months ago",
     C([], ["Myocardial infarction within the past 6 months"]), [("infarction", "exclusion", "met")]),
    ("old heart attack", 60, "male", T2D, "HbA1c 8.0, had a heart attack 3 years ago",
     C([], ["Myocardial infarction within the past 6 months"]), [("infarction", "exclusion", "not met")]),
    ("dose too low", 55, "female", T2D, "HbA1c 8.0, metformin 500 mg daily",
     C(["Metformin dose of at least 1000 mg daily"]), [("Metformin", "inclusion", "not met")]),
    ("dose high enough", 55, "female", T2D, "HbA1c 8.0, metformin 2000 mg daily",
     C(["Metformin dose of at least 1000 mg daily"]), [("Metformin", "inclusion", "met")]),
    ("negated criterion wording", 50, "male", T2D, "HbA1c 8.0, can give informed consent",
     C([], ["Unable to give informed consent"]), [("consent", "exclusion", "not met")]),
    ("unit conversion", 50, "male", T2D, "HbA1c 8.0, weighs 132 pounds",
     C(["Body weight of at least 50 kg"]), [("weight", "inclusion", "met")]),
    ("either-or drug class", 50, "male", T2D, "HbA1c 8.0, takes glimepiride",
     C(["Taking metformin or a sulfonylurea"]), [("sulfonylurea", "inclusion", "met")]),
    ("allergy present", 50, "male", "bacterial infection", "allergic to penicillin",
     C([], ["Allergy to penicillin"]), [("penicillin", "exclusion", "met")]),
    ("allergy denied", 50, "male", "bacterial infection", "no known drug allergies",
     C([], ["Allergy to penicillin"]), [("penicillin", "exclusion", "not met")]),
    ("silent time window", 50, "male", T2D, "HbA1c 8.0",
     C([], ["Hospitalization within the past 30 days"]), [("Hospitalization", "exclusion", "unknown")]),
    ("type 2 does not clear type 1", 45, "male", T2D, "HbA1c 8.5, on metformin",
     C([], ["1. Participants who have a history of type 1 diabetes mellitus"]),
     [("type 1", "exclusion", "unknown")]),
    ("male-only rule, female patient", 50, "female", T2D, "HbA1c 8.0",
     C(["Male participants with female partners of childbearing potential must use a condom"]),
     [("Male participants", "inclusion", "not applicable")]),
]
