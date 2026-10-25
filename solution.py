import random
import time

INF = float("inf")
TIME_LIMIT = 300  # seconds; past this, give up and report unknown
FIRST_RESTART = 1000  # nodes per restart at first; grows 1.5x every three restarts
END = "END"  # domain value that closes the current day


def solve(data: dict):
  problem = build_csp_representation(data)
  plan, complete = search(problem)
  return {
    "id": data["id"],
    # None = unknown: the time limit hit before a plan was found
    "solvable": True if plan else (False if complete else None),
    "plan": plan,
  }


def build_csp_representation(data: dict) -> dict:
  """Build the project-specific CSP representation.
  Variables are the positions of the trip sequence: n POI visits plus
  (days - 1) day breaks. Each position takes a POI id or END.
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
  variables = [i for i in range(len(pois) + days - 1)]
  constraints = []
  domain = list(pois) + [END]

  # lower bounds on travel, for the capacity check: min_in[p] is the shortest
  # allowed leg into p, min_out[a] the shortest allowed leg out of a
  def _legal(a, b):
    leg = T[idx[a]][idx[b]]
    return leg if a != b and leg <= max_leg else INF
  min_in = {p: min(_legal(a, p) for a in nodes) for p in pois}
  min_out = {a: min(_legal(a, b) for b in pois) for a in nodes}
  min_dur = min(p["duration"] for p in pois.values())
  # open_days[p]: days on which p is open; span[d]: from the earliest open to
  # the latest close of any POI on day d
  open_days = {p: [d for d in range(days) if pois[p]["hours"][d] != None] for p in pois}
  span, latest = [], []
  for d in range(days):
    hours = [pois[p]["hours"][d] for p in pois if pois[p]["hours"][d] != None]
    latest.append(max((h["close"] for h in hours), default=0))
    span.append(latest[-1] - min((h["open"] for h in hours), default=0))
  # the first visit's leg is before its open, so it is outside the span
  slack = [max((min_in[p] for p in pois if d in open_days[p]), default=0) for d in range(days)]
  # time a whole day can give visits: a day with 2 or more visits also holds
  # the rest block, and a day with one visit holds at most the largest one
  largest = max(p["duration"] + min_in[i] for i, p in pois.items())
  fresh = [max(span[d] + slack[d] - (rest or 0), largest) for d in range(days)]

  # clash[d][p]: POIs that cannot share day d with p, because neither visiting
  # order fits both windows even with the shortest possible gap between them
  def _fits_after(p, q, d):
    hp, hq = pois[p]["hours"][d], pois[q]["hours"][d]
    gap = min(_legal(p, q), min_out[p] + min_dur + min_in[q])
    return hp["open"] + pois[p]["duration"] + gap + pois[q]["duration"] <= hq["close"]
  clash = [{p: set() for p in pois} for d in range(days)]
  for d in range(days):
    here = [p for p in pois if d in open_days[p]]
    for p in here:
      for q in here:
        if p < q and not _fits_after(p, q, d) and not _fits_after(q, p, d):
          clash[d][p].add(q)
          clash[d][q].add(p)
  # never[p]: POIs that cannot share any day with p; its maximal cliques each
  # need one day per member
  never = {}
  for p in pois:
    shared = {q: [d for d in open_days[p] if d in open_days[q]] for q in pois if q != p}
    never[p] = {q for q, ds in shared.items() if ds and all(q in clash[d][p] for d in ds)}
  cliques = []
  def _cliques(r, p_set, x_set):
    if not p_set and not x_set:
      if len(r) > 1:
        cliques.append(r)
      return
    pivot = max(p_set | x_set, key=lambda u: len(never[u] & p_set))
    for v in list(p_set - never[pivot]):
      _cliques(r + [v], p_set & never[v], x_set & never[v])
      p_set = p_set - {v}
      x_set = x_set | {v}
  _cliques([], set(pois), set())

  def domain_values(var):
    return domain

  def _all_different(*values):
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

  def _ordering_constraint(before, after):
    def rel(*values):
      if after not in values:
        return True
      earlier = values[:values.index(after)]
      return before in earlier or None in earlier
    return rel

  def _run_end(day, d, legs, split):
    # with no waiting, each run of visits is fixed relative to its start s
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
      t = lo + off + pois[run[-1]]["duration"]
      i += len(run)
    return t

  def _day_end(day, d, closed):
    # earliest time day d's last visit can end, or None if no timing works
    if not day:
      return 0
    if any(pois[p]["hours"][d] == None for p in day):
      return None
    route = [hotel] + day + ([hotel] if closed else [])
    legs = [T[idx[a]][idx[b]] for a, b in zip(route, route[1:])]
    if any(leg > max_leg for leg in legs):
      return None
    if rest == None or len(day) < 2:
      splits = [None]
    elif closed:
      splits = range(1, len(day))
    else:
      splits = [None, *range(1, len(day))]  # rest may still come later today
    ends = [t for t in (_run_end(day, d, legs, s) for s in splits) if t != None]
    if not ends or (closed and min(ends) + legs[-1] > 1440):
      return None
    return min(ends)

  def _split_days(values):
    # the assigned prefix as per-day routes, and whether it is complete
    full = None not in values
    prefix = values if full else values[:values.index(None)]
    plan = [[]]
    for value in prefix:
      if value == END:
        plan.append([])
      else:
        plan[-1].append(value)
    return plan, full

  def _timing(*values):
    plan, full = _split_days(values)
    if len(plan) > days:
      return False
    # positions are filled in order, so earlier days were checked already
    for d in range(max(0, len(plan) - 2), len(plan)):
      if _day_end(plan[d], d, d < len(plan) - 1 or full) == None:
        return False
    return True

  def _capacity(*values):
    """Every POI not placed yet needs a day it can still go on, and the visits
    plus the shortest legs into them must fit the time left on those days.
    Checked for every set S of remaining days against the POIs that can only
    go on days in S (Hall's condition)."""
    plan, full = _split_days(values)
    if full or len(plan) > days:
      return True
    today = len(plan) - 1
    cur = plan[-1][-1] if plan[-1] else hotel
    end = _day_end(plan[-1], today, False)
    if end == None:
      return False
    # a started day may have had its rest already, so it is not charged
    cap = {d: fresh[d] for d in range(today, days)}
    if plan[-1]:
      cap[today] = latest[today] - end
    placed = {p for day in plan for p in day}
    demand, masks = {}, {}
    for p in pois:
      if p in placed:
        continue
      mask = 0
      for d in open_days[p]:
        if d > today:
          mask |= 1 << d
        elif d == today:
          h = pois[p]["hours"][d]
          arrive = end + min(_legal(cur, p), min_out[cur] + min_dur + min_in[p])
          if arrive + pois[p]["duration"] <= h["close"] and not clash[d][p] & set(plan[-1]):
            mask |= 1 << d
      if mask == 0:
        return False
      masks[p] = mask
      demand[mask] = demand.get(mask, 0) + pois[p]["duration"] + min_in[p]
    for S in range(1, 1 << days):
      if S & ((1 << today) - 1):
        continue
      need = sum(w for mask, w in demand.items() if mask & ~S == 0)
      if need > sum(cap[d] for d in cap if S >> d & 1):
        return False
    # POIs that cannot share a day need a different day each
    for clique in cliques:
      left = [masks[p] for p in clique if p in masks]
      if len(left) < 2:
        continue
      union = 0
      for m in left:
        union |= m
      if len(left) > bin(union).count("1"):
        return False
      for S in range(1, union):
        if S & ~union == 0 and sum(1 for m in left if m & ~S == 0) > bin(S).count("1"):
          return False
    return True

  # populate constraints
  constraints.append({"scope": tuple(variables), "rel": _all_different})
  for rule in cons["ordering"] or []:
    constraints.append({"scope": tuple(variables), "rel": _ordering_constraint(rule["before"], rule["after"])})
  constraints.append({"scope": tuple(variables), "rel": _timing})
  constraints.append({"scope": tuple(variables), "rel": _capacity})

  def order_values(values, candidates, restart, rng):
    """Fail first, earliest close today, then nearest; END goes last. No one
    order suits every case, so restarts rotate between counting all open
    days left, only flagging POIs on their last open day, and ignoring days
    left. From the second round on, random noise scales each distance."""
    plan, _ = _split_days(values)
    today = len(plan) - 1
    cur = plan[-1][-1] if plan[-1] else hotel
    style = restart % 3
    noisy = restart >= 3
    noise = (lambda: rng.uniform(0.5, 1.5)) if noisy else (lambda: 1)
    # close times only differ much when windows vary, as close-first assumes
    shift = (lambda: rng.uniform(0, 30)) if noisy and style == 2 else (lambda: 0)
    def key(v):
      if v == END:
        return (INF,)
      h = pois[v]["hours"][today]
      left = sum(1 for d in open_days[v] if d >= today)
      first = (left, left > 1, 0)[style]
      return (first, (h["close"] if h else INF) + shift(), T[idx[cur]][idx[v]] * noise())
    return sorted(candidates, key=key)

  def state_key(values):
    # what the rest of the search depends on: the POIs placed on earlier days
    # (a closed day only matters through its set) and today's route
    plan, _ = _split_days(values)
    return frozenset(p for day in plan[:-1] for p in day), tuple(plan[-1])

  def getAnswer(values):
    if values == None:
      return None
    res = [[]]
    for var in variables:
      if values[var] == END:
        res.append([])
      else:
        res[-1].append(values[var])
    return res
  return {
    "variables": variables,
    "domain_values": domain_values,
    "constraints": constraints,
    "order_values": order_values,
    "state_key": state_key,
    "getAnswer": getAnswer
  }


def search(problem: dict):
  """Run backtracking search with forward checking until the first plan that
  meets every constraint. Returns (plan, complete). plan is None when no plan
  was found; complete is False when the time limit stopped the search early.
  Restarts with a growing node budget and a reshuffled value order, so one
  bad early choice cannot trap the whole run.
  """
  variables = problem["variables"]
  domain_values = problem["domain_values"]
  domain = {}
  constraints = problem["constraints"]
  order_values = problem["order_values"]
  state_key = problem["state_key"]
  deadline = time.monotonic() + TIME_LIMIT
  dead = set()  # state keys already shown to lead to no plan; kept across restarts
  rng = random.Random(0)
  budget = [0, False]  # nodes left in this restart, whether it has run out
  currGroups = {}
  currSections = {}
  currConstraints = {}
  # precompute currGroups: assigning a position prunes every later position,
  # and the timing check runs on the next one
  for curr in variables:
    currSections.update({ curr : {curr + 1} })
    currGroups.update({ curr : set(variables[curr + 1:]) })
  # precompute currConstraints
  for curr in variables:
    temp = []
    for constraint in constraints:
      if curr in constraint["scope"]:
        temp.append(constraint)
    currConstraints.update({ curr : temp })

  def is_consistent(variable, value, assignment):
    assignment.update({variable: value})
    for constraint in currConstraints[variable]:
      scope = constraint["scope"]
      rel = constraint["rel"]
      if not rel(*(assignment.get(v) for v in scope)):
        del assignment[variable]
        return False

    del assignment[variable]
    return True

  def select_unassigned_variables(assignment):
    temp = []
    for v in variables:
      if v not in assignment:
        temp.append(v)
    return temp[0] # positions go in order: timing depends on the whole prefix

  def forward_checking(curr, assignment):
    curr_val = assignment[curr]
    for var in currGroups[curr]:
      if var not in assignment:
        temp = []
        for val in domain[var]:
          if val == curr_val and val != END:
            continue
          if var in currSections[curr] and not is_consistent(var, val, assignment):
            continue
          temp.append(val)
        if len(temp) == 0:
          return False
        domain[var] = temp
    return True

  def backtrack(assignment):
    """Returns the first complete assignment below this one, or None."""
    if time.monotonic() > deadline:
      raise TimeoutError
    if len(assignment) == len(variables):
      return dict(assignment)
    values = [assignment.get(v) for v in variables]
    key = state_key(values)
    if key in dead:
      return None
    budget[0] -= 1
    if budget[0] < 0:
      budget[1] = True
      return None
    var = select_unassigned_variables(assignment)
    for value in order_values(values, domain[var], restart[0], rng):
      if is_consistent(var, value, assignment):
        assignment[var] = value
        saved = {}
        for v in domain:
          saved[v] = list(domain[v])
        result = backtrack(assignment) if forward_checking(var, assignment) else None
        domain.update(saved)
        del assignment[var]
        if result != None or budget[1]:
          return result
    dead.add(key)
    return None

  # Ensure node consistency
  for variable in variables:
    temp = []
    for val in domain_values(variable):
      if is_consistent(variable, val, {}):
        temp.append(val)
    domain.update({ variable : temp })

  restart = [0]
  limit = FIRST_RESTART
  try:
    while True:
      budget[:] = [limit, False]
      result = backtrack({})
      if result != None or not budget[1]:
        complete = True
        break
      restart[0] += 1
      if restart[0] % 3 == 0:
        limit = int(limit * 1.5)
  except TimeoutError:
    result, complete = None, False
  return problem["getAnswer"](result), complete
