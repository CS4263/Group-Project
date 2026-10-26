"""Write input/case_040.json to input/case_049.json, with their answer keys in
output/: 10 bridge cases that step up from case_039 to the hard cases.

The hard cases (case_050 to case_069) are packed tight around a planted plan:
3 ordering rules, max_leg_travel equal to the plan's longest leg, min_rest
equal to the longest rest the plan can take on every day, and an early close.
case_001 to case_039 are much looser. Bridge case case_040 + k copies one hard
case and loosens it by s spare minutes, where s = 50 * (6/50)^(k/9), rounded:
50, 40, 31, 25, 19, 15, 12, 10, 8, 6, so each case keeps about 4/5 of the
spare time of the one before.

- every window closes s minutes later
- min_rest is s minutes shorter, but at least 5
- max_leg_travel is s // 6 minutes longer
- only the first 1, 2 or 3 ordering rules are kept

Each change only allows more plans, so the planted plan still meets every
rule and every bridge case is solvable. Each hard case was timed with
solution.py at every bridge step, and SOURCES picks one per step so that
the solver's time rises from about 0.3s to about 250s.

Usage, from the repo root: python scripts/make_bridge.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIRST = 40
SOURCES = [55, 51, 63, 68, 67, 50, 62, 57, 54, 59]  # hard case used at each step


def loosen(d, k):
  s = round(50 * (6 / 50) ** (k / (len(SOURCES) - 1)))
  c = d["constraints"]
  for p in d["pois"]:
    for h in p["hours"]:
      if h:
        h["close"] += s
  c["min_rest"] = max(5, c["min_rest"] - s)
  c["max_leg_travel"] += s // 6
  c["ordering"] = c["ordering"][:1 + 3 * k // len(SOURCES)]
  d["id"] += f"_s{s}"
  return d


def tightness(d):
  """Share of the open minutes that every plan must fill at least: each visit,
  the shortest allowed leg into it, and the rest block on every day. Only
  meaningful when every POI has the same window, as in these cases."""
  nodes, T = d["travel"]["nodes"], d["travel"]["minutes"]
  c = d["constraints"]
  need = d["meta"]["days"] * (c["min_rest"] or 0)
  for p in d["pois"]:
    j = nodes.index(p["id"])
    need += p["duration"] + min(T[i][j] for i in range(len(nodes))
                                if i != j and T[i][j] <= (c["max_leg_travel"] or T[i][j]))
  h = next(h for p in d["pois"] for h in p["hours"] if h)
  return need / (d["meta"]["days"] * (h["close"] - h["open"]))


def main():
  for k, src in enumerate(SOURCES):
    d = json.loads((ROOT / f"input/case_{src:03d}.json").read_text())
    d = loosen(d, k)
    name = f"case_{FIRST + k:03d}.json"
    (ROOT / "input" / name).write_text(json.dumps(d, indent=2))
    key = {"id": d["id"], "solvable": True, "infeasibility_type": None}
    (ROOT / "output" / name).write_text(json.dumps(key, indent=2))
    c = d["constraints"]
    close = next(h for p in d["pois"] for h in p["hours"] if h)["close"]
    print(f"{name}  from case_{src:03d}  {d['id']:<20} close {close // 60:02d}:{close % 60:02d}"
          f"  rules {len(c['ordering'])}  max_leg {c['max_leg_travel']}  min_rest {c['min_rest']}"
          f"  tightness {tightness(d):.3f}")


if __name__ == "__main__":
  main()
