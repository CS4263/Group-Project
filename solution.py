import time

INF = float("inf")
TIME_LIMIT = 10  # seconds; past this, return the best plan so far
END = "END"  # domain value that closes the current day


def solve(data: dict):
  problem = build_csp_representation(data)
  best_travel, plan, optimal = search(problem)
  return {
    "id": data["id"],
    # None = unknown: timed out before finding any plan
    "solvable": True if plan else (False if optimal else None),
    "optimal": optimal,
    "planted_plan": plan,
    "best_travel": best_travel,
  }


def build_csp_representation(data: dict) -> dict:
  """Variables are the positions of the trip sequence: n POI visits plus
  (days - 1) day breaks. Each position takes a POI id or END. Time windows,
  ordering, max leg and min rest depend on the whole prefix, so search
  checks them incrementally instead of through generic scope/rel pairs.
  """
  days = data["meta"]["days"]
  nodes = data["travel"]["nodes"]
  idx = {node: i for i, node in enumerate(nodes)}  # hotel is 0
  pois = [idx[p["id"]] for p in data["pois"]]
  dur = [0] * len(nodes)
  hours = [[None] * days for _ in nodes]
  for p in data["pois"]:
    dur[idx[p["id"]]] = p["duration"]
    hours[idx[p["id"]]] = [(h["open"], h["close"]) if h else None for h in p["hours"]]
  preds = {p: set() for p in pois}
  cons = data["constraints"]
  for rule in cons["ordering"] or []:
    preds[idx[rule["after"]]].add(idx[rule["before"]])

  variables = list(range(len(pois) + days - 1))
  domain = [p["id"] for p in data["pois"]] + [END]

  return {
    "variables": variables,
    "domain_values": lambda var: domain,
    "constraints": cons,
    "days": days,
    "nodes": nodes,
    "pois": pois,
    "T": data["travel"]["minutes"],
    "dur": dur,
    "hours": hours,
    "preds": preds,
    "max_leg": cons["max_leg_travel"] if cons["max_leg_travel"] is not None else INF,
    "rest": cons["min_rest"],
  }


def search(problem: dict, time_limit=TIME_LIMIT):
  """Depth-first branch and bound over the positions of the sequence.

  Timing per day: with no waiting, every visit in a run of consecutive
  visits is fixed relative to the run's first start time s, so each run keeps
  an interval [lo, hi] of feasible s. The rest block (if min_rest is on)
  starts a new run; the earlier run is collapsed to its earliest finish,
  which dominates any later choice.

  Returns (best_travel, plan, optimal). plan is None when no valid plan was
  found; optimal is False when the time limit stopped the search early.
  """
  days, T, dur, hours = problem["days"], problem["T"], problem["dur"], problem["hours"]
  pois, preds, nodes = problem["pois"], problem["preds"], problem["nodes"]
  max_leg, rest = problem["max_leg"], problem["rest"]
  deadline = time.monotonic() + time_limit

  # Lower bound: every unvisited POI still needs one incoming and one outgoing
  # leg. Only count legs q -> p that some day's windows allow.
  def leg_ok(q, p):
    if q == 0 or p == 0:
      return True
    return any(hq and hp and hq[0] + dur[q] + T[q][p] <= hp[1] - dur[p]
               for hq, hp in zip(hours[q], hours[p]))
  nodes_all = [0] + pois
  min_in = {p: min((T[q][p] for q in nodes_all if q != p and leg_ok(q, p)), default=INF) for p in pois}
  min_out = {p: min((T[p][q] for q in nodes_all if q != p and leg_ok(p, q)), default=INF) for p in pois}
  min_home = min(T[p][0] for p in pois) if pois else 0
  bit = {p: 1 << i for i, p in enumerate(pois)}

  unvisited = set(pois)
  plan = [[] for _ in range(days)]
  best = [INF, None]
  nodes_seen = [0]
  # Dominance memo: same day, stop, visited set and rest state, with no less
  # travel and no wider window of finish times, cannot do better.
  # ponytail: unbounded memory (GBs on 3-day cases); the time limit caps it.
  seen = {}

  def day_can_close(cur, lo, off, count, rest_used):
    if cur == 0:
      return True
    return (T[cur][0] <= max_leg
            and lo + off + dur[cur] + T[cur][0] <= 1440
            and (rest is None or count < 2 or rest_used))

  def dfs(d, cur, lo, hi, off, rest_used, count, travel, mask, b_in, b_out):
    nodes_seen[0] += 1
    if nodes_seen[0] % 10000 == 0 and time.monotonic() > deadline:
      raise TimeoutError
    if cur:
      lb = max(b_in + min_home, b_out + min_out[cur])
    else:
      lb = max(b_in, b_out)
    if travel + lb >= best[0]:
      return
    earliest_end = lo + off + dur[cur] if cur else 0

    # Forward checking: each unvisited POI must still fit today or on a later day.
    for p in unvisited:
      h = hours[p][d]
      if h and earliest_end + T[cur][p] + dur[p] <= h[1]:
        continue
      if not any(hours[p][d2] for d2 in range(d + 1, days)):
        return

    if not unvisited:
      if day_can_close(cur, lo, off, count, rest_used) and travel + T[cur][0] < best[0]:
        best[0] = travel + T[cur][0]
        best[1] = [[nodes[i] for i in day] for day in plan]
      return

    latest_end = hi + off + dur[cur] if cur else 0
    entries = seen.setdefault((d, cur, mask, rest_used, min(count, 2)), [])
    for t, e_lo, e_hi in entries:
      if t <= travel and e_lo <= earliest_end and e_hi >= latest_end:
        return
    entries.append((travel, earliest_end, latest_end))

    candidates = sorted(
      (p for p in unvisited if hours[p][d] and preds[p].isdisjoint(unvisited)),
      key=lambda p: T[cur][p])
    for p in candidates:
      leg = T[cur][p]
      if leg > max_leg:
        continue
      open_, close = hours[p][d]
      if cur == 0:
        options = [(max(open_, leg), close - dur[p], 0, False)]
      else:
        off2 = off + dur[cur] + leg
        options = [(max(lo, open_ - off2), min(hi, close - dur[p] - off2), off2, rest_used)]
        if rest is not None and not rest_used:
          options.append((max(open_, earliest_end + leg + rest), close - dur[p], 0, True))
      unvisited.remove(p)
      plan[d].append(p)
      for lo2, hi2, off2, rest2 in options:
        if lo2 <= hi2:
          dfs(d, p, lo2, hi2, off2, rest2, count + 1, travel + leg,
              mask | bit[p], b_in - min_in[p], b_out - min_out[p])
      plan[d].pop()
      unvisited.add(p)

    # END: close today and start the next one.
    if d < days - 1 and day_can_close(cur, lo, off, count, rest_used):
      dfs(d + 1, 0, 0, INF, 0, False, 0, travel + (T[cur][0] if cur else 0),
          mask, b_in, b_out)

  try:
    dfs(0, 0, 0, INF, 0, False, 0, 0, 0, sum(min_in.values()), sum(min_out.values()))
    optimal = True
  except TimeoutError:
    optimal = False
  return best[0] if best[1] else None, best[1], optimal
