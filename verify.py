"""Run solution.py on the cases in input/ and check every answer it gives.

Only the input file is used; the answer keys in output/ are never read.

- A returned plan passes if it meets every constraint in constraints.py, the
  rules of docs/SCHEMA.md that solution.py also searches with. Any valid plan
  passes: travel is not scored.
- A "no plan exists" answer passes only if prove_infeasible() finds a proof
  from the input alone. If it finds none the answer is UNPROVEN and fails.

Since the solver and this checker share constraints.py, a mistake in a rule
there would not be caught here. _self_check() tests those rules on the
example from docs/SCHEMA.md.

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

from constraints import DAY_END, build


def verify(data, plan):
    """Return (travel, errors, timetable). The plan is valid iff errors == [].
    timetable[d] is [(stop, start, end), ...] from hotel departure to return,
    or None for a day whose timing fails."""
    days = data["meta"]["days"]
    pois = {p["id"] for p in data["pois"]}
    nodes = data["travel"]["nodes"]
    idx = {n: i for i, n in enumerate(nodes)}
    T = data["travel"]["minutes"]
    assert data["constraints"]["max_wait"] is None, "waiting rules are not supported"

    # the plan must fill every position of the CSP with a known POI, each
    # once, before the constraints can judge it
    if not (isinstance(plan, list) and len(plan) == days and all(
            isinstance(day, list) and all(isinstance(p, str) for p in day) for day in plan)):
        return None, [f"plan must be a list of {days} lists of POI ids"], None
    count = Counter(p for day in plan for p in day)
    errors = [f"unknown POI {p}" for p in count if p not in pois]
    errors += [f"{p} visited {count[p]} times" for p in pois if count[p] != 1]
    if errors:
        return None, errors, None

    csp = build(data)
    values = csp["join_days"](plan)
    for c in csp["constraints"]:
        args = [values[v] for v in c["scope"]]
        if not c["rel"](*args):
            detail = c["explain"](*args) if "explain" in c else []
            errors += detail or [c["name"]]

    hotel = [nodes[0]]
    travel = sum(T[idx[a]][idx[b]] for day in plan for a, b in zip(hotel + day, day + hotel))
    timetable = [csp["timetable"](day, d) for d, day in enumerate(plan)]
    return travel, errors, timetable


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


def run_case(solution, name, verbose):
    """Solve one case, check the result and print it. Returns True if it passed."""
    data = json.loads((Path("input") / name).read_text(encoding="utf-8"))
    start = time.perf_counter()
    result = solution.solve(data)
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
