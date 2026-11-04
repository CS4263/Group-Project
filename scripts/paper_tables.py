"""Build the tables behind docs/SUMMARY.md from the saved v2 runs (results/ is git ignored).

safeguard_ledger.csv: one row per safeguard acting on one case in one run: the plan it
received, whether the LLM flagged it, the plan it passed on, and both scored by the checker
afterwards. The checker plays no part in the runs; it only scores the saved attempts here.

runs_v2.csv: outcomes, times and tokens of every v2 run.

final_stack_cases.csv: the final stack on all 72 cases, with W, total POIs, first-plan
outcome, planning output tokens and seconds per stage. outcome_800s applies the 800 s limit
used to compare with Solution A: a case whose workflow ran past it is a timeout.

Paper labels (old labels in brackets): S1 proof rule and retry [S1+S2], S2 whole-plan review
[S4], S3 recheck and abstain [S7], S5 factored duration check [S9], S6 temporal check [S10].
S4 (worked times, prompt v11) changes the first call, so it has no within-run step.

Example:
    python3 scripts/paper_tables.py
"""

import csv
import glob
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from llm_solution.checker import check
from llm_solution.schemas import load_instance

RUNS = [  # (run label, folder under results/cases_v2, case set)
    ("Base CLI", "cli/schema_claude-sonnet-5-5_low_v5", "clustered"),
    ("S2 stack CLI", "cli/schema_proof_verify_claude-sonnet-5-5_low_v6", "clustered"),
    ("S3 stack CLI", "cli/schema_proof_verify_recheck_claude-sonnet-5-5_low_v6", "clustered"),
    ("S4 stack CLI", "cli/schema_proof_verify_recheck_claude-sonnet-5-5_low_v11", "clustered"),
    ("Base API", "api/schema_claude-sonnet-5-5_low_v5", "clustered"),
    ("S1 API", "api/schema_proof_claude-sonnet-5-5_low_v6", "clustered"),
    ("S1+S2+S3+S5 API", "api/schema_proof_verify_recheck_durations_claude-sonnet-5-5_low_v6", "clustered"),
    ("S1+S2+S5 API", "api/schema_proof_verify_durations_claude-sonnet-5-5_low_v6", "clustered"),
    ("S1+S5 API", "api/schema_proof_durations_claude-sonnet-5-5_low_v6", "clustered"),
    ("Final API", "api/schema_proof_durations_temporal_claude-sonnet-5-5_low_v6", "clustered"),
    ("Final API", "api/corner/schema_proof_durations_temporal_claude-sonnet-5-5_low_v6", "corner"),
    ("Final API", "api/uniform/schema_proof_durations_temporal_claude-sonnet-5-5_low_v6", "uniform"),
]
SCOPE = {"S5": {"duration"}, "S6": {"duration", "window_open", "window_close", "early_arrival"}}


def score(instance, plan):
    """'valid', 'invalid', 'claim' or 'none', and the violation codes."""
    if not isinstance(plan, dict):
        return "none", []
    if plan.get("status") == "infeasible":
        return "claim", []
    result = check(instance, plan)
    return ("valid" if result.valid else "invalid"), sorted({v.code for v in result.violations})


def steps(record, recheck_on):
    """Yield (safeguard, before, flagged, after) for each safeguard step in one case."""
    attempts = record["attempts"]
    cur = None
    i = 0
    while i < len(attempts):
        a = attempts[i]
        role, parsed = a["role"], a.get("parsed")
        if role == "plan":
            cur = parsed if isinstance(parsed, dict) and parsed.get("status") else None
        elif role == "unproven":
            after = parsed if isinstance(parsed, dict) and parsed.get("status") else None
            yield "S1", cur, True, after
            cur = after
        elif role == "verify":
            verdict = (parsed or {}).get("verdict")
            revised = (parsed or {}).get("revised")
            after = revised if verdict != "correct" and isinstance(revised, dict) else cur
            yield "S2", cur, verdict != "correct", after
            nxt = attempts[i + 1]["role"] if i + 1 < len(attempts) else None
            if recheck_on and verdict != "correct" and nxt != "recheck":
                # S3 withholds a plan its review called incorrect without giving a revision.
                yield "S3", after, True, None
                after = None
            cur = after
        elif role == "recheck":
            verdict = (parsed or {}).get("verdict")
            yield "S3", cur, verdict != "correct", None if verdict != "correct" else cur
            if verdict != "correct":
                cur = None
        elif role in ("duration_check", "temporal_check"):
            name = "S5" if role == "duration_check" else "S6"
            visits = (parsed or {}).get("visits") or []
            if role == "duration_check":
                flagged = any(v.get("match") is False for v in visits if isinstance(v, dict))
            else:
                flagged = any(v.get("duration_matches") is False or v.get("window_matches") is False
                              for v in visits if isinstance(v, dict))
            after = cur
            fix_role = "duration_fix" if role == "duration_check" else "temporal_fix"
            if i + 1 < len(attempts) and attempts[i + 1]["role"] == fix_role:
                fixed = attempts[i + 1].get("parsed")
                if isinstance(fixed, dict) and fixed.get("status") == "plan":
                    after = fixed
                i += 1
            yield name, cur, flagged, after
            cur = after
        i += 1


def classify(before, flagged, after):
    if before == "invalid":
        if not flagged:
            return "missed"
        return {"valid": "fixed", "none": "withheld", "claim": "turned into a claim"}.get(after, "flagged, still invalid")
    if before == "valid":
        if not flagged:
            return "passed"
        return {"valid": "false alarm, harmless", "invalid": "damaged", "none": "withheld valid",
                "claim": "turned into a claim"}[after]
    if before == "claim":
        return "retried into valid" if after == "valid" else "retried, not valid"
    return "no input"


TIME_LIMIT = 800  # seconds; the limit both solutions are compared under, past it a case is a timeout
SIZES = ["5x9", "6x8", "5x10", "6x9", "5x11", "7x8"]
FIRST_CASE = {"clustered": 1, "corner": 25, "uniform": 49}


def final_stack_row(record, instance, case_set):
    """One row of final_stack_cases.csv."""
    i = int(record["case"][5:]) - FIRST_CASE[case_set]
    size, cls = SIZES[i // 4], "abcd"[i % 4]
    widths = json.loads((ROOT / f"docs/timing/median3/{case_set}/widths.json").read_text())
    seconds = {}
    for a in record["attempts"]:
        seconds[a["role"]] = seconds.get(a["role"], 0) + ((a.get("response") or {}).get("latency_s") or 0)
    first, _ = score(instance, record["attempts"][0].get("parsed"))
    days, per_day = map(int, size.split("x"))
    return {"case": record["case"], "set": case_set, "size": size, "class": cls, "W": widths[size][cls],
            "pois": days * per_day, "first_plan": first, "outcome": record["eval"]["outcome"],
            "outcome_800s": "timeout" if record["wall_s"] > TIME_LIMIT else record["eval"]["outcome"],
            "calls": record["calls"], "wall_s": round(record["wall_s"], 1),
            **{f"{role}_s": round(seconds.get(role, 0), 1) for role in
               ("plan", "unproven", "duration_check", "duration_fix", "temporal_check", "temporal_fix")},
            "plan_output_tokens": (record["attempts"][0].get("response") or {}).get("output_tokens"),
            "plan_cut_off": (record["attempts"][0].get("response") or {}).get("error") == "output cut off at max_tokens",
            "input_tokens": record["input_tokens"], "output_tokens": record["output_tokens"],
            "violations": "; ".join(v["message"] for v in record["eval"]["violations"])}


def main():
    ledger, runs, final = [], [], []
    for label, folder, case_set in RUNS:
        files = sorted(glob.glob(str(ROOT / "results/cases_v2" / folder / "case_*.json")))
        walls, calls_s, tok_in, tok_out, outcomes = [], 0.0, 0, 0, []
        for f in files:
            record = json.loads(Path(f).read_text())
            instance = load_instance(record["case"])
            outcomes.append(record["eval"]["outcome"] if not record.get("abstain_reason") else "abstained")
            walls.append(record["wall_s"])
            calls_s += sum((a.get("response") or {}).get("latency_s") or 0 for a in record["attempts"])
            tok_in += record["input_tokens"]
            tok_out += record["output_tokens"]
            if label == "Final API":
                final.append(final_stack_row(record, instance, case_set))
            for name, before, flagged, after in steps(record, "recheck" in folder):
                b, b_codes = score(instance, before)
                af, a_codes = score(instance, after)
                in_scope = sorted(set(b_codes) & SCOPE[name]) if name in SCOPE else b_codes
                ledger.append({"run": label, "set": case_set, "case": record["case"], "safeguard": name,
                               "before": b, "flagged": flagged, "after": af,
                               "result": classify(b, flagged, af),
                               "before_codes": " ".join(b_codes), "in_scope_codes": " ".join(in_scope),
                               "after_codes": " ".join(a_codes)})
        if not files:
            continue
        valid = [w for w, o in zip(walls, outcomes) if o == "valid"]
        runs.append({"run": label, "set": case_set, "folder": folder, "cases": len(files),
                     "valid": outcomes.count("valid"), "invalid": outcomes.count("invalid"),
                     "abstained": outcomes.count("abstained"), "false_infeasible": outcomes.count("false_infeasible"),
                     "median_wall_s": round(statistics.median(walls), 1),
                     "median_wall_valid_s": round(statistics.median(valid), 1) if valid else "",
                     "max_wall_s": round(max(walls), 1), "total_call_s": round(calls_s, 1),
                     "input_tokens": tok_in, "output_tokens": tok_out})
    out = ROOT / "docs/timing/llm"
    for name, rows in (("safeguard_ledger.csv", ledger), ("runs_v2.csv", runs), ("final_stack_cases.csv", final)):
        with open(out / name, "w", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    print(f"{len(ledger)} safeguard steps, {len(runs)} runs")


if __name__ == "__main__":
    main()
