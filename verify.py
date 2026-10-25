"""Run solution.py on the cases in input/ and check every plan it returns.

A plan passes if it satisfies every rule in docs/SCHEMA.md and the answer key
output/<case>.json agrees a plan exists. Any valid plan passes: travel is not
scored.

The checker shares no code with solution.py. Instead of its interval
arithmetic it simulates every candidate start minute literally and builds a
concrete timetable, so a bug in that timing logic cannot hide here.

Usage, from this folder:

    python verify.py                      # solve and check every case in input/
    python verify.py case_001.json -v     # named cases, printing the timetable
"""

import json
import sys
import time
import traceback
from collections import Counter
from pathlib import Path

DAY_END = 1440
KEYS = Path("output")


def verify(data, plan):
    """Return (travel, errors, timetable). The plan is valid iff errors == [].
    timetable[d] is [(stop, start, end), ...] from hotel departure to return."""
    days = data["meta"]["days"]
    pois = {p["id"]: p for p in data["pois"]}
    nodes = data["travel"]["nodes"]
    idx = {n: i for i, n in enumerate(nodes)}
    T = data["travel"]["minutes"]
    cons = data["constraints"]
    assert cons["max_wait"] is None, "waiting rules are not supported"

    if not (isinstance(plan, list) and len(plan) == days and all(
            isinstance(day, list) and all(isinstance(p, str) for p in day) for day in plan)):
        return None, [f"plan must be a list of {days} lists of POI ids"], None
    flat = [p for day in plan for p in day]
    count = Counter(flat)
    errors = [f"unknown POI {p}" for p in count if p not in pois]
    errors += [f"{p} visited {count[p]} times" for p in pois if count[p] != 1]
    if errors:
        return None, errors, None

    for rule in cons["ordering"] or []:
        if flat.index(rule["before"]) > flat.index(rule["after"]):
            errors.append(f"{rule['before']} must come before {rule['after']}")

    travel, timetable = 0, []
    for d, day in enumerate(plan):
        route = [nodes[0]] + day + [nodes[0]]
        legs = [T[idx[a]][idx[b]] for a, b in zip(route, route[1:])]
        travel += sum(legs)
        cap = cons["max_leg_travel"]
        errors += [f"day {d + 1}: {a}->{b} takes {leg} > max_leg_travel {cap}"
                   for a, b, leg in zip(route, route[1:], legs) if cap is not None and leg > cap]
        closed = [p for p in day if pois[p]["hours"][d] is None]
        errors += [f"day {d + 1}: {p} is closed" for p in closed]
        times = None if closed else _day_timetable(day, d, pois, legs, cons["min_rest"])
        if times is None and not closed:
            errors.append(f"day {d + 1}: no departure/rest timing meets every window")
        timetable.append(times)
    return travel, errors, timetable


def _day_timetable(day, d, pois, legs, rest):
    """Earliest timetable for one day, or None. legs[k] leads into stop k.
    Tries every rest position and, for each run of back-to-back visits, every
    start minute. Taking a run's earliest working start is safe: the next run
    only needs it to end as early as possible."""
    if not day:
        return []
    splits = [None] if rest is None or len(day) < 2 else range(1, len(day))
    for split in splits:
        visits = []
        for a, b in [(0, split), (split, len(day))] if split else [(0, len(day))]:
            earliest = (visits[-1][2] + rest if visits else 0) + legs[a]
            run = _first_fit(day[a:b], earliest, d, pois, legs[a + 1:b])
            if run is None:
                break
            visits += run
        else:
            back = visits[-1][2] + legs[-1]
            if back <= DAY_END:
                return [("depart", visits[0][1] - legs[0], None)] + visits + [("return", back, None)]
    return None


def _first_fit(stops, earliest, d, pois, between):
    """Earliest start that visits stops back to back: arrive at or after open
    (no waiting), end by close, leave at once (no lingering)."""
    for start in range(earliest, DAY_END + 1):
        t, visits = start, []
        for k, p in enumerate(stops):
            t += between[k - 1] if k else 0
            h, dur = pois[p]["hours"][d], pois[p]["duration"]
            if t < h["open"] or t + dur > h["close"]:
                break
            visits.append((p, t, t + dur))
            t += dur
        else:
            return visits
    return None


def _self_check():
    # the example instance from docs/SCHEMA.md
    win = lambda o, c: {"open": o, "close": c}
    data = {
        "meta": {"days": 2},
        "pois": [{"id": "P1", "duration": 60, "hours": [win(600, 1020), win(600, 1020)]},
                 {"id": "P2", "duration": 60, "hours": [win(540, 720), None]},
                 {"id": "P3", "duration": 60, "hours": [None, win(960, 1260)]}],
        "travel": {"nodes": ["H", "P1", "P2", "P3"],
                   "minutes": [[0, 20, 35, 25], [20, 0, 15, 30], [35, 15, 0, 20], [25, 30, 20, 0]]},
        "constraints": {"ordering": [{"before": "P1", "after": "P3"}],
                        "max_leg_travel": 40, "min_rest": 60, "max_wait": None},
    }
    travel, errors, times = verify(data, [["P2", "P1"], ["P3"]])
    assert (travel, errors) == (120, []), errors
    assert times[0] == [("depart", 505, None), ("P2", 540, 600), ("P1", 675, 735), ("return", 755, None)]
    assert verify(data, [["P2"], ["P1", "P3"]])[1] == []  # rest absorbs the gap before P3 opens
    assert verify(data, [["P1", "P2"], ["P3"]])[1] == ["day 1: no departure/rest timing meets every window"]
    assert len(verify(data, [["P3"], ["P2", "P1"]])[1]) == 3  # order + two closed days
    assert verify(data, [["P2", "P1"], ["P3", "P3"]])[1] == ["P3 visited 2 times"]
    assert verify(data, [["P2", "P1", "P3"]])[1] == ["plan must be a list of 2 lists of POI ids"]


def _clock(m):
    return f"{m // 60:02d}:{m % 60:02d}"


def run_case(solution, name, verbose):
    """Solve one case, check the result and print it. Returns True if it passed."""
    data = json.loads((Path("input") / name).read_text(encoding="utf-8"))
    key_file = KEYS / name
    key = json.loads(key_file.read_text(encoding="utf-8")) if key_file.is_file() else None
    start = time.perf_counter()
    result = solution.solve(data)
    elapsed = f"{time.perf_counter() - start:7.3f}s"
    if result["solvable"] is None:
        print(f"{name}  {elapsed}  TIMEOUT (no plan found)")
        return False
    if not result["solvable"]:
        ok = bool(key) and not key["solvable"]
        print(f"{name}  {elapsed}  {'VALID' if ok else 'INVALID'}  reported no plan exists"
              + (f", answer key says solvable={key['solvable']}" if key else ", no answer key"))
        return ok
    travel, errors, timetable = verify(data, result["plan"])
    if key and not key["solvable"]:
        errors.append("answer key says no plan exists")
    print(f"{name}  {elapsed}  {'INVALID' if errors else 'VALID'}  travel {travel} (not scored)")
    for e in errors:
        print(f"    - {e}")
    if verbose and timetable:
        for d, day in enumerate(timetable):
            stops = [f"{s} {_clock(a)}" + (f"-{_clock(b)}" if b is not None else "") for s, a, b in day or []]
            print(f"    day {d + 1}: " + (" | ".join(stops) or "-"))
    return not errors


def main():
    import solution
    _self_check()
    verbose = "-v" in sys.argv
    names = [a for a in sys.argv[1:] if a != "-v"] or sorted(p.name for p in Path("input").glob("*.json"))
    passed = 0
    for name in names:
        if not (Path("input") / name).is_file():
            print(f"{name}  is not in input/, skipping")
            continue
        try:
            passed += run_case(solution, name, verbose)
        except Exception:
            print(f"{name}  raised:")
            traceback.print_exc()
    print(f"{passed}/{len(names)} passed")
    sys.exit(0 if passed == len(names) else 1)


if __name__ == "__main__":
    main()
