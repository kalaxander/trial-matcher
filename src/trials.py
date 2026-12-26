import requests

API = "https://clinicaltrials.gov/api/v2/studies"


def parse(study):
    p = study.get("protocolSection", {})
    ident = p.get("identificationModule", {})
    elig = p.get("eligibilityModule", {})
    return {
        "id": ident.get("nctId", ""),
        "title": ident.get("briefTitle", ""),
        "criteria": elig.get("eligibilityCriteria", ""),
        "sex": elig.get("sex", "ALL"),
        "min_age": elig.get("minimumAge"),
        "max_age": elig.get("maximumAge"),
    }


def fetch(condition, country=None, limit=20):
    params = {"query.cond": condition, "filter.overallStatus": "RECRUITING",
              "pageSize": limit}
    if country:
        params["query.locn"] = country
    r = requests.get(API, params=params, timeout=20)
    r.raise_for_status()
    return [parse(s) for s in r.json().get("studies", [])]
