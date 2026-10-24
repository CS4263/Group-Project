"""Run a workflow configuration over cases and score every result offline.

This is the only module that reads the answer keys in output/.

Example:
    python3 -m llm_solution.evaluate --config baseline --cases 1-3 --repeats 1
"""

import argparse
import dataclasses
import json
import statistics
import sys
from pathlib import Path

from .checker import check
from .llm_client import CallFailed, make_client
from .schemas import REPO_ROOT, list_cases, load_answer, load_instance
from .prompts import PROMPT_VERSIONS
from .workflow import CONFIGS, Planner, is_infeasible_claim


def parse_cases(spec: str | None, prefix: str = "case") -> list[str]:
    """'1-5,9' becomes <prefix>_001.._005 and <prefix>_009. None means every case with that prefix."""
    if not spec:
        return list_cases(prefix)
    numbers = []
    for part in spec.split(","):
        lo, _, hi = part.partition("-")
        numbers.extend(range(int(lo), int(hi or lo) + 1))
    return [f"{prefix}_{n:03d}" for n in numbers]


def score(instance: dict, answer: dict, run: dict) -> dict:
    """Offline evaluation, applied to every configuration including the baseline."""
    returned = run["returned"]
    if returned is None and run["abstain_reason"]:
        outcome, verdict = "abstained", None
    elif is_infeasible_claim(returned):
        outcome, verdict = ("correct_infeasible" if not answer["solvable"] else "false_infeasible"), None
    else:
        verdict = check(instance, returned)
        outcome = "valid" if verdict.valid else "invalid"
    gap = None
    # Constraint satisfaction answer keys have no best_travel, so gap stays None.
    if outcome == "valid" and answer.get("best_travel"):
        gap = (verdict.travel - answer["best_travel"]) / answer["best_travel"]
    attempts_valid = sum(1 for a in run["attempts"] if a["parsed"] is not None and check(instance, a["parsed"]).valid)
    return {
        "outcome": outcome,
        "travel": verdict.travel if verdict else None,
        "best_travel": answer.get("best_travel"),
        "gap": gap,
        "violations": verdict.to_dict()["violations"] if verdict else [],
        "attempts_valid": attempts_valid,
    }


def run_one(planner: Planner, case: str, repeat: int, out_dir: Path) -> dict:
    path = out_dir / f"{case}_r{repeat}.json"
    if path.exists():  # resume an interrupted run
        return json.loads(path.read_text())
    instance = load_instance(case)
    run = planner.run(instance).to_dict()
    record = {"case": case, "repeat": repeat, **run, "eval": score(instance, load_answer(case), run)}
    path.write_text(json.dumps(record, indent=1))
    print(f"{case} r{repeat}: {record['eval']['outcome']} calls={record['calls']} "
          f"wall={record['wall_s']:.0f}s gap={record['eval']['gap']}", flush=True)
    return record


def summarise(records: list[dict]) -> dict:
    n = len(records)
    outcomes = [r["eval"]["outcome"] for r in records]
    gaps = [r["eval"]["gap"] for r in records if r["eval"]["gap"] is not None]
    valid_wall = [r.get("wall_s", r["latency_s"]) for r in records if r["eval"]["outcome"] == "valid"]
    return {
        "runs": n,
        "outcomes": {o: outcomes.count(o) for o in sorted(set(outcomes))},
        "valid_rate": outcomes.count("valid") / n if n else 0,
        "median_gap": statistics.median(gaps) if gaps else None,
        "mean_calls": sum(r["calls"] for r in records) / n if n else 0,
        "median_wall_s": statistics.median(r.get("wall_s", r["latency_s"]) for r in records) if n else None,
        "median_wall_valid_s": statistics.median(valid_wall) if valid_wall else None,
        "total_call_s": sum(r["latency_s"] for r in records),
        "input_tokens": sum(r["input_tokens"] for r in records),
        "output_tokens": sum(r["output_tokens"] for r in records),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", required=True, choices=sorted(CONFIGS))
    ap.add_argument("--cases", help="case numbers, e.g. 1-5,9 (default: all solvable cases)")
    ap.add_argument("--impossible", nargs="?", const="", metavar="NUMBERS",
                    help="run impossible_NNN cases instead, e.g. 1-16 (no value: all of them)")
    ap.add_argument("--repeats", type=int, default=1)
    ap.add_argument("--model", default="claude-opus-5-5")
    ap.add_argument("--client", choices=["api", "cli"], default="api",
                    help="Claude models: the API with CLAUDE_API_TOKEN (default), or the local claude -p command")
    ap.add_argument("--effort", choices=["low", "medium", "high", "xhigh", "max"],
                    help="reasoning effort (default: the model's default; DeepSeek accepts low, high, max)")
    ap.add_argument("--prompt", choices=PROMPT_VERSIONS, default="v1", help="prompt version (default: v1)")
    ap.add_argument("--code-times", action="store_true",
                    help="LLM picks order, departure and rest length; code fills in the times")
    ap.add_argument("--out", help="output directory (default: results/<config>_<model>[_<effort>][_<prompt>][_code_times])")
    args = ap.parse_args()

    name = (f"{args.config}_{args.model}" + (f"_{args.effort}" if args.effort else "")
            + (f"_{args.prompt}" if args.prompt != "v1" else "") + ("_code_times" if args.code_times else ""))
    config = dataclasses.replace(CONFIGS[args.config], prompt=args.prompt, code_times=args.code_times)
    results = REPO_ROOT / "results" / ("cli" if args.client == "cli" else "")  # CLI timings include startup, so kept apart
    out_dir = Path(args.out) if args.out else results / name
    out_dir.mkdir(parents=True, exist_ok=True)
    planner = Planner(make_client(args.model, args.effort, args.client), config)
    cases = parse_cases(args.impossible, "impossible") if args.impossible is not None else parse_cases(args.cases)
    jobs = [(c, r) for c in cases for r in range(args.repeats)]
    # One call at a time: concurrent calls slow each other down and distort latency.
    try:
        records = [run_one(planner, case, repeat, out_dir) for case, repeat in jobs]
    except CallFailed as e:
        # Nothing is saved for the failed run, so rerunning the same command resumes from it.
        sys.exit(f"call_failed: {e}\nStopped. Finished runs are saved; rerun the same command to resume.")

    summary = {"config": args.config, "model": args.model, "effort": args.effort,
               "prompt": args.prompt, "code_times": args.code_times, **summarise(records)}
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
