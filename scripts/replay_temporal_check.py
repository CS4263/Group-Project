"""Replay S10 on saved itineraries without generating a new initial plan.

Source files are preserved. The checker scores before/after only; its findings
are never passed to the LLM. Each completed replay can be resumed from disk.
"""

import argparse
import dataclasses
import hashlib
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from llm_solution.checker import check
from llm_solution.llm_client import CallFailed, make_client
from llm_solution.schemas import REPO_ROOT, load_instance, planner_view
from llm_solution.workflow import CONFIGS, Planner, is_plan


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("records", nargs="+", help="saved case_NNN_rN.json files")
    ap.add_argument("--model", default="claude-sonnet-5-5")
    ap.add_argument("--effort", default="low")
    ap.add_argument("--client", choices=["api", "cli"], default="api")
    ap.add_argument("--out", default=str(REPO_ROOT / "results/cases_v2/replay_temporal_check"))
    args = ap.parse_args()
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    config = dataclasses.replace(CONFIGS["schema_proof_durations_temporal"], prompt="v6")
    planner = Planner(make_client(args.model, args.effort, args.client), config)
    results = []
    for path in map(Path, args.records):
        source = path.read_bytes()
        record = json.loads(source)
        plan = record["returned"]
        if not is_plan(plan):
            raise ValueError(f"{path} contains no returned plan to replay")
        destination = out_dir / f"{record['case']}_{path.parent.name}_{path.stem}.json"
        identity = {"source": str(path), "source_sha256": hashlib.sha256(source).hexdigest(),
                    "client": args.client, "model": args.model, "effort": args.effort,
                    "prompt": "v6", "safeguard": "S10"}
        if destination.exists():
            result = json.loads(destination.read_text())
            if any(result.get(k) != v for k, v in identity.items()):
                raise ValueError(f"Existing replay has different inputs/settings: {destination}")
            print(f"{record['case']}: using saved replay", flush=True)
        else:
            instance = load_instance(record["case"])
            attempts = []
            start = time.monotonic()
            try:
                answer = planner.check_temporal(planner_view(instance), attempts, 0, plan)
            except CallFailed as error:
                sys.exit(f"call_failed: {error}\nRerun the same command to resume completed replays.")
            wall_s = time.monotonic() - start
            result = {**identity, "case": record["case"], "plan": plan, "answer": answer,
                      "before": check(instance, plan).to_dict(), "after": check(instance, answer).to_dict(),
                      "wall_s": wall_s, "attempts": attempts,
                      "call_errors": [a["parse_error"] for a in attempts if a["parse_error"]],
                      "input_tokens": sum(a["response"]["input_tokens"] for a in attempts),
                      "output_tokens": sum(a["response"]["output_tokens"] for a in attempts)}
            destination.write_text(json.dumps(result, indent=1))
            print(f"{record['case']}: before={result['before']['valid']}, after={result['after']['valid']}, "
                  f"calls={len(attempts)}, wall={wall_s:.1f}s, errors={result['call_errors']}", flush=True)
        results.append(result)
    summary = {"replays": len(results), "valid_before": sum(r["before"]["valid"] for r in results),
               "valid_after": sum(r["after"]["valid"] for r in results),
               "calls": sum(len(r["attempts"]) for r in results),
               "wall_s": sum(r["wall_s"] for r in results),
               "input_tokens": sum(r["input_tokens"] for r in results),
               "output_tokens": sum(r["output_tokens"] for r in results),
               "replays_with_call_errors": sum(bool(r["call_errors"]) for r in results)}
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
