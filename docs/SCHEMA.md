# Test Case Schema

This file describes the format of the files in `input/` and `output/`.

- `input/case_NNN.json` (`case_001`–`case_072`) are the 72 test cases given to a solver; see [STATUS_v2.md](STATUS_v2.md) for what each number is.
- `output/<same name>.json` is the answer key for the input file with the same name. Never show them to the LLM.
- The 112 cases before them are in `archive/cases_v1/`; see [STATUS_v1.md](STATUS_v1.md).
- The earlier set (`case_001`–`case_069`, `impossible_NNN`) is in `archive/cases_v0/`, drawn in [its CASES.md](../archive/cases_v0/docs/CASES.md). Its case numbers are not the current ones. Sections 3 and 4 describe that set.

Each case is a constraint satisfaction problem (CSP): a solver must find **any** plan that meets every rule. Travel is not optimised or scored.

## Conventions

- **Times** are integer **minutes since midnight** (`540` = 09:00). Every time falls within one day, from `0` (00:00) to `1440` (24:00).
- **Days** are given by list position: index `0` is Day 1. Times are never pushed past 1440 to mean a later day.
- **Travel times and durations** are integer minutes.
- The `id` field inside each `case_NNN` file still holds the original generator name, for example `lad3_uniform_6x9_m2_b` (current set), or `d5_n40_01_b` and `T4_d5_n40_b04_dur30_c` (v0). In the v0 bridge cases `case_040`–`case_049` it is the hard case's name plus `_s<spare minutes>` (see [Earlier cases](#3-earlier-cases-v0-archived)). The case number comes from the file name.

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
| `constraints.max_wait` | int or `null` | Maximum minutes the traveller may wait at a POI before it opens. `null` = off = **no waiting allowed**. `null` in every current case. Kept because `llm_solution/checker.py` and `llm_solution/prompts.py` read it. |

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
6. Every constraint that is on holds.

**Goal:** return any plan that meets rules 1–6. There is no objective: total travel is not minimised or scored.

---

## 2. Output — `output/case_NNN.json`

The answer key for the input file with the same number.

```json
{
  "id": "inst_001",
  "solvable": true,
  "infeasibility_type": null
}
```

### Fields

| Field | Type | Meaning |
|---|---|---|
| `id` | string | Same as the input file's `id`. |
| `solvable` | bool | Whether a valid plan exists. `true` in every `case_NNN`, `false` in every `impossible_NNN`. |
| `infeasibility_type` | string or `null` | Why no plan exists, for an unsolvable case: `always_closed`, `window_clash`, `order_vs_window`, `order_cycle` or `day_capacity`. `null` if solvable. |

The answer key holds no plan. Many plans can be valid, so score a solver's plan by checking it against the rules above.

Removed from the earlier (optimisation) format: `planted_plan`, `best_travel` and `conflict_pois`.

---

## 3. Earlier cases (v0, archived)

All 69 cases have 5 days and 40 POIs and are solvable. `case_001`–`case_039` pass a CP-SAT gate: with 1 worker, CP-SAT finds a valid plan within 300 s on each of 5 random seeds, and the median of the 5 times is at least 30 s.

| Cases | Source | Visits | Count |
|---|---|---|---|
| `case_001`–`case_015` | 4 base instances (`d5_n40_01`–`04`), each at levels a–d except `d5_n40_03` at level d | 30 and 60 min mixed | 15 |
| `case_016`–`case_028` | Earlier 5-day cases (`T4_d5_n40_*`) that pass the same gate | 30 or 60 min | 13 |
| `case_029`–`case_039` | 3 more base instances (`d5_n40_05`–`07`), each at levels a–d except `d5_n40_07` at level d | 30 and 60 min mixed | 11 |
| `case_040`–`case_049` | Bridge cases: 10 of the hard cases, loosened (`d5_n40_hb*_d_s*`), all at level d | 30 and 60 min mixed | 10 |
| `case_050`–`case_069` | Hard cases (`d5_n40_hb*_d`), all at level d | 30 and 60 min mixed | 20 |

| Level | a | b | c | d |
|---|---|---|---|---|
| Cases | 10 | 11 | 9 | 39 |

In `case_001`–`case_015` and `case_029`–`case_039`, every open window is the same within a case (09:00 to a close between 17:00 and 18:07). `case_040`–`case_069` also have one window per case, from 09:00 to a close between 16:11 and 17:42. `case_016`–`case_028` have varied windows.

`case_050`–`case_069` are built to be hard. Each has 3 ordering rules (at least 2 with the two POIs on different days of the planted plan), `max_leg_travel` set to the planted plan's longest leg, and `min_rest` set to the longest rest the planted plan can take on every day (at least 38 min). CP-SAT (1 worker, seed 0) found no plan within 600 s on any of them, so solvability is proven by a planted plan, which is kept outside this repo. The CSP solver (`solution.py`, commit b925953) found a plan within 600 s on only `case_060` (72 s). They were `case_040`–`case_059` until the bridge cases were added.

`case_040`–`case_049` bridge the jump from `case_039` to the hard cases. `scripts/make_bridge.py` copies one hard case for each and loosens it by s spare minutes: 50, 40, 31, 25, 19, 15, 12, 10, 8 and 6, so each case keeps about 4/5 of the spare time of the one before.

- every window closes s minutes later
- `min_rest` is s minutes shorter, but at least 5
- `max_leg_travel` is s // 6 minutes longer
- only the first 1, 2 or 3 ordering rules are kept: 1 in `case_040`–`case_043`, 2 in `case_044`–`case_046`, 3 in `case_047`–`case_049`

Each change only allows more plans, so the hard case's planted plan still proves the bridge case solvable. The CSP solver also finds a plan for every bridge case. The hard case used at each step was picked so that the CSP solver's time rises step by step; the times are in [STATUS.md](STATUS.md#bridge-cases-case_040-to-case_049).

## 4. Impossible cases

`impossible_001`–`impossible_016` are unsolvable: each has one planted conflict that rules out every plan. They are smaller than the `case_NNN` files (1–3 days, 10–24 POIs) because they were built from the earlier practice set. Answer keys have `solvable: false` and an `infeasibility_type`:

| Type | Cases | Count |
|---|---|---|
| `always_closed` | 001–004 | 4 |
| `window_clash` | 005–008 | 4 |
| `order_vs_window` | 009–011 | 3 |
| `order_cycle` | 012 | 1 |
| `day_capacity` | 013–016 | 4 |

A correct answer for one of these is to report that no valid plan exists. Details and a proof for each case are in [IMPOSSIBLE.md](../archive/cases_v0/docs/IMPOSSIBLE.md).
