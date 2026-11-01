"""Run solution.py on the cases in input/ and check every answer it gives.

Only the input file is used; the answer keys in output/ are never read.

- A returned plan passes if it meets every rule of docs/SCHEMA.md, with the
  constraints the case turns on. Any valid plan passes: travel is not scored.
- A "no plan exists" answer passes only if prove_infeasible() finds a proof
  from the input alone. If it finds none the answer is UNPROVEN and fails.

The rules are checked here with their own code, separate from the
solver's, so a mistake in the solver's rules is caught. _self_check() tests
the checker on the example from docs/SCHEMA.md.

Usage, from this folder:

    python verify.py                      # solve and check every case in input/
    python verify.py case_001.json -v     # named cases, printing the timetable

Each run also writes what it prints to logs/verify_<date>_<time>.log.
"""

import json
import signal
import sys
import time
import traceback
from collections import Counter
from pathlib import Path

DAY_END = 1440  # every day ends back at the hotel by 24:00
TIME_LIMIT = 60  # seconds per case; past this the case counts as TIMEOUT


def verify(data, plan):
    """Return (travel, errors, timetable). The plan is valid iff errors == [].
    timetable[d] is [(stop, start, end), ...] from hotel departure to return,
    or None for a day whose timing fails."""
    days = data["meta"]["days"]
    hours = {p["id"]: p["hours"] for p in data["pois"]}
    pois = set(hours)
    nodes = data["travel"]["nodes"]
    idx = {n: i for i, n in enumerate(nodes)}
    T = data["travel"]["minutes"]
    assert data["constraints"]["max_wait"] is None, "waiting rules are not supported"

    if not (isinstance(plan, list) and len(plan) == days and all(
            isinstance(day, list) and all(isinstance(p, str) for p in day) for day in plan)):
        return None, [f"plan must be a list of {days} lists of POI ids"], None
    count = Counter(p for day in plan for p in day)
    errors = [f"unknown POI {p}" for p in count if p not in pois]
    errors += [f"{p} visited {count[p]} times" for p in pois if count[p] != 1]
    if errors:
        return None, errors, None

    position = {p: (d, k) for d, day in enumerate(plan) for k, p in enumerate(day)}
    for rule in data["constraints"]["ordering"] or []:
        a, b = rule["before"], rule["after"]
        if position[a] >= position[b]:
            errors.append(f"{a} must come before {b}")

    max_leg = data["constraints"]["max_leg_travel"]
    timetable = []
    for d, day in enumerate(plan):
        route = [nodes[0]] + day + [nodes[0]]
        day_errors = [f"day {d + 1}: {p} is closed" for p in day if hours[p][d] is None]
        if max_leg is not None:
            for a, b in zip(route, route[1:]):
                if T[idx[a]][idx[b]] > max_leg:
                    day_errors.append(f"day {d + 1}: {a}->{b} takes {T[idx[a]][idx[b]]} > max_leg_travel {max_leg}")
        times = None if day_errors else _schedule(data, day, d)
        if not day_errors and times is None:
            day_errors.append(f"day {d + 1}: no departure/rest timing meets every window")
        errors += day_errors
        timetable.append(times)

    travel = sum(T[idx[a]][idx[b]] for day in plan for a, b in zip(nodes[:1] + day, day + nodes[:1]))
    return travel, errors, timetable


def _schedule(data, day, d):
    """Earliest timetable of one day's route, [(stop, start, end), ...] from
    hotel departure to return, or None if no timing meets every rule. With no
    waiting and no lingering, only the departure and the rest block can move,
    so each run of visits between them is fixed by its first start."""
    if not day:
        return []
    pois = {p["id"]: p for p in data["pois"]}
    nodes = data["travel"]["nodes"]
    idx = {n: i for i, n in enumerate(nodes)}
    T = data["travel"]["minutes"]
    rest = data["constraints"]["min_rest"]
    route = [nodes[0]] + day + [nodes[0]]
    legs = [T[idx[a]][idx[b]] for a, b in zip(route, route[1:])]  # legs[k] leads into route[k + 1]

    def run(first, last, earliest):
        # visits day[first:last], starting as early as possible but not before earliest
        offs, off = [], 0
        for k in range(first, last):
            if k > first:
                off += pois[day[k - 1]]["duration"] + legs[k]
            offs.append(off)
        start = max([earliest] + [pois[day[k]]["hours"][d]["open"] - o for k, o in zip(range(first, last), offs)])
        visits = [(day[k], start + o, start + o + pois[day[k]]["duration"]) for k, o in zip(range(first, last), offs)]
        return visits if all(e <= pois[p]["hours"][d]["close"] for p, _, e in visits) else None

    # the rest block, when the day needs one, goes before visit s
    splits = range(1, len(day)) if rest is not None and len(day) >= 2 else [len(day)]
    best = None
    for s in splits:
        visits = run(0, s, legs[0])  # leaving the hotel at 0 at the earliest
        if visits and s < len(day):
            second = run(s, len(day), visits[-1][2] + legs[s] + rest)
            visits = visits + second if second else None
        if visits and visits[-1][2] + legs[-1] <= DAY_END and (best is None or visits[-1][2] < best[-1][2]):
            best = visits
    if best is None:
        return None
    return [("depart", best[0][1] - legs[0], None), *best, ("return", best[-1][2] + legs[-1], None)]


def prove_infeasible(data):
    """Return a reason no valid plan can exist, or None if no proof is found.
    Every test is a necessary condition, so a returned reason is a proof. It
    works on start windows: win[p][d] = (lo, hi) bounds the start of p on day
    d, shrunk by the ordering rules until nothing changes."""
    days = data["meta"]["days"]
    pois = {p["id"]: p for p in data["pois"]}
    nodes = data["travel"]["nodes"]
    idx = {n: i for i, n in enumerate(nodes)}
    T = data["travel"]["minutes"]
    cons = data["constraints"]
    cap = cons["max_leg_travel"]
    rest = cons["min_rest"] or 0
    inf = float("inf")
    dur = {p: pois[p]["duration"] for p in pois}

    # shortest legal travel between any two nodes (the matrix need not obey
    # the triangle inequality, and max_leg_travel may forbid direct legs)
    legal = lambda a, b: T[idx[a]][idx[b]] if a != b and (cap is None or T[idx[a]][idx[b]] <= cap) else inf
    dist = {a: {b: 0 if a == b else legal(a, b) for b in nodes} for a in nodes}
    for k in nodes:
        for a in nodes:
            for b in nodes:
                dist[a][b] = min(dist[a][b], dist[a][k] + dist[k][b])
    min_in = {p: min(legal(a, p) for a in nodes) for p in pois}
    min_out = {p: min(legal(p, b) for b in nodes) for p in pois}

    win = {}
    for p in pois:
        win[p] = []
        for h in pois[p]["hours"]:
            if h is None:
                win[p].append(None)
                continue
            lo = max(h["open"], dist[nodes[0]][p])  # leave the hotel at 0 at the earliest
            hi = min(h["close"], DAY_END - dist[p][nodes[0]]) - dur[p]
            win[p].append((lo, hi) if lo <= hi else None)
        if min_in[p] == inf or min_out[p] == inf:
            return f"{p} has no leg in or out within max_leg_travel"

    def days_of(p):
        return [d for d in range(days) if win[p][d]]

    changed = True
    while changed:
        changed = False
        for p in pois:
            if not days_of(p):
                return f"{p} has no day on which a visit fits its window" + (
                    " and the ordering rules" if cons["ordering"] else "")
        for rule in cons["ordering"] or []:
            a, b = rule["before"], rule["after"]
            if a == b:
                return f"{a} must come before itself"
            da, db = days_of(a), days_of(b)
            for d in db:  # b on day d needs a earlier that day or on an earlier day
                if da[0] < d:
                    continue
                lo, hi = win[b][d]
                new = (max(lo, win[a][d][0] + dur[a] + dist[a][b]), hi) if win[a][d] else None
                if new and new[0] > new[1]:
                    new = None
                if new != win[b][d]:
                    win[b][d], changed = new, True
            for d in da:  # a on day d needs b later that day or on a later day
                if db and db[-1] > d:
                    continue
                lo, hi = win[a][d]
                new = (lo, min(hi, win[b][d][1] - dist[a][b] - dur[a])) if win[b][d] else None
                if new and new[0] > new[1]:
                    new = None
                if new != win[a][d]:
                    win[a][d], changed = new, True

    # two POIs that fit in neither order on any day both can use can never
    # share a day; more such POIs than days is a pigeonhole contradiction
    fits = lambda a, b, d: win[a][d][0] + dur[a] + dist[a][b] <= win[b][d][1]
    apart = {p: set() for p in pois}
    for a in pois:
        for b in pois:
            if a < b and not any(win[a][d] and win[b][d] and (fits(a, b, d) or fits(b, a, d))
                                 for d in range(days)):
                apart[a].add(b)
                apart[b].add(a)
    clique = _max_clique(apart)
    if len(clique) > days:
        return (f"{', '.join(sorted(clique))} pairwise can never share a day, "
                f"but there are only {days} day(s)")

    # time: every visit needs its length plus a leg into it
    need = sum(dur[p] + min_in[p] for p in pois)
    if need > days * DAY_END:
        return f"visits plus their shortest incoming legs need {need} > {days * DAY_END} minutes"
    # POIs that can only go on day d and whose windows lie inside [start, end]
    # must fit there, legs between them included
    for d in range(days):
        only = [p for p in pois if days_of(p) == [d]]
        for start in {win[p][d][0] for p in only}:
            for end in {win[p][d][1] + dur[p] for p in only}:
                group = [p for p in only if win[p][d][0] >= start and win[p][d][1] + dur[p] <= end]
                if len(group) < 2:
                    continue
                legs = sorted(min_in[p] for p in group)[:-1]  # the first leg can come before start
                need = sum(dur[p] for p in group) + sum(legs)
                if need > end - start:
                    return (f"day {d + 1}: {', '.join(group)} can only go that day, within "
                            f"{_clock(start)}-{_clock(end)}, and need {need} > {end - start} minutes")
    return None


def _max_clique(adj):
    """Largest set of nodes that are all adjacent to each other (Bron-Kerbosch)."""
    best = set()

    def grow(clique, cand, done):
        nonlocal best
        if not cand and not done:
            if len(clique) > len(best):
                best = clique
            return
        if len(clique) + len(cand) <= len(best):
            return
        pivot = max(cand | done, key=lambda v: len(adj[v] & cand))
        for v in list(cand - adj[pivot]):
            grow(clique | {v}, cand & adj[v], done & adj[v])
            cand = cand - {v}
            done = done | {v}

    grow(set(), set(adj), set())
    return best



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
    short = dict(data, constraints=dict(data["constraints"], max_leg_travel=30))
    assert verify(short, [["P2", "P1"], ["P3"]])[1] == ["day 1: H->P2 takes 35 > max_leg_travel 30"]
    assert prove_infeasible(data) is None
    data["constraints"]["ordering"].append({"before": "P3", "after": "P1"})
    assert prove_infeasible(data) is not None  # P1 and P3 now form a cycle


def _clock(m):
    return f"{m // 60:02d}:{m % 60:02d}"


def _time_up(signum, frame):
    raise TimeoutError


def run_case(solution, name, verbose):
    """Solve one case, check the result and print it. Returns True if it passed."""
    data = json.loads((Path("input") / name).read_text(encoding="utf-8"))
    start = time.perf_counter()
    # shortcut: signal.alarm is Unix-only, switch to a subprocess if run on Windows
    signal.signal(signal.SIGALRM, _time_up)
    signal.alarm(TIME_LIMIT)
    try:
        result = solution.solve(data)
    except TimeoutError:
        result = {"solvable": None}
    finally:
        signal.alarm(0)
    elapsed = f"{time.perf_counter() - start:7.3f}s"
    if result["solvable"] is None:
        print(f"{name}  {elapsed}  TIMEOUT (no plan found)")
        return False
    if not result["solvable"]:
        reason = prove_infeasible(data)
        print(f"{name}  {elapsed}  {'VALID' if reason else 'UNPROVEN'}  reported no plan exists")
        print(f"    - " + (reason or "the checker found no proof that no plan exists"))
        return reason is not None
    travel, errors, timetable = verify(data, result["plan"])
    print(f"{name}  {elapsed}  {'INVALID' if errors else 'VALID'}  travel {travel}")
    for e in errors:
        print(f"    - {e}")
    if verbose and timetable:
        for d, day in enumerate(timetable):
            stops = [f"{s} {_clock(a)}" + (f"-{_clock(b)}" if b is not None else "") for s, a, b in day or []]
            print(f"    day {d + 1}: " + (" | ".join(stops) or "-"))
    return not errors


class _Tee:
    """Writes to the terminal and the log file at once."""
    def __init__(self, *files):
        self.files = files

    def write(self, text):
        for f in self.files:
            f.write(text)

    def flush(self):
        for f in self.files:
            f.flush()


def main():
    # import solution
    import opt_solution
    solution = opt_solution
    _self_check()
    log = Path("logs") / time.strftime("verify_%Y%m%d_%H%M%S.log")
    log.parent.mkdir(exist_ok=True)
    sys.stdout = _Tee(sys.__stdout__, log.open("w", encoding="utf-8", buffering=1))
    print(f"logging to {log}")
    verbose = "-v" in sys.argv
    names = [a for a in sys.argv[1:] if a != "-v"] or sorted(p.name for p in Path("input").glob("*.json"))
    passed = 0
    found = [n for n in names if (Path("input") / n).is_file()]
    for name in sorted(set(names) - set(found)):
        print(f"{name}  is not in input/, skipping")
    for i, name in enumerate(found, 1):
        print(f"[{i}/{len(found)}] solving {name} ...", flush=True)
        try:
            passed += run_case(solution, name, verbose)
        except Exception:
            print(f"{name}  raised:")
            traceback.print_exc(file=sys.stdout)
        sys.stdout.flush()
    print(f"{passed}/{len(names)} passed")
    sys.exit(0 if passed == len(names) else 1)


if __name__ == "__main__":
    main()
