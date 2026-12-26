"""Run: python eval/run_eval.py [--held-out]   (needs GEMINI_API_KEY; ~5-10 minutes)"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).parent))
from cases import CASES, HELD_OUT
import explain
from explain import check, make_client, overall


def score(items, expected):
    """Return [(substring, type, expected, got)]; got is 'missing' if no criterion matched."""
    rows = []
    for sub, kind, want in expected:
        hit = next((i for i in items if sub.lower() in str(i.get("criterion", "")).lower()), None)
        rows.append((sub, kind, want, hit["verdict"] if hit else "missing"))
    return rows


def summarize(results):
    rows = [r for res in results for r in res["rows"]]
    right = sum(want == got for _, _, want, got in rows)
    # unsafe: a firm verdict where "unknown" or "not applicable" was right, or met/not met flipped
    firm = ("met", "not met")
    unsafe = sum(got in firm and want != got for _, _, want, got in rows)
    excluded = [r for r in results if r["want_overall"] == "likely not eligible"]
    leaked = sum(r["got_overall"] == "no conflicts found" for r in excluded)
    return {"criteria": len(rows), "correct": right, "unsafe_firm_wrong": unsafe,
            "overall_correct": sum(r["want_overall"] == r["got_overall"] for r in results),
            "cases": len(results), "excluded_shown_eligible": leaked}


def main():
    held = "--held-out" in sys.argv
    client, results, errors = make_client(), [], []
    for n, (name, age, sex, cond, hist, criteria, expected) in enumerate(HELD_OUT if held else CASES):
        if n:
            time.sleep(20)  # stay under the free-tier quota
        patient = f"Age {age:g}, {sex}, India. Condition: {cond}. {hist}"
        items = None
        for attempt in range(3):  # a busy server should not drop a case
            try:
                items = check({"criteria": criteria}, patient, client)
                break
            except Exception as e:
                print(f"{name}: ERROR {e}")
                time.sleep(45)
        if items is None:
            errors.append(name)
            continue
        rows = score(items, expected)
        want = overall([{"type": k, "verdict": w} for _, k, w, _ in rows])
        got = overall(items)
        results.append({"name": name, "rows": rows, "want_overall": want, "got_overall": got, "model": explain.LAST_MODEL})
        for sub, _, w, g in rows:
            print(f"{'OK  ' if w == g else 'FAIL'} {name}: {sub}  expected={w} got={g}")
    summary = summarize(results)
    summary["not_scored"] = errors
    summary["answered_by"] = {m: sum(r["model"] == m for r in results)
                              for m in {r["model"] for r in results}}
    print("\n" + json.dumps(summary, indent=2))
    Path(__file__).with_name("results_held_out.json" if held else "results.json").write_text(json.dumps(
        {"summary": summary, "cases": results}, indent=2))


if __name__ == "__main__":
    main()
