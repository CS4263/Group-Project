"""Replay the S9 duration check on plans saved by earlier runs.

A rerun of a whole case makes a new plan that may not repeat the slip, so this runs only the
S9 calls on the exact plan a run returned. The plan is cut to the v6 fields first, since S9 is
built on the kept stack (prompt v6). Results are scored offline and saved one file per case.

Example:
    python3 scripts/replay_duration_check.py --client api \
        results/cases_v2/cli/schema_proof_verify_recheck_claude-sonnet-5-5_low_v6/case_007_r0.json
"""

import argparse
import dataclasses
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from llm_solution.checker import check
from llm_solution.llm_client import make_client
from llm_solution.schemas import REPO_ROOT, load_instance, planner_view
from llm_solution.workflow import CONFIGS, Planner


def v6_plan(plan: dict) -> dict:
    """The plan with only the fields a v6 answer has."""
    days = [{"depart": d["depart"], "stops": [{"poi": s["poi"], "start": s["start"], "end": s["end"]} for s in d["stops"]],
             "rest": d["rest"], "return": d["return"]} for d in plan["days"]]
    return {"status": plan["status"], "days": days, "reason": plan.get("reason"),
            "conflict_pois": plan.get("conflict_pois"), "proof_kind": plan.get("proof_kind"),
            "proven": plan.get("proven")}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("records", nargs="+", help="saved case files, case_NNN_rN.json")
    ap.add_argument("--model", default="claude-sonnet-5-5")
    ap.add_argument("--effort", default="low")
    ap.add_argument("--client", choices=["api", "cli"], default="api")
    ap.add_argument("--out", default=str(REPO_ROOT / "results/cases_v2/replay_duration_check"))
    args = ap.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    config = dataclasses.replace(CONFIGS["schema_proof_verify_recheck_durations"], prompt="v6")
    planner = Planner(make_client(args.model, args.effort, args.client), config)
    # One call at a time: concurrent calls slow each other down and distort latency.
    for path in map(Path, args.records):
        record = json.loads(path.read_text())
        instance = load_instance(record["case"])
        plan = v6_plan(record["returned"])
        attempts = []
        start = time.monotonic()
        answer = planner.check_durations(planner_view(instance), attempts, 0, plan)
        before, after = check(instance, plan), check(instance, answer)
        result = {"case": record["case"], "source": str(path), "client": args.client, "plan": plan,
                  "plan_violations": before.to_dict()["violations"], "answer": answer,
                  "answer_outcome": "valid" if after.valid else "invalid",
                  "answer_violations": after.to_dict()["violations"], "wall_s": time.monotonic() - start,
                  "attempts": attempts}
        (out_dir / f"{record['case']}_{path.parent.name}.json").write_text(json.dumps(result, indent=1))
        check_call = attempts[0]["parsed"] or {}
        flagged = [v["poi"] for v in check_call.get("visits", []) if v.get("match") is False]
        print(f"{record['case']} ({path.parent.name}): plan {'valid' if before.valid else 'invalid'}, "
              f"flagged {flagged or 'nothing'}, calls {len(attempts)}, answer {result['answer_outcome']}, "
              f"{result['wall_s']:.0f}s, out tokens {sum(a['response']['output_tokens'] for a in attempts)}",
              flush=True)


if __name__ == "__main__":
    main()
