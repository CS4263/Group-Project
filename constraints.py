"""The trip rules of docs/SCHEMA.md as CSP constraints, shared by solution.py
(to search for a plan) and verify.py (to check one).

A trip is one sequence of positions: every POI once, with END between days.
Each constraint is a relation over the whole sequence. While the solver
searches, positions fill left to right and the unfilled ones are None, so a
relation judges only the filled prefix: False once the prefix breaks its
rule, True while the rest could still work out.
"""

INF = float("inf")
DAY_END = 1440  # every day ends back at the hotel by 24:00
END = "END"  # domain value that closes the current day


def build(data: dict) -> dict:
  """The CSP for one instance: variables, domain and constraints, plus the
  helpers the solver and the verifier both use.

  - split_days(values) / join_days(plan): sequence <-> per-day routes
  - legal(a, b): travel time of leg a->b, INF if the rules never allow it
  - day_end(day, d, closed): earliest time the route can end its last visit
  - timetable(day, d): a finished day's earliest concrete schedule
  """
  days = data["meta"]["days"]
  nodes = data["travel"]["nodes"]
  hotel = nodes[0]
  idx = {node: i for i, node in enumerate(nodes)}
  T = data["travel"]["minutes"]
  pois = {p["id"]: p for p in data["pois"]}
  cons = data["constraints"]
  max_leg = cons["max_leg_travel"] if cons["max_leg_travel"] != None else INF
  rest = cons["min_rest"]
  # n POI visits plus (days - 1) day breaks; each takes a POI id or END
  variables = list(range(len(pois) + days - 1))
  domain = list(pois) + [END]
  scope = tuple(variables)

  def split_days(values):
    """The filled prefix as per-day routes, and whether it is complete."""
    full = None not in values
    prefix = values if full else values[:values.index(None)]
    plan = [[]]
    for value in prefix:
      if value == END:
        plan.append([])
      else:
        plan[-1].append(value)
    return plan, full

  def join_days(plan):
    """Per-day routes as one sequence, END between days."""
    values = []
    for d, day in enumerate(plan):
      values += ([END] if d else []) + day
    return values

  def legal(a, b):
    # a stop never leads to itself
    leg = T[idx[a]][idx[b]]
    return leg if a != b and leg <= max_leg else INF

  def _legs(day, closed):
    # legs[k] leads into day[k]; a closed day also has the leg back
    route = [hotel] + day + ([hotel] if closed else [])
    return [T[idx[a]][idx[b]] for a, b in zip(route, route[1:])]

  def _splits(day, closed):
    # where the rest block can go: before day[s], or None for no rest yet
    if rest == None or len(day) < 2:
      return [None]
    if closed:
      return range(1, len(day))
    return [None, *range(1, len(day))]  # rest may still come later today

  def _run_end(day, d, legs, split, visits=None):
    """When the day's last visit ends at the earliest, or None. With no
    waiting, each run of visits is fixed relative to its start s. When given,
    visits gets (poi, start, end) for each visit."""
    runs = [day[:split], day[split:]] if split else [day]
    t, i = 0, 0
    for r, run in enumerate(runs):
      off, lo, hi = 0, t + legs[i] + (rest if r else 0), INF
      for k, p in enumerate(run):
        if k:
          off += pois[run[k - 1]]["duration"] + legs[i + k]
        h = pois[p]["hours"][d]
        lo = max(lo, h["open"] - off)
        hi = min(hi, h["close"] - pois[p]["duration"] - off)
      if lo > hi:
        return None
      if visits is not None:
        s = lo
        for k, p in enumerate(run):
          s += legs[i + k] if k else 0
          visits.append((p, s, s + pois[p]["duration"]))
          s += pois[p]["duration"]
      t = lo + off + pois[run[-1]]["duration"]
      i += len(run)
    return t

  def day_end(day, d, closed):
    """Earliest time day d's last visit can end, or None if no timing works.
    closed: the day is finished, so it must also get back by DAY_END."""
    if not day:
      return 0
    if any(pois[p]["hours"][d] == None for p in day):
      return None
    legs = _legs(day, closed)
    if any(leg > max_leg for leg in legs):
      return None
    ends = [t for t in (_run_end(day, d, legs, s) for s in _splits(day, closed)) if t != None]
    if not ends or (closed and min(ends) + legs[-1] > DAY_END):
      return None
    return min(ends)

  def timetable(day, d):
    """Earliest schedule for finished day d, as [(stop, start, end), ...] from
    hotel departure to return, or None if no timing works."""
    if not day:
      return []
    end = day_end(day, d, True)
    if end == None:
      return None
    legs = _legs(day, True)
    for split in _splits(day, True):
      visits = []
      if _run_end(day, d, legs, split, visits) == end:
        break
    return [("depart", visits[0][1] - legs[0], None), *visits, ("return", end + legs[-1], None)]

  def _day_errors(day, d):
    # why finished day d breaks the timing rule, [] if it does not
    if day_end(day, d, True) != None:
      return []
    route = [hotel] + day + [hotel]
    errors = [f"day {d + 1}: {p} is closed" for p in day if pois[p]["hours"][d] == None]
    errors += [f"day {d + 1}: {a}->{b} takes {leg} > max_leg_travel {max_leg}"
               for a, b, leg in zip(route, route[1:], _legs(day, True)) if leg > max_leg]
    return errors or [f"day {d + 1}: no departure/rest timing meets every window"]

  # the constraints

  def all_different(*values):
    # with n + days - 1 positions, this means every POI exactly once
    visited = set()
    ends = 0
    for i in values:
      if i == None:
        continue
      if i == END:
        ends += 1
        if ends > days - 1:
          return False
      elif i in visited:
        return False
      else:
        visited.add(i)
    return True

  def ordering(before, after):
    def rel(*values):
      if after not in values:
        return True
      earlier = values[:values.index(after)]
      return before in earlier or None in earlier
    return rel

  passed = {}  # d -> the last finished route for day d that passed

  def timing(*values):
    # every day: open, legs within max_leg_travel, windows met with no
    # waiting, the rest block, and back by DAY_END. A search changes only the
    # last day or two, so finished days that already passed are not redone.
    plan, full = split_days(values)
    if len(plan) > days:
      return False
    for d, day in enumerate(plan):
      closed = d < len(plan) - 1 or full
      if closed and passed.get(d) == day:
        continue
      if day_end(day, d, closed) == None:
        return False
      if closed:
        passed[d] = day
    return True

  # name says what failed; explain, when present, gives the detail for a
  # complete sequence
  constraints = [{"name": "every POI visited exactly once", "scope": scope, "rel": all_different}]
  for rule in cons["ordering"] or []:
    a, b = rule["before"], rule["after"]
    constraints.append({"name": f"{a} must come before {b}", "scope": scope, "rel": ordering(a, b)})
  constraints.append({
    "name": "every day's timing works", "scope": scope, "rel": timing,
    "explain": lambda *values: [e for d, day in enumerate(split_days(values)[0])
                                for e in _day_errors(day, d)],
  })

  return {
    "variables": variables,
    "domain": domain,
    "constraints": constraints,
    "split_days": split_days,
    "join_days": join_days,
    "legal": legal,
    "day_end": day_end,
    "timetable": timetable,
  }
