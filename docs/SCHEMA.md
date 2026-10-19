# Test Case Schema

This file describes the format of the files in `input/` and `output/`.

- `input/case_NNN.json` and `input/impossible_NNN.json` are the test cases given to a solver.
- `output/case_NNN.json` and `output/impossible_NNN.json` are the answer keys for the input file with the same name. Never show them to the LLM.

## Conventions

- **Times** are integer **minutes since midnight** (`540` = 09:00). Every time falls within one day, from `0` (00:00) to `1440` (24:00).
- **Days** are given by list position: index `0` is Day 1. Times are never pushed past 1440 to mean a later day.
- **Travel times and durations** are integer minutes.
- The `id` field inside each `case_NNN` file still holds the original generator name, for example `T1_d1_n10_b008_dur60_a`. The case number comes from the file name. In `impossible_NNN` files, `id` is the file name.

---

## 1. Input — `input/case_NNN.json`

### Example

```json
{
  "id": "inst_001",
  "meta": { "size": 3, "days": 2 },
  "hotel": { "id": "H", "name": "Hotel" },
  "pois": [
    { "id": "P1", "name": "Museum", "duration": 60,
      "hours": [ { "open": 600, "close": 1020 }, { "open": 600, "close": 1020 } ] },
    { "id": "P2", "name": "Garden", "duration": 60,
      "hours": [ { "open": 540, "close": 720 }, null ] },
    { "id": "P3", "name": "Market", "duration": 60,
      "hours": [ null, { "open": 960, "close": 1260 } ] }
  ],
  "travel": {
    "nodes": ["H", "P1", "P2", "P3"],
    "minutes": [
      [0, 20, 35, 25],
      [20, 0, 15, 30],
      [35, 15, 0, 20],
      [25, 30, 20, 0]
    ]
  },
  "constraints": {
    "ordering": [{ "before": "P1", "after": "P3" }],
    "max_leg_travel": 40,
    "min_rest": 60,
    "max_wait": null
  }
}
```

### Fields

| Field | Type | Meaning |
|---|---|---|
| `id` | string | Instance name (the original generator name). |
| `meta.size` | int | Number of POIs. Equals `len(pois)`. |
| `meta.days` | int | Number of trip days. Each day starts and ends at the hotel. |
| `hotel.id` | string | Start and end node of every day. Equals `travel.nodes[0]`. |
| `hotel.name` | string | Display name. |
| `pois[].id` | string | POI identifier. Used in plans and in `travel.nodes`. |
| `pois[].name` | string | Display name. |
| `pois[].duration` | int | Visit length in minutes (30 or 60). |
| `pois[].hours` | list | One entry per day (length `meta.days`). Each entry is `{open, close}` for that day, or `null` if the POI is closed that day. `open` is the earliest time a visit may start. `close` is the time by which the visit must **end**. |
| `travel.nodes` | string[] | Row and column order of the matrix. `nodes[0]` is the hotel. |
| `travel.minutes` | int[][] | `minutes[i][j]` is the travel time from `nodes[i]` to `nodes[j]`. The same matrix applies on every day. It may be asymmetric. |
| `constraints.ordering` | list or `null` | `{before, after}` pairs. `before` must be visited earlier in the trip: earlier on the same day, or on an earlier day. `null` = off (never `[]`). |
| `constraints.max_leg_travel` | int or `null` | Maximum minutes for any single leg, hotel legs included. `null` = off. |
| `constraints.min_rest` | int or `null` | Minimum rest, taken in one block between two visits, on each day that has 2 or more visits. The block may run longer. The night between days does not count. `null` = off. |
| `constraints.max_wait` | int or `null` | Maximum minutes the traveller may wait at a POI before it opens. `null` = off = **no waiting allowed**. `null` in every current case. |

All four constraint keys are always present. A constraint is on when its value is not `null`.

### Constraint level

The level is not stored. It is read from which constraints are set:

| Level | `ordering` | `max_leg_travel` | `min_rest` |
|---|---|---|---|
| a | `null` | `null` | `null` |
| b | set | `null` | `null` |
| c | set | set | `null` |
| d | set | set | set |

### Rules every solver must follow

1. The trip lasts exactly `meta.days` days. On each day the route leaves the hotel at or after `0` and returns by `1440`.
2. Every POI is visited exactly once, on a day when its `hours` entry is not `null`. A day may have no visits.
3. **No waiting.** The traveller must arrive at or after `open`. Arriving early makes the plan invalid.
4. A visit must start at or after `open` and **end at or before `close`**.
5. **No lingering.** The traveller leaves each POI as soon as the visit ends. On each day the only flexible pauses are the hotel departure time and, when `min_rest` is on, the one rest block.
6. **Objective:** minimise total travel minutes, summed over all days. Waiting and rest are not counted.

---

## 2. Output — `output/case_NNN.json`

The answer key for the input file with the same number.

Solvable:

```json
{
  "id": "inst_001",
  "solvable": true,
  "infeasibility_type": null,
  "planted_plan": [["P2", "P1"], ["P3"]],
  "best_travel": 120,
  "conflict_pois": null
}
```

Unsolvable:

```json
{
  "id": "inst_150",
  "solvable": false,
  "infeasibility_type": "window_clash",
  "planted_plan": null,
  "best_travel": null,
  "conflict_pois": ["P4", "P7"]
}
```

### Fields

| Field | Type | Meaning |
|---|---|---|
| `id` | string | Same as the input file's `id`. |
| `solvable` | bool | Whether a valid plan exists. |
| `infeasibility_type` | string or `null` | Why no plan exists: `order_vs_window`, `order_cycle`, `window_clash`, `day_capacity`, or `always_closed`. `null` if solvable. |
| `planted_plan` | string[][] or `null` | One valid plan: a list of `meta.days` per-day routes in day order. Each route lists POI ids in visiting order, with the hotel implied at both ends. An empty day is `[]`. It proves the case is solvable but is **not necessarily optimal**. `null` if unsolvable. |
| `best_travel` | int or `null` | Lowest valid total travel, summed over all days. Use it as the reference for optimality gaps. `null` if unsolvable. |
| `conflict_pois` | string[] or `null` | The POIs that make the case unsolvable. `null` if solvable. |

**Gap** = `(solver travel − best_travel) / best_travel`. Score optimality by travel only. Never compare routes, since several plans can tie on travel.

---

## 3. Current cases

| Cases | Tier | Days | POIs | Count |
|---|---|---|---|---|
| `case_001`–`case_016` | T1 | 1 | 10 or 15 | 16 |
| `case_017`–`case_040` | T2 | 2 | 15 | 24 |
| `case_041`–`case_072` | T3 | 3 | 24 | 32 |

- All 72 `case_NNN` cases are solvable.
- Half the cases use 30-minute visits and half use 60-minute visits.
- Levels a–d are all present in every tier.

### Unsolvable cases

Built by `scripts/make_impossible.py`; see [IMPOSSIBLE.md](IMPOSSIBLE.md) for the full table. Each one copies a solvable case and plants one conflict. The script asserts why the conflict cannot be satisfied.

| Cases | Type | Planted conflict |
|---|---|---|
| `impossible_001`–`004` | `always_closed` | A POI is `null` on every day, or its window is shorter than its visit |
| `impossible_005`–`008` | `window_clash` | Two POIs share one tight window, so neither visiting order fits |
| `impossible_009`–`011` | `order_vs_window` | An ordering rule or chain that the windows or open days contradict |
| `impossible_012` | `order_cycle` | `A before B` and `B before A` |
| `impossible_013`–`016` | `day_capacity` | Travel is scaled up so visits plus the minimum travel exceed the days, or 6 × 60 min of visits must fit a 240-min window |
