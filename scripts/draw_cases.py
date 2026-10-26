"""Draw every case in input/ as an SVG picture in docs/cases/, and write
docs/CASES.md, which shows them all with a summary table.

Each picture has two panels:

- Opening hours (top): one row per POI and one column per day. A bar runs from
  the window's open to its close; no bar means closed that day. Cases with one
  shared window are all drawn 08:00-19:00 so they compare directly; others are
  drawn on the hours their windows need.
- Map (bottom): the hotel and the POIs, placed so that distance on the page
  matches travel time as closely as a flat map allows (multidimensional scaling
  of the travel matrix). Arrows are the ordering rules, and the scale bar is
  max_leg_travel.

Colour is the visit length, the same in both panels.

Usage, from the repo root: python scripts/draw_cases.py
"""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs/cases"
DOC = ROOT / "docs/CASES.md"

WIDTH = 1080
ROW = 11  # px per POI row
TOP = 80  # panels start here, below the title and legend

STYLE = """
svg { --surface: #fcfcfb; --ink: #0b0b0b; --ink2: #52514e; --muted: #898781;
      --grid: #e1e0d9; --base: #c3c2b7; --d60: #2a78d6; --d30: #eb6834; }
@media (prefers-color-scheme: dark) {
  svg { --surface: #1a1a19; --ink: #f0efec; --ink2: #c3c2b7; --muted: #898781;
        --grid: #2c2c2a; --base: #383835; --d60: #3987e5; --d30: #d95926; }
}
text { font-family: system-ui, -apple-system, "Segoe UI", sans-serif; }
.bg { fill: var(--surface); }
.title { fill: var(--ink); font-size: 15px; font-weight: 600; }
.sub { fill: var(--ink2); font-size: 12px; }
.lab { fill: var(--ink2); font-size: 11px; }
.small { fill: var(--muted); font-size: 9px; }
.row { fill: var(--ink2); font-size: 9px; }
.grid { stroke: var(--grid); stroke-width: 1; }
.base { stroke: var(--base); stroke-width: 1; }
.d60 { fill: var(--d60); }
.d30 { fill: var(--d30); }
.ring { stroke: var(--surface); stroke-width: 2; }
.hotel { fill: var(--ink); }
.rule { stroke: var(--ink2); stroke-width: 1.5; fill: none; }
.head { fill: var(--ink2); }
.scale { stroke: var(--ink2); stroke-width: 2; stroke-linecap: round; }
"""


def hhmm(t):
  return f"{t // 60:02d}:{t % 60:02d}"


def esc(s):
  return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def level(c):
  if c["min_rest"] is not None:
    return "d"
  if c["max_leg_travel"] is not None:
    return "c"
  return "b" if c["ordering"] else "a"


def group(name):
  if name.startswith("impossible"):
    return "Impossible"
  n = int(name[-3:])
  if n <= 15 or 29 <= n <= 39:
    return "Family A"
  if n <= 28:
    return "Family B"
  return "Bridge" if n <= 49 else "Hard"


# ---------------------------------------------------------------- the map

def embed(D, iters=300):
  """2D positions whose distances fit D: classical MDS, then SMACOF."""
  n = len(D)
  sq = [[d * d for d in row] for row in D]
  rm = [sum(r) / n for r in sq]
  tm = sum(rm) / n
  B = [[-0.5 * (sq[i][j] - rm[i] - rm[j] + tm) for j in range(n)] for i in range(n)]
  axes = []
  for k in range(2):
    v = [math.sin(3 * i + k + 1) for i in range(n)]
    for _ in range(300):
      w = [sum(B[i][j] * v[j] for j in range(n)) for i in range(n)]
      for lam, u in axes:  # deflate the axes already found
        dot = sum(a * b for a, b in zip(u, v))
        w = [a - lam * dot * b for a, b in zip(w, u)]
      norm = math.sqrt(sum(a * a for a in w)) or 1
      v = [a / norm for a in w]
    lam = sum(v[i] * sum(B[i][j] * v[j] for j in range(n)) for i in range(n))
    axes.append((lam, v))
  X = [[math.sqrt(max(lam, 0)) * v[i] for lam, v in axes] for i in range(n)]
  for _ in range(iters):  # Guttman transform, unit weights
    new = []
    for i in range(n):
      sx = sy = 0.0
      for j in range(n):
        if i != j:
          dx, dy = X[i][0] - X[j][0], X[i][1] - X[j][1]
          r = D[i][j] / (math.hypot(dx, dy) or 1e-9)
          sx += r * dx
          sy += r * dy
      new.append([sx / n, sy / n])
    X = new
  errs = sorted(abs(math.dist(X[i], X[j]) - D[i][j]) for i in range(n) for j in range(i + 1, n))
  return X, errs


def place_labels(pts, labels, boxes):
  """Put each label beside its point, where it overlaps the least of what is
  already drawn (dots, arrows, earlier labels)."""
  def overlap(a, b):
    return max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))
  out = []
  for (x, y), text in zip(pts, labels):
    w, h = 5.2 * len(text) + 2, 9
    tries = []
    for r in (7, 12):
      tries += [(x + r, y + 3, "start"), (x - r, y + 3, "end"), (x, y - r - 1, "middle"),
                (x, y + r + 6, "middle"), (x + r, y - r + 4, "start"), (x + r, y + r + 2, "start"),
                (x - r, y - r + 4, "end"), (x - r, y + r + 2, "end")]
    best = None
    for tx, ty, anchor in tries:
      x0 = tx if anchor == "start" else tx - w if anchor == "end" else tx - w / 2
      box = (x0, ty - h + 1, x0 + w, ty + 1)
      cost = sum(overlap(box, b) for b in boxes)
      if best is None or cost < best[0]:
        best = (cost, (tx, ty, anchor), box)
      if cost == 0:
        break
    boxes.append(best[2])
    out.append(best[1])
  return out


def segment_boxes(ax, ay, bx, by):
  """Small boxes along a line, so labels can steer around it."""
  steps = max(1, int(math.hypot(bx - ax, by - ay) / 5))
  return [(ax + (bx - ax) * s / steps - 2, ay + (by - ay) * s / steps - 2,
           ax + (bx - ax) * s / steps + 2, ay + (by - ay) * s / steps + 2) for s in range(steps + 1)]


def draw_map(d, x0, y0, w, h):
  nodes = d["travel"]["nodes"]
  M = d["travel"]["minutes"]
  n = len(nodes)
  D = [[(M[i][j] + M[j][i]) / 2 for j in range(n)] for i in range(n)]
  X, errs = embed(D)
  # turn the map so its long side runs across the page
  mx, my = sum(p[0] for p in X) / n, sum(p[1] for p in X) / n
  sxx = sum((p[0] - mx) ** 2 for p in X)
  syy = sum((p[1] - my) ** 2 for p in X)
  sxy = sum((p[0] - mx) * (p[1] - my) for p in X)
  a = -0.5 * math.atan2(2 * sxy, sxx - syy)
  X = [[(p[0] - mx) * math.cos(a) - (p[1] - my) * math.sin(a),
        (p[0] - mx) * math.sin(a) + (p[1] - my) * math.cos(a)] for p in X]
  xs, ys = [p[0] for p in X], [p[1] for p in X]
  pad, foot = 28, 26  # room for labels, and for the scale bar below
  k = min((w - 2 * pad) / ((max(xs) - min(xs)) or 1), (h - 2 * pad - foot) / ((max(ys) - min(ys)) or 1))
  cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
  px = lambda p: (x0 + w / 2 + (p[0] - cx) * k, y0 + (h - foot) / 2 + (p[1] - cy) * k)
  pts = [px(p) for p in X]
  pos = dict(zip(nodes, pts))
  dur = {p["id"]: p["duration"] for p in d["pois"]}
  out = [f'<text x="{x0}" y="{y0 - 8}" class="lab">Map (distance ≈ travel time)</text>']
  boxes = [(x - 6, y - 6, x + 6, y + 6) for x, y in pts]
  unit = lambda x, y: (x / (math.hypot(x, y) or 1), y / (math.hypot(x, y) or 1))
  for r in d["constraints"]["ordering"] or []:  # arrows under the dots
    # a gentle arc, so a rule between two POIs that sit close together still shows
    (ax, ay), (bx, by) = pos[r["before"]], pos[r["after"]]
    L = math.hypot(bx - ax, by - ay)
    nx, ny = unit(ay - by, bx - ax) if L else (0, -1)
    bend = max(18, 0.15 * L)
    qx, qy = (ax + bx) / 2 + nx * bend, (ay + by) / 2 + ny * bend
    sx, sy = unit(qx - ax, qy - ay)
    ex, ey = unit(bx - qx, by - qy)
    a1, b1 = (ax + 7 * sx, ay + 7 * sy), (bx - 9 * ex, by - 9 * ey)
    out.append(f'<path class="rule" d="M{a1[0]:.1f},{a1[1]:.1f} Q{qx:.1f},{qy:.1f} {b1[0]:.1f},{b1[1]:.1f}" '
               'marker-end="url(#arrow)"/>')
    boxes += segment_boxes(*a1, qx, qy) + segment_boxes(qx, qy, *b1)
  hx, hy = pts[0]
  out.append(f'<rect class="hotel ring" x="{hx - 6:.1f}" y="{hy - 6:.1f}" width="12" height="12" rx="2"/>')
  for (x, y), node in zip(pts[1:], nodes[1:]):
    out.append(f'<circle class="d{dur[node]} ring" cx="{x:.1f}" cy="{y:.1f}" r="4.5"/>')
  for (tx, ty, anchor), node in zip(place_labels(pts, ["Hotel"] + nodes[1:], boxes), nodes):
    cls = "lab" if node == nodes[0] else "small"
    out.append(f'<text x="{tx:.1f}" y="{ty:.1f}" text-anchor="{anchor}" class="{cls}">{esc("Hotel" if node == nodes[0] else node)}</text>')
  leg = d["constraints"]["max_leg_travel"]
  minutes = leg or 10
  sx, sy = x0 + 4, y0 + h - 8
  out.append(f'<line class="scale" x1="{sx}" y1="{sy}" x2="{sx + minutes * k:.1f}" y2="{sy}"/>')
  label = f"max leg {leg} min" if leg else "10 min"
  out.append(f'<text x="{sx}" y="{sy - 6}" class="small">{label}</text>')
  return out, errs


# ------------------------------------------------------- the opening hours

def axis(d):
  """The hours a day column spans: every window plus an hour each side, and at
  least 08:00-19:00, so the cases with one shared window share one scale."""
  hs = [h for p in d["pois"] for h in p["hours"] if h]
  lo = min(8 * 60, (min(h["open"] for h in hs) // 60 - 1) * 60)
  hi = max(19 * 60, (-(-max(h["close"] for h in hs) // 60) + 1) * 60)
  return max(lo, 0), min(hi, 1440)


def draw_hours(d, x0, y0, width):
  days = d["meta"]["days"]
  lo, hi = axis(d)
  label_w, gap = 34, 14
  day_w = (width - label_w - gap * (days - 1)) / days
  x = lambda dx, t: dx + day_w * (t - lo) / (hi - lo)
  every = next(s for s in (1, 2, 3, 4, 6) if day_w * 60 * s / (hi - lo) >= 26)  # hours between labels
  pois = d["pois"]
  bottom = y0 + 16 + len(pois) * ROW
  win = window(d)
  title = "Opening hours" + (f" · every window {win}" if "–" in win else "") + \
      f" · each day drawn {hhmm(lo)}–{hhmm(hi)}, a gridline every hour"
  out = [f'<text x="{x0}" y="{y0 - 8}" class="lab">{esc(title)}</text>']
  for day in range(days):
    dx = x0 + label_w + day * (day_w + gap)
    out.append(f'<text x="{dx + day_w / 2:.1f}" y="{y0 + 8}" text-anchor="middle" class="lab">Day {day + 1}</text>')
    for t in range(lo, hi + 1, 60):
      gx = x(dx, t)
      cls = "base" if t in (lo, hi) else "grid"
      out.append(f'<line class="{cls}" x1="{gx:.1f}" y1="{y0 + 13}" x2="{gx:.1f}" y2="{bottom}"/>')
      if lo < t < hi and (t // 60) % every == 0:
        out.append(f'<text x="{gx:.1f}" y="{bottom + 11}" text-anchor="middle" class="small">{t // 60:02d}:00</text>')
  for i, p in enumerate(pois):
    y = y0 + 16 + i * ROW
    out.append(f'<text x="{x0 + label_w - 6}" y="{y + 8}" text-anchor="end" class="row">{esc(p["id"])}</text>')
    for day, h in enumerate(p["hours"]):
      if h:
        dx = x0 + label_w + day * (day_w + gap)
        a, b = x(dx, h["open"]), x(dx, h["close"])
        out.append(f'<rect class="d{p["duration"]}" x="{a:.1f}" y="{y + 2}" width="{max(b - a, 1):.1f}" height="7" rx="2">'
                   f'<title>{esc(p["id"])}, day {day + 1}: open {hhmm(h["open"])}–{hhmm(h["close"])}, '
                   f'{p["duration"]}-min visit</title></rect>')
  return out, bottom + 14


# ------------------------------------------------------------- one picture

def summary(d):
  c = d["constraints"]
  rules = len(c["ordering"] or [])
  parts = [f"{d['meta']['days']} day{'s' if d['meta']['days'] > 1 else ''}", f"{len(d['pois'])} POIs",
           f"{rules} ordering rule{'' if rules == 1 else 's'}",
           f"max leg {c['max_leg_travel']} min" if c["max_leg_travel"] else "max leg off",
           f"min rest {c['min_rest']} min" if c["min_rest"] else "min rest off"]
  return parts


def draw(name, d):
  hours, hours_bottom = draw_hours(d, 16, TOP, WIDTH - 32)
  map_h = 400 if len(d["pois"]) > 24 else 300
  mapped, errs = draw_map(d, 16, hours_bottom + 32, WIDTH - 32, map_h)
  height = hours_bottom + 32 + map_h + 12
  durs = sorted({p["duration"] for p in d["pois"]}, reverse=True)
  legend, lx = [], WIDTH - 16
  items = [("rule", "ordering rule (first → later)")] if d["constraints"]["ordering"] else []
  items += [(f"d{t}", f"{t}-min visit") for t in reversed(durs)] + [("hotel", "hotel")]
  for kind, text in items:  # right-aligned legend, laid out right to left
    lx -= 5.6 * len(text)
    legend.append(f'<text x="{lx:.1f}" y="40" class="lab">{esc(text)}</text>')
    if kind == "rule":
      legend.append(f'<line class="rule" x1="{lx - 26:.1f}" y1="36" x2="{lx - 8:.1f}" y2="36" marker-end="url(#arrow)"/>')
      lx -= 46
    elif kind == "hotel":
      legend.append(f'<rect class="hotel" x="{lx - 16:.1f}" y="31" width="10" height="10" rx="2"/>')
      lx -= 34
    else:
      legend.append(f'<circle class="{kind}" cx="{lx - 10:.1f}" cy="36" r="4.5"/>')
      lx -= 34
  title = " · ".join(dict.fromkeys([name, d["id"], f"level {level(d['constraints'])}"]))
  svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" '
         f'viewBox="0 0 {WIDTH} {height}" role="img" aria-labelledby="t">',
         f'<title id="t">{esc(title)}: map of POIs and opening hours per day</title>',
         f"<style>{STYLE}</style>",
         '<defs><marker id="arrow" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" '
         'orient="auto-start-reverse"><path class="head" d="M0,0 L8,4 L0,8 z"/></marker></defs>',
         f'<rect class="bg" width="{WIDTH}" height="{height}"/>',
         f'<text x="16" y="24" class="title">{esc(title)}</text>',
         f'<text x="16" y="42" class="sub">{esc(" · ".join(summary(d)))}</text>',
         *legend, *mapped, *hours, "</svg>"]
  (OUT / f"{name}.svg").write_text("\n".join(svg) + "\n")
  return errs


# --------------------------------------------------------------- the doc

def window(d):
  hs = {(h["open"], h["close"]) for p in d["pois"] for h in p["hours"] if h}
  if len(hs) == 1:
    o, c = hs.pop()
    return f"{hhmm(o)}–{hhmm(c)}"
  return f"{len(hs)} windows"


SECTIONS = [
  ("Family A", "case_001–case_015 and case_029–case_039. One window shared by every POI, each POI open on about 2 to 3 of the 5 days, levels a to d."),
  ("Family B", "case_016–case_028. Each POI has its own window on each day and is open on 4 or 5 days; all visits in a case are the same length."),
  ("Bridge", "case_040–case_049. Hard cases loosened by spare minutes that shrink case by case (see [SCHEMA.md](SCHEMA.md#3-current-cases))."),
  ("Hard", "case_050–case_069. Packed tight around a planted plan: 3 ordering rules, a short leg limit, a long rest and an early close."),
  ("Impossible", "impossible_001–impossible_016. Smaller cases (1 to 3 days) with one planted conflict each; [IMPOSSIBLE.md](IMPOSSIBLE.md) explains each conflict."),
]


def main():
  OUT.mkdir(exist_ok=True)
  files = sorted((ROOT / "input").glob("*.json"), key=lambda f: (f.stem.startswith("impossible"), f.stem))
  rows, cases, all_errs = [], {g: [] for g, _ in SECTIONS}, []
  for f in files:
    d = json.loads(f.read_text())
    errs = draw(f.stem, d)
    all_errs += errs
    c = d["constraints"]
    open_days = sum(1 for p in d["pois"] for h in p["hours"] if h) / len(d["pois"])
    med = errs[len(errs) // 2]
    rows.append(f"| [{f.stem}](#{f.stem}) | {group(f.stem)} | `{d['id']}` | {level(c)} | {d['meta']['days']} | "
                f"{len(d['pois'])} | {open_days:.1f} | {sum(p['duration'] for p in d['pois'])} | "
                f"{len(c['ordering'] or [])} | {c['max_leg_travel'] or 'off'} | {c['min_rest'] or 'off'} | "
                f"{window(d)} | {med:.1f} |")
    cases[group(f.stem)].append((f.stem, d))
    print(f"{f.stem}  map error median {med:.1f} min, 90% within {errs[int(len(errs) * 0.9)]:.1f} min")
  all_errs.sort()
  med, p90 = all_errs[len(all_errs) // 2], all_errs[int(len(all_errs) * 0.9)]
  doc = [
    "# Case Pictures",
    "",
    "Every case in `input/`, drawn by `scripts/draw_cases.py` (run it again after changing a case). "
    "The format of the files is in [SCHEMA.md](SCHEMA.md).",
    "",
    "## How to read a picture",
    "",
    "- **Opening hours** (top). One row per POI, one column per day. A bar runs from the window's `open` to its "
    "`close`: the visit must start and end inside it. No bar means the POI is closed that day. Every case with one "
    "window shared by all POIs (family A, bridge, hard) is drawn on the same 08:00–19:00 scale, so their close times "
    "compare directly, and the panel title gives that window exactly. Family B and the impossible cases are drawn on "
    "the hours their windows need. There is a gridline every hour.",
    "- **Map** (bottom). The hotel (square) and the POIs (dots), placed so that distance on the page matches travel "
    "time as closely as a flat map allows. The travel times are not exact distances in a plane, so the map is approximate: "
    f"across all cases, half of all pairs are within {med:.1f} min of their travel time and 90% within {p90:.1f} min. "
    "The last column of the table below gives each case's median error. Use the travel matrix for exact times.",
    "- **Arrows** are the ordering rules, pointing from the POI that must be visited first.",
    "- **Scale bar** (bottom left of the map) is `max_leg_travel`: no single leg may be longer. Cases without a leg limit show 10 min instead.",
    "- **Colour** is the visit length: blue for 60 min, orange for 30 min, the same in both panels.",
    "- The subtitle gives the days, POIs and constraints. `min_rest` is not drawn: it is one block of at least that many minutes between two visits, on every day with 2 or more visits.",
    "",
    "## All cases",
    "",
    "Open days is the average number of days a POI is open. Visit min is the total of all visit lengths. "
    "Map error is the median gap, in minutes, between map distance and travel time.",
    "",
    "| Case | Group | Id | Level | Days | POIs | Open days | Visit min | Rules | Max leg | Rest | Window | Map error |",
    "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    *rows,
    "",
  ]
  for g, text in SECTIONS:
    doc += [f"## {g}", "", text, ""]
    for name, d in cases[g]:
      rules = ", ".join(f"`{r['before']} → {r['after']}`" for r in d["constraints"]["ordering"] or []) or "none"
      doc += [f"### {name}", "", f"{' · '.join(summary(d))} · window {window(d)} · rules: {rules}", "",
              f"![{name}: map of POIs and opening hours per day](cases/{name}.svg)", ""]
  DOC.write_text("\n".join(doc))


if __name__ == "__main__":
  main()
