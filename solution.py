import time

INF = float("inf")
TIME_LIMIT = 3600  # seconds; past this, return the best plan so far
END = "END"  # domain value that closes the current day


def solve(data: dict):
  problem = build_csp_representation(data)
  plan, best_travel, optimal = search(problem)
  return {
    "id": data["id"],
    # None = unknown: timed out before finding any plan
    "solvable": True if plan else (False if optimal else None),
    "optimal": optimal,
    "planted_plan": plan,
    "best_travel": best_travel,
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

  def _timing(*values):
    full = None not in values
    prefix = values if full else values[:values.index(None)]
    plan = [[]]
    for value in prefix:
      if value == END:
        plan.append([])
      else:
        plan[-1].append(value)
    if len(plan) > days:
      return False
    # positions are filled in order, so earlier days were checked already
    end = 0
    for d in range(max(0, len(plan) - 2), len(plan)):
      end = _day_end(plan[d], d, d < len(plan) - 1 or full)
      if end == None:
        return False
    # every POI not placed yet must still fit today or open on a later day
    d = len(plan) - 1
    cur = plan[-1][-1] if plan[-1] else hotel
    placed = set(prefix)
    for p in pois:
      if p in placed or any(pois[p]["hours"][d + 1:]):
        continue
      h = pois[p]["hours"][d]
      if h == None or end + T[idx[cur]][idx[p]] + pois[p]["duration"] > h["close"]:
        return False
    return True

  # populate constraints
  constraints.append({"scope": tuple(variables), "rel": _all_different})
  for rule in cons["ordering"] or []:
    constraints.append({"scope": tuple(variables), "rel": _ordering_constraint(rule["before"], rule["after"])})
  constraints.append({"scope": tuple(variables), "rel": _timing})

  def leg(a, b):
    a = hotel if a in (None, END) else a
    b = hotel if b in (None, END) else b
    return T[idx[a]][idx[b]]

  def getTravel(values):
    total, cur = 0, END
    for value in values:
      if value == None:
        return total
      total += leg(cur, value)
      cur = value
    return total + leg(cur, END)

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
    "leg": leg,
    "getTravel": getTravel,
    "getAnswer": getAnswer
  }


def search(problem: dict):
  """Run backtracking search over the CSP with branch and bound on travel.
  Returns (plan, best_travel, optimal). plan is None when no valid plan was
  found; optimal is False when the time limit stopped the search early.
  """
  variables = problem["variables"]
  domain_values = problem["domain_values"]
  domain = {}
  constraints = problem["constraints"]
  leg = problem["leg"]
  getTravel = problem["getTravel"]
  deadline = time.monotonic() + TIME_LIMIT
  best = [INF, None]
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
    if time.monotonic() > deadline:
      raise TimeoutError
    travel = getTravel([assignment.get(v) for v in variables])
    if travel >= best[0]:
      return
    if len(assignment) == len(variables):
      best[:] = [travel, dict(assignment)]
      return
    var = select_unassigned_variables(assignment)
    prev = assignment.get(var - 1)
    # nearest POI first, END last
    for value in sorted(domain[var], key=lambda v: INF if v == END else leg(prev, v)):
      if is_consistent(var, value, assignment):
        assignment[var] = value
        saved = {}
        for v in domain:
          saved[v] = list(domain[v])
        if forward_checking(var, assignment):
          backtrack(assignment)
        domain.update(saved)
        del assignment[var]

  # Ensure node consistency
  for variable in variables:
    temp = []
    for val in domain_values(variable):
      if is_consistent(variable, val, {}):
        temp.append(val)
    domain.update({ variable : temp })

  try:
    backtrack({})
    optimal = True
  except TimeoutError:
    optimal = False
  if best[1] == None:
    return None, None, optimal
  return problem["getAnswer"](best[1]), best[0], optimal
