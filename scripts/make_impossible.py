"""Build input/impossible_NNN.json and output/impossible_NNN.json.

Each case copies a solvable case and plants one conflict. The asserts check
the short argument that makes each conflict impossible on its own.
"""
import copy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(case):
  return json.loads((ROOT / f"input/case_{case:03d}.json").read_text())


def free_pois(d, k):
  """First k POIs not named in any ordering rule."""
  used = {x for r in d["constraints"]["ordering"] or [] for x in (r["before"], r["after"])}
  return [p for p in d["pois"] if p["id"] not in used][:k]


def T(d, a, b):
  n = d["travel"]["nodes"]
  return d["travel"]["minutes"][n.index(a["id"])][n.index(b["id"])]


def win(o, c):
  return {"open": o, "close": c}


def add_rule(d, a, b):
  d["constraints"]["ordering"] = (d["constraints"]["ordering"] or []) + [{"before": a["id"], "after": b["id"]}]


# --- always_closed ---------------------------------------------------------

def never_open(d):
  [p] = free_pois(d, 1)
  p["hours"] = [None] * d["meta"]["days"]
  return [p]


def too_short(d):
  [p] = free_pois(d, 1)
  p["hours"] = [win(600, 620)] * d["meta"]["days"]
  assert all(h["close"] - h["open"] < p["duration"] for h in p["hours"])
  return [p]


# --- window_clash ----------------------------------------------------------

def clash(hours):
  def f(d):
    a, b = free_pois(d, 2)
    a["hours"] = b["hours"] = hours
    for h in hours:
      if h:  # each fits alone, but neither order fits both
        assert h["close"] - h["open"] >= a["duration"]
        for x, y in ((a, b), (b, a)):
          assert h["open"] + x["duration"] + T(d, x, y) > h["close"] - y["duration"]
    return [a, b]
  return f


# --- order_vs_window / order_cycle -----------------------------------------

def order_same_day(d):
  a, b = free_pois(d, 2)
  a["hours"], b["hours"] = [win(900, 1000)], [win(600, 700)]
  add_rule(d, a, b)
  assert 900 + a["duration"] + T(d, a, b) > 700 - b["duration"]
  return [a, b]


def order_across_days(d):
  a, b = free_pois(d, 2)
  a["hours"], b["hours"] = [None, win(600, 1440)], [win(600, 1440), None]
  add_rule(d, a, b)
  return [a, b]


def order_chain(d):
  a, b, c = free_pois(d, 3)
  a["hours"] = [None, None, win(600, 1440)]
  c["hours"] = [win(600, 1440), None, None]
  add_rule(d, a, b)
  add_rule(d, b, c)
  return [a, b, c]


def order_cycle(d):
  a, b = free_pois(d, 2)
  add_rule(d, a, b)
  add_rule(d, b, a)
  return [a, b]


# --- day_capacity ----------------------------------------------------------

def scaled_travel(d):
  """Full-day windows; scale travel until visits + cheapest incoming legs overflow all days."""
  D, pois, M = d["meta"]["days"], d["pois"], d["travel"]["minutes"]
  for p in pois:
    p["hours"] = [win(0, 1440)] * D
  min_in = sum(min(M[i][j] for i in range(len(M)) if i != j) for j in range(1, len(M)))
  visits = sum(p["duration"] for p in pois)
  k = (D * 1440 - visits) // min_in + 1
  d["travel"]["minutes"] = [[x * k for x in row] for row in M]
  assert min_in * k + visits > D * 1440
  return pois


def crowded_day(d):
  ps = free_pois(d, 6)
  for p in ps:
    p["hours"] = [win(480, 720), None]
  assert sum(p["duration"] for p in ps) > 720 - 480
  return ps


CASES = [  # (base case, infeasibility_type, plant)
  (1, "always_closed", never_open),
  (21, "always_closed", never_open),
  (43, "always_closed", too_short),
  (16, "always_closed", too_short),
  (5, "window_clash", clash([win(600, 630)])),
  (29, "window_clash", clash([None, win(720, 780)])),
  (49, "window_clash", clash([None, None, win(900, 960)])),
  (64, "window_clash", clash([win(660, 720)] * 3)),
  (2, "order_vs_window", order_same_day),
  (18, "order_vs_window", order_across_days),
  (51, "order_vs_window", order_chain),
  (40, "order_cycle", order_cycle),
  (13, "day_capacity", scaled_travel),
  (10, "day_capacity", scaled_travel),
  (37, "day_capacity", crowded_day),
  (66, "day_capacity", scaled_travel),
]


if __name__ == "__main__":
  for n, (base, kind, plant) in enumerate(CASES, 1):
    name = f"impossible_{n:03d}"
    d = copy.deepcopy(load(base))
    d["id"] = name
    conflict = [p["id"] for p in plant(d)]
    out = {"id": name, "solvable": False, "infeasibility_type": kind,
           "planted_plan": None, "best_travel": None, "conflict_pois": conflict}
    (ROOT / f"input/{name}.json").write_text(json.dumps(d, indent=2) + "\n")
    (ROOT / f"output/{name}.json").write_text(json.dumps(out, indent=2) + "\n")
    print(name, f"case_{base:03d}", kind, conflict)
