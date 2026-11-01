INF = float("inf")
DAY_END = 1440  # every day ends back at the hotel by 24:00
END = "END"  # domain value that closes the current day


def solve(data: dict):
  problem = build_csp_representation(data)
  plan = search(problem)
  # the search runs to the end, so no plan means none exists
  return {"id": data["id"], "solvable": plan is not None, "plan": plan}


def build_csp_representation(data: dict) -> dict:
  """Build the project-specific CSP representation.
  Variables are the positions of one trip sequence: n POI visits plus
  (days - 1) day breaks; each takes a POI id or END. Each constraint is a
  relation over the whole sequence. While the search fills positions left to
  right the unfilled ones are None, so a relation judges only the filled
  prefix: False once it breaks its rule, True while the rest could still work.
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

  def _run_end(day, d, legs, split):
    """Earliest and latest end of the day's last visit, or None. With no
    waiting, each run of visits between the departure and the rest block is
    fixed by its first start."""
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
    return t, t + hi - lo

  def day_windows(day, d, closed):
    """(rest taken, earliest end, latest end) of the day's last visit, one per
    place the rest block can go; empty if no timing works."""
    if any(pois[p]["hours"][d] == None for p in day):
      return []
    route = [hotel] + day + ([hotel] if closed else [])
    legs = [T[idx[a]][idx[b]] for a, b in zip(route, route[1:])]
    if any(leg > max_leg for leg in legs):
      return []
    # where the rest block can go: before day[s], or None for no rest (yet)
    if rest == None or len(day) < 2:
      splits = [None]
    else:
      splits = list(range(1, len(day))) + ([] if closed else [None])
    windows = ((s != None, _run_end(day, d, legs, s)) for s in splits)
    return [(taken, *w) for taken, w in windows if w != None]

  def day_end(day, d, closed):
    """Earliest time day d's last visit can end (0 for an empty day), or None
    if no timing works. closed: the day is finished, so it also needs its rest
    block and to get back by DAY_END."""
    if not day:
      return 0
    windows = day_windows(day, d, closed)
    if not windows:
      return None
    end = min(lo for _, lo, _ in windows)
    if closed and end + T[idx[day[-1]]][idx[hotel]] > DAY_END:
      return None
    return end

  def states(values):
    """What the rest of the search depends on: one (key, earliest end, latest
    end) per place today's rest block can go. The key is (day, POIs visited,
    where we are, one visit today, rest taken); the order of visits is not
    in it, so routes over the same POIs that end at the same place share it."""
    plan, _ = split_days(values)
    day, d = plan[-1], len(plan) - 1
    base = (d, frozenset(p for p_day in plan for p in p_day), day[-1] if day else hotel, len(day) == 1)
    if not day:
      return [(base + (False,), 0, 0)]
    return [(base + (taken,), lo, hi) for taken, lo, hi in day_windows(day, d, False)]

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

  def timing(*values):
    # every day: open, legs within max_leg_travel, windows met with no
    # waiting, the rest block, and back by DAY_END
    plan, full = split_days(values)
    return all(day_end(day, d, d < len(plan) - 1 or full) != None for d, day in enumerate(plan))

  def no_poi_left(*values):
    # forward checking from the POIs' side: every unvisited POI must still
    # have a day it can go on, today (if reachable before it closes) or later
    # shortcut: checks each POI alone, add a time-left check if cases still time out
    plan, full = split_days(values)
    if full:
      return True
    today = len(plan) - 1
    cur = plan[-1][-1] if plan[-1] else hotel
    end = day_end(plan[-1], today, False)
    if end == None:
      return True  # timing already rejects this prefix
    placed = {p for day in plan for p in day}
    for p in pois:
      if p in placed:
        continue
      hours = pois[p]["hours"]
      if any(hours[d] != None for d in range(today + 1, days)):
        continue
      h = hours[today]
      if h != None and max(end + T[idx[cur]][idx[p]], h["open"]) + pois[p]["duration"] <= h["close"]:
        continue
      return False
    return True

  constraints = [{"scope": scope, "rel": all_different}]
  for rule in cons["ordering"] or []:
    constraints.append({"scope": scope, "rel": ordering(rule["before"], rule["after"])})
  constraints.append({"scope": scope, "rel": timing})
  constraints.append({"scope": scope, "rel": no_poi_left})

  def domain_values(var):
    return domain

  def getAnswer(values):
    if values == None:
      return None
    return split_days([values[var] for var in variables])[0]

  return {
    "variables": variables,
    "domain_values": domain_values,
    "constraints": constraints,
    "split_days": split_days,
    "states": states,
    "getAnswer": getAnswer
  }


def search(problem: dict):
  """Run backtracking search with forward checking over the CSP.
  Returns the plan as per-day lists of POI ids, or None when no plan exists.
  """
  variables = problem["variables"]
  domain_values = problem["domain_values"]
  domain = {}
  constraints = problem["constraints"]
  states = problem["states"]
  dead = {}  # state key -> end ranges already shown to fail
  currGroups = {}
  currSections = {}
  currConstraints = {}

  # precompute currGroups: a POI used here is pruned from every later position,
  # and the full rule check runs on the next one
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
    return temp[0] # in order, not mrv: the rules only judge the filled prefix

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
    if len(assignment) == len(variables):
      return assignment
    # a partial plan fails exactly when all its states fail, and a state whose
    # end range sits inside one that failed under the same key fails too
    here = states([assignment.get(v) for v in variables])
    if all(any(a <= lo and hi <= b for a, b in dead.get(k, ())) for k, lo, hi in here):
      return None
    var = select_unassigned_variables(assignment)
    for value in domain[var]:
      if is_consistent(var, value, assignment):
        assignment[var] = value
        saved = {}
        for v in domain:
          saved[v] = list(domain[v])
        if forward_checking(var, assignment):
          result = backtrack(assignment)
          if result is not None:
            return result
        domain.update(saved)
        del assignment[var]
    for k, lo, hi in here:
      dead.setdefault(k, []).append((lo, hi))
    return None

  # Ensure node consistency
  for variable in variables:
    temp = []
    for val in domain_values(variable):
      if is_consistent(variable, val, {}):
        temp.append(val)
    domain.update({ variable : temp })

  return problem["getAnswer"](backtrack({}))
