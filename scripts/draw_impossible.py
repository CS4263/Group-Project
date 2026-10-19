"""Append a text timetable for each impossible case to docs/IMPOSSIBLE.md.

Everything after the "## Timetables" heading is regenerated from the
input/output files.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOC = ROOT / "docs/IMPOSSIBLE.md"
MARK = "## Timetables"
LABEL = 16  # width of the row label column


def hhmm(t):
  return f"{t // 60:02d}:{t % 60:02d}"


def timeline(rows, lo, hi):
  """rows: (label, base char, [(start, end, char), ...]); later spans paint over earlier ones."""
  step = next(s for s in (5, 10, 15, 30) if (hi - lo) / s <= 72)
  n = (hi - lo) // step
  axis = [" "] * (n + 5)
  tick = 60 if 60 // step >= 6 else 120
  for t in range(lo + (-lo) % tick, hi, tick):
    i = (t - lo) // step
    axis[i:i + 5] = hhmm(t)
  out = [" " * LABEL + "".join(axis).rstrip()]
  for label, base, spans in rows:
    cells = [base] * n
    for s, e, ch in spans:
      for i in range(n):
        if s <= lo + i * step < e:
          cells[i] = ch
    out.append(f"{label:<{LABEL}}" + "".join(cells).rstrip())
  out.append(f"{'':<{LABEL}}(1 char = {step} min)")
  return out


def zoom(*ts):
  lo = max(0, (min(ts) - 60) // 60 * 60)
  hi = min(1440, -(-(max(ts) + 60) // 60) * 60)
  return lo, hi


def visit(start, dur, close):
  """A visit bar; anything past closing time is drawn as ✗."""
  end = start + dur
  return [(start, min(end, close), "█"), (max(start, close), end, "✗")]


class Case:
  def __init__(self, name):
    self.d = json.loads((ROOT / f"input/{name}.json").read_text())
    self.o = json.loads((ROOT / f"output/{name}.json").read_text())
    self.poi = {p["id"]: p for p in self.d["pois"]}
    self.nodes = self.d["travel"]["nodes"]
    self.M = self.d["travel"]["minutes"]
    self.days = self.d["meta"]["days"]

  def T(self, a, b):
    return self.M[self.nodes.index(a)][self.nodes.index(b)]

  def conflict(self):
    return [self.poi[p] for p in self.o["conflict_pois"]]


def window_row(p, h):
  return (f"{p['id']} open", "·", [(h["open"], h["close"], "░")])


def try_order(c, a, b, day):
  """Earliest possible a, then travel, then b."""
  ha, hb = a["hours"][day], b["hours"][day]
  a_end = ha["open"] + a["duration"]
  b_start = max(a_end + c.T(a["id"], b["id"]), hb["open"])
  row = (f"try {a['id']}→{b['id']}", " ",
         visit(ha["open"], a["duration"], ha["close"])
         + [(a_end, b_start, "─")] + visit(b_start, b["duration"], hb["close"]))
  return row, b_start + b["duration"] - hb["close"]


def days_label(days):
  return "Day " + ", ".join(str(d + 1) for d in days)


def draw_always_closed(c):
  [p] = c.conflict()
  open_days = [i for i, h in enumerate(p["hours"]) if h]
  if not open_days:
    grid = day_grid(c, [p])
    return grid, f"{p['id']} is closed on every day, so it can never be visited."
  h = p["hours"][open_days[0]]
  rows = [window_row(p, h), (f"{p['id']} visit", " ", visit(h["open"], p["duration"], h["close"]))]
  same = all(x == h for x in p["hours"])
  head = f"{days_label(range(c.days))} (identical)" if same and c.days > 1 else days_label(open_days)
  lines = [head, *timeline(rows, *zoom(h["open"], h["close"] + p["duration"]))]
  why = (f"{p['id']}'s window is {h['close'] - h['open']} min, but its visit lasts {p['duration']} min. "
         f"The visit runs past closing time even if it starts the moment {p['id']} opens.")
  return ["```", *lines, "```"], why


def draw_window_clash(c):
  a, b = c.conflict()
  days = [i for i in range(c.days) if a["hours"][i] and b["hours"][i]]
  d = days[0]
  ra, over_ab = try_order(c, a, b, d)
  rb, over_ba = try_order(c, b, a, d)
  h = a["hours"][d]
  rows = [window_row(a, h), window_row(b, b["hours"][d]), ra, rb]
  head = days_label(days) + (" (identical)" if len(days) > 1 else "") + \
      ("; closed on the other days" if len(days) < c.days else "")
  lines = [head, *timeline(rows, *zoom(h["open"], h["close"] + max(over_ab, over_ba)))]
  why = (f"Both POIs share the window {hhmm(h['open'])}–{hhmm(h['close'])}. Whichever goes first, "
         f"the second visit ends after closing: {over_ab} min late for {a['id']}→{b['id']}, "
         f"{over_ba} min late for {b['id']}→{a['id']}.")
  return ["```", *lines, "```"], why


def day_grid(c, ps, notes=None):
  notes = notes or {}
  head = "| POI | " + " | ".join(f"Day {i + 1}" for i in range(c.days)) + " |"
  lines = [head, "|---" * (c.days + 1) + "|"]
  for p in ps:
    cells = [f"{hhmm(h['open'])}–{hhmm(h['close'])}" if h else "closed" for h in p["hours"]]
    lines.append(f"| {p['id']}{notes.get(p['id'], '')} | " + " | ".join(cells) + " |")
  return lines


def chain(c, ps):
  ids = {p["id"] for p in ps}
  rules = [r for r in c.d["constraints"]["ordering"] if r["before"] in ids and r["after"] in ids]
  return rules, ", ".join(f"`{r['before']} before {r['after']}`" for r in rules)


def draw_order_vs_window(c):
  ps = c.conflict()
  rules, text = chain(c, ps)
  if c.days == 1:
    a, b = c.poi[rules[0]["before"]], c.poi[rules[0]["after"]]
    row, over = try_order(c, a, b, 0)
    ha, hb = a["hours"][0], b["hours"][0]
    rows = [window_row(a, ha), window_row(b, hb), row]
    lines = timeline(rows, *zoom(hb["open"], ha["close"], hb["close"] + over))
    why = (f"Rule {text}. {a['id']} can't finish before {hhmm(ha['open'] + a['duration'])}, "
           f"but {b['id']} has to start by {hhmm(hb['close'] - b['duration'])}.")
    return ["```", *lines, "```"], why
  order = [rules[0]["before"]] + [r["after"] for r in rules]
  notes = {pid: f" ({i + 1}{'st' if i == 0 else 'nd' if i == 1 else 'rd'})" for i, pid in enumerate(order)}
  first, last = c.poi[order[0]], c.poi[order[-1]]
  fd = min(i for i, h in enumerate(first["hours"]) if h) + 1
  ld = max(i for i, h in enumerate(last["hours"]) if h) + 1
  why = (f"Rule{"s" if len(rules) > 1 else ""} {text}. {first['id']} must come first but opens no earlier than day {fd}, "
         f"while {last['id']} must come last but is open no later than day {ld}.")
  return day_grid(c, [c.poi[x] for x in order], notes), why


def draw_order_cycle(c):
  rules, text = chain(c, c.conflict())
  loop = " ──▶ ".join([r["before"] for r in rules] + [rules[0]["before"]])
  why = f"Rules {text} contradict each other. Neither POI can come first, whatever the windows are."
  return ["```", f"{loop}   (before ──▶ after)", "```"], why


def bar(label, minutes, scale, mark=""):
  return f"{label:<{LABEL}}{'█' * round(minutes / scale):<52} {minutes:>5} min {mark}".rstrip()


def draw_day_capacity(c):
  ps = c.conflict()
  if len(ps) < len(c.d["pois"]):  # crowded window, no travel needed to break it
    h = ps[0]["hours"][0]
    rows = [(f"all {len(ps)} open", "·", [(h["open"], h["close"], "░")])]
    t = h["open"]
    for p in ps:
      rows.append((f"{p['id']} visit", " ", visit(t, p["duration"], h["close"])))
      t += p["duration"]
    open_days = [i for i in range(c.days) if h == ps[0]["hours"][i]]
    lines = [days_label(open_days) + "; closed on the other days", *timeline(rows, *zoom(h["open"], t))]
    why = (f"{len(ps)} POIs are open only {hhmm(h['open'])}–{hhmm(h['close'])} on one day "
           f"({h['close'] - h['open']} min). Back to back with zero travel, the visits still need "
           f"{t - h['open']} min.")
    return ["```", *lines, "```"], why
  n = len(c.M)
  min_in = sum(min(c.M[i][j] for i in range(n) if i != j) for j in range(1, n))
  visits = sum(p["duration"] for p in ps)
  avail = c.days * 1440
  scale = (visits + min_in) / 50
  lines = [
    bar("available", avail, scale, f"({c.days} × 24 h)"),
    bar("visits", visits, scale),
    bar("min travel", min_in, scale),
    bar("needed", visits + min_in, scale, f"✗ {visits + min_in - avail} min over"),
  ]
  why = ("Every POI is open all day, but each one still needs a leg to reach it. "
         "Even taking each POI's cheapest incoming leg, visits plus travel come to more than the whole trip.")
  return ["```", *lines, "```"], why


DRAW = {"always_closed": draw_always_closed, "window_clash": draw_window_clash,
        "order_vs_window": draw_order_vs_window, "order_cycle": draw_order_cycle,
        "day_capacity": draw_day_capacity}


if __name__ == "__main__":
  out = [MARK, "",
         "Legend: `░` open window · `·` closed · `█` visit · `─` travel · `✗` past closing time. "
         "Each `try` row is the earliest that order can possibly run.", ""]
  for f in sorted((ROOT / "input").glob("impossible_*.json")):
    c = Case(f.stem)
    kind = c.o["infeasibility_type"]
    body, why = DRAW[kind](c)
    out += [f"### {f.stem} · `{kind}` · {c.days} day(s), {len(c.d['pois'])} POIs", "", why, "", *body, ""]
  text = DOC.read_text()
  head = text.split(MARK)[0].rstrip() + "\n\n"
  DOC.write_text(head + "\n".join(out))
  print("\n".join(out))
