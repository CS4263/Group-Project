"""Run your solution on this project's practice cases.

Each run loads a case from input/, calls your
solve(data), and prints what came back next to the saved expected output.

Usage, from this folder:

    python run_local.py                  # every case in input/
    python run_local.py case_01.json     # only the named case(s)

You may edit or change this file however you like
"""

import json
import sys
import time
import traceback
from pathlib import Path

import solution


def check_plan(data, plan):
    """Independent validator: returns (travel, error or None)."""
    nodes = data["travel"]["nodes"]
    T = data["travel"]["minutes"]
    idx = {n: i for i, n in enumerate(nodes)}
    pois = {p["id"]: p for p in data["pois"]}
    cons = data["constraints"]
    max_leg = cons["max_leg_travel"] or float("inf")
    rest = cons["min_rest"]
    flat = [p for day in plan for p in day]
    if len(plan) != data["meta"]["days"] or sorted(flat) != sorted(pois):
        return None, "POIs not visited exactly once over the right number of days"
    for rule in cons["ordering"] or []:
        if flat.index(rule["before"]) > flat.index(rule["after"]):
            return None, f"ordering {rule}"
    travel = 0
    for d, day in enumerate(plan):
        route = ["H"] + day + ["H"]
        legs = [T[idx[a]][idx[b]] for a, b in zip(route, route[1:])]
        travel += sum(legs)
        if any(leg > max_leg for leg in legs):
            return None, f"day {d + 1}: leg over max_leg_travel"
        if not day:
            continue
        if any(pois[p]["hours"][d] is None for p in day):
            return None, f"day {d + 1}: POI closed that day"
        # try every rest position (or none), earliest-start greedy per run
        splits = range(1, len(day)) if rest is not None and len(day) >= 2 else [None]
        if not any(_day_ok(day, d, legs, pois, split, rest) for split in splits):
            return None, f"day {d + 1}: no valid timing"
    return travel, None


def _day_ok(day, d, legs, pois, split, rest):
    runs = [day[:split], day[split:]] if split else [day]
    t, i = 0, 0  # t = time we are free to leave the previous stop
    for r, run in enumerate(runs):
        gap = rest if r else 0
        # run start s must satisfy every visit window with fixed offsets
        off, lo, hi = 0, t + legs[i] + gap, float("inf")
        for k, p in enumerate(run):
            if k:
                off += pois[run[k - 1]]["duration"] + legs[i + k]
            h = pois[p]["hours"][d]
            lo = max(lo, h["open"] - off)
            hi = min(hi, h["close"] - pois[p]["duration"] - off)
        if lo > hi:
            return False
        t = lo + off + pois[run[-1]]["duration"]
        i += len(run)
    return t + legs[-1] <= 1440


def run_case(name):
    data = json.loads((Path("input") / name).read_text(encoding="utf-8"))
    expected = json.loads((Path("output") / name).read_text(encoding="utf-8"))

    start = time.perf_counter()
    observed = solution.solve(data)
    elapsed = time.perf_counter() - start

    if observed["solvable"] is None:
        status = "TIMEOUT (no plan found)"
    elif not observed["solvable"]:
        status = "OK" if not expected["solvable"] else "FAIL (reported unsolvable)"
    else:
        travel, err = check_plan(data, observed["planted_plan"])
        if err:
            status = f"FAIL ({err})"
        elif travel != observed["best_travel"]:
            status = f"FAIL (claims {observed['best_travel']}, plan travels {travel})"
        elif travel != expected["best_travel"]:
            status = f"GAP (travel {travel}, best {expected['best_travel']})"
        else:
            status = f"OK (travel {travel})"
    if observed.get("optimal") is False:
        status += " [time limit hit, optimality not proven]"
    print(f"{name}  {elapsed:7.3f}s  {status}")
    return status.startswith("OK")


def main():
    names = sys.argv[1:] or sorted(
        path.name for path in Path("input").glob("*.json")
    )
    if not names:
        print("No cases in input/ - this project shipped without practice cases.")
        return
    passed = 0
    for name in names:
        if not (Path("input") / name).is_file():
            print(f"== {name}  is not in input/, skipping")
            continue
        try:
            passed += run_case(name)
        except Exception:
            print(f"== {name}  raised - the traceback is your debugging signal:")
            traceback.print_exc()
            print()
    print(f"{passed}/{len(names)} optimal and valid")


if __name__ == "__main__":
    main()
