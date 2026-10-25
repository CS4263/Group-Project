# Impossible Test Cases

16 unsolvable cases: `input/impossible_NNN.json`, with answer keys in `output/impossible_NNN.json`. Both use the CSP format in [SCHEMA.md](SCHEMA.md). Each answer key holds only `id`, `solvable: false` and `infeasibility_type`.

Each case is a copy of a solvable case from the earlier practice set (1–3 days, 10–24 POIs) with one planted conflict. The conflict alone makes the case unsolvable, whatever the rest of the instance is. The **Base** column names that earlier case. Those base cases were replaced by the current 5-day, 40-POI `case_NNN` files, so `case_001` in this table is not today's `case_001`. The 16 cases were restored from git history (the commit before `5530e85`) and their answer keys converted from the earlier optimisation format.

`scripts/make_impossible.py` built every case and asserts why its conflict can't be met. It reads the earlier base cases and writes the earlier answer-key format, so it does not run as-is on the current `input/`.

The **Check** column: ✅ with a time means CP-SAT (`pilot_v6/cpsat.py`, 1 worker, seed 0, 60 s limit) proved the case infeasible. The three `day_capacity` cases that ran out of time are proved by counting instead: each POI's visit plus its cheapest incoming leg adds up to more minutes than the trip has.

| Case | Base (earlier set) | Tier / dur / level | Type | Planted conflict | Conflict POIs | Why it's impossible | Check |
|---|---|---|---|---|---|---|---|
| impossible_001 | case_001 | T1 n10 / 60 / a | `always_closed` | P1 `hours` → `[null]` | P1 | Never open | ✅ 0.02 s |
| impossible_002 | case_021 | T2 n15 / 60 / a | `always_closed` | P1 `hours` → `[null, null]` | P1 | Closed on both days | ✅ 0.02 s |
| impossible_003 | case_043 | T3 n24 / 30 / c | `always_closed` | P1 window `[600, 620]` on every day | P1 | The 20-min window is shorter than the 30-min visit | ✅ 0.08 s |
| impossible_004 | case_016 | T1 n15 / 30 / d | `always_closed` | P1 window `[600, 620]` | P1 | Same as 003, on one day with every constraint on | ✅ 0.02 s |
| impossible_005 | case_005 | T1 n10 / 30 / a | `window_clash` | P1 and P2 both `[600, 630]` | P1, P2 | Both visits must start at exactly 600 | ✅ 0.02 s |
| impossible_006 | case_029 | T2 n15 / 60 / a | `window_clash` | P1 and P2 open only on day 2, both `[720, 780]` | P1, P2 | Both are forced into the same slot | ✅ 0.03 s |
| impossible_007 | case_049 | T3 n24 / 30 / a | `window_clash` | P1 and P2 open only on day 3, both `[900, 960]` | P1, P2 | 30 + 25 travel + 30 > 60 | ✅ 0.31 s |
| impossible_008 | case_064 | T3 n24 / 60 / d | `window_clash` | P1 and P2 both `[660, 720]` on every day | P1, P2 | They clash on every day | ✅ 0.30 s |
| impossible_009 | case_002 | T1 n10 / 60 / b | `order_vs_window` | `P1 before P2`; P1 `[900, 1000]`, P2 `[600, 700]` | P1, P2 | P1 ends at 960 at the earliest, but P2 must start by 640 | ✅ 0.00 s |
| impossible_010 | case_018 | T2 n15 / 30 / b | `order_vs_window` | `P2 before P3`; P2 open only on day 2, P3 only on day 1 | P2, P3 | The order goes against the days | ✅ 0.01 s |
| impossible_011 | case_051 | T3 n24 / 30 / c | `order_vs_window` | `P1 before P2 before P3`; P1 open only on day 3, P3 only on day 1 | P1, P2, P3 | A chain of 3, each pair fine on its own | ✅ 0.04 s |
| impossible_012 | case_040 | T2 n15 / 60 / d | `order_cycle` | `P2 before P3` and `P3 before P2` | P2, P3 | The ordering rules contradict each other | ✅ 0.02 s |
| impossible_013 | case_013 | T1 n15 / 30 / a | `day_capacity` | All windows `[0, 1440]`, travel ×8 | all 15 | Cheapest incoming legs + 450 min of visits > 1440 | ✅ by count: 1506 > 1440 min |
| impossible_014 | case_010 | T1 n15 / 60 / b | `day_capacity` | All windows `[0, 1440]`, travel ×4 | all 15 | Cheapest incoming legs + 900 min of visits > 1440 | ✅ by count: 1488 > 1440 min |
| impossible_015 | case_037 | T2 n15 / 60 / a | `day_capacity` | P1–P6 open only on day 1, all `[480, 720]` | P1–P6 | 6 × 60 = 360 min of visits > 240 min available | ✅ 0.04 s |
| impossible_016 | case_066 | T3 n24 / 30 / b | `day_capacity` | All windows `[0, 1440]` on every day, travel ×20 | all 24 | Cheapest incoming legs + 720 min of visits > 3 × 1440 | ✅ by count: 4480 > 4320 min |

## Coverage

- **Types:** 4 `always_closed`, 4 `window_clash`, 3 `order_vs_window`, 1 `order_cycle`, 4 `day_capacity`
- **Tiers:** 6 in T1, 5 in T2, 5 in T3
- **Visit length:** 8 cases at 30 min, 8 at 60 min
- **Levels:** a–d all appear

## Notes

- In `day_capacity` cases that scale travel, every time window is widened to the full day. This makes travel the only cause.
- The rules planted in `order_*` cases are added after the base case's existing ordering rules.
- `order_cycle` is a new `infeasibility_type`. It covers the proposal's "contradictory ordering rules".
- `pilot_v6/checker.validate_instance` reports impossible_001–004 as malformed (a POI closed on every day, or a window shorter than its visit). That is the planted conflict, not damage, but a pipeline that validates inputs first will reject these four before any solver sees them.

## Timetables

Legend: `░` open window · `·` closed · `█` visit · `─` travel · `✗` past closing time. Each `try` row is the earliest that order can possibly run.

### impossible_001 · `always_closed` · 1 day(s), 10 POIs

P1 is closed on every day, so it can never be visited.

| POI | Day 1 |
|---|---|
| P1 | closed |

### impossible_002 · `always_closed` · 2 day(s), 15 POIs

P1 is closed on every day, so it can never be visited.

| POI | Day 1 | Day 2 |
|---|---|---|
| P1 | closed | closed |

### impossible_003 · `always_closed` · 3 day(s), 24 POIs

P1's window is 20 min, but its visit lasts 30 min. The visit runs past closing time even if it starts the moment P1 opens.

```
Day 1, 2, 3 (identical)
                09:00       10:00       11:00
P1 open         ············░░░░····················
P1 visit                    ████✗✗
                (1 char = 5 min)
```

### impossible_004 · `always_closed` · 1 day(s), 15 POIs

P1's window is 20 min, but its visit lasts 30 min. The visit runs past closing time even if it starts the moment P1 opens.

```
Day 1
                09:00       10:00       11:00
P1 open         ············░░░░····················
P1 visit                    ████✗✗
                (1 char = 5 min)
```

### impossible_005 · `window_clash` · 1 day(s), 10 POIs

Both POIs share the window 10:00–10:30. Whichever goes first, the second visit ends after closing: 57 min late for P1→P2, 57 min late for P2→P1.

```
Day 1
                09:00       10:00       11:00       12:00
P1 open         ············░░░░░░······························
P2 open         ············░░░░░░······························
try P1→P2                   ██████──────✗✗✗✗✗✗
try P2→P1                   ██████──────✗✗✗✗✗✗
                (1 char = 5 min)
```

### impossible_006 · `window_clash` · 2 day(s), 15 POIs

Both POIs share the window 12:00–13:00. Whichever goes first, the second visit ends after closing: 84 min late for P1→P2, 84 min late for P2→P1.

```
Day 2; closed on the other days
                11:00       12:00       13:00       14:00       15:00
P1 open         ············░░░░░░░░░░░░····································
P2 open         ············░░░░░░░░░░░░····································
try P1→P2                   ████████████─────✗✗✗✗✗✗✗✗✗✗✗✗
try P2→P1                   ████████████─────✗✗✗✗✗✗✗✗✗✗✗✗
                (1 char = 5 min)
```

### impossible_007 · `window_clash` · 3 day(s), 24 POIs

Both POIs share the window 15:00–16:00. Whichever goes first, the second visit ends after closing: 25 min late for P1→P2, 25 min late for P2→P1.

```
Day 3; closed on the other days
                14:00       15:00       16:00       17:00
P1 open         ············░░░░░░░░░░░░························
P2 open         ············░░░░░░░░░░░░························
try P1→P2                   ██████─────█✗✗✗✗✗
try P2→P1                   ██████─────█✗✗✗✗✗
                (1 char = 5 min)
```

### impossible_008 · `window_clash` · 3 day(s), 24 POIs

Both POIs share the window 11:00–12:00. Whichever goes first, the second visit ends after closing: 69 min late for P1→P2, 69 min late for P2→P1.

```
Day 1, 2, 3 (identical)
                10:00       11:00       12:00       13:00       14:00
P1 open         ············░░░░░░░░░░░░····································
P2 open         ············░░░░░░░░░░░░····································
try P1→P2                   ████████████──✗✗✗✗✗✗✗✗✗✗✗✗
try P2→P1                   ████████████──✗✗✗✗✗✗✗✗✗✗✗✗
                (1 char = 5 min)
```

### impossible_009 · `order_vs_window` · 1 day(s), 10 POIs

Rule `P1 before P2`. P1 can't finish before 16:00, but P2 has to start by 10:40.

```
                09:00 10:00 11:00 12:00 13:00 14:00 15:00 16:00 17:00 18:00
P1 open         ····································░░░░░░░░░░··············
P2 open         ······░░░░░░░░░░············································
try P1→P2                                           ██████──✗✗✗✗✗✗
                (1 char = 10 min)
```

### impossible_010 · `order_vs_window` · 2 day(s), 15 POIs

Rule `P2 before P3`. P2 must come first but opens no earlier than day 2, while P3 must come last but is open no later than day 1.

| POI | Day 1 | Day 2 |
|---|---|---|
| P2 (1st) | closed | 10:00–24:00 |
| P3 (2nd) | 10:00–24:00 | closed |

### impossible_011 · `order_vs_window` · 3 day(s), 24 POIs

Rules `P1 before P2`, `P2 before P3`. P1 must come first but opens no earlier than day 3, while P3 must come last but is open no later than day 1.

| POI | Day 1 | Day 2 | Day 3 |
|---|---|---|---|
| P1 (1st) | closed | closed | 10:00–24:00 |
| P2 (2nd) | 07:25–15:25 | closed | 07:25–15:25 |
| P3 (3rd) | 10:00–24:00 | closed | closed |

### impossible_012 · `order_cycle` · 2 day(s), 15 POIs

Rules `P2 before P3`, `P3 before P2` contradict each other. Neither POI can come first, whatever the windows are.

```
P2 ──▶ P3 ──▶ P2   (before ──▶ after)
```

### impossible_013 · `day_capacity` · 1 day(s), 15 POIs

Every POI is open all day, but each one still needs a leg to reach it. Even taking each POI's cheapest incoming leg, visits plus travel come to more than the whole trip.

```
available       ████████████████████████████████████████████████      1440 min (1 × 24 h)
visits          ███████████████                                        450 min
min travel      ███████████████████████████████████                   1056 min
needed          ██████████████████████████████████████████████████    1506 min ✗ 66 min over
```

### impossible_014 · `day_capacity` · 1 day(s), 15 POIs

Every POI is open all day, but each one still needs a leg to reach it. Even taking each POI's cheapest incoming leg, visits plus travel come to more than the whole trip.

```
available       ████████████████████████████████████████████████      1440 min (1 × 24 h)
visits          ██████████████████████████████                         900 min
min travel      ████████████████████                                   588 min
needed          ██████████████████████████████████████████████████    1488 min ✗ 48 min over
```

### impossible_015 · `day_capacity` · 2 day(s), 15 POIs

6 POIs are open only 08:00–12:00 on one day (240 min). Back to back with zero travel, the visits still need 360 min.

```
Day 1; closed on the other days
                07:00 08:00 09:00 10:00 11:00 12:00 13:00 14:00
all 6 open      ······░░░░░░░░░░░░░░░░░░░░░░░░··················
P1 visit              ██████
P2 visit                    ██████
P3 visit                          ██████
P4 visit                                ██████
P5 visit                                      ✗✗✗✗✗✗
P6 visit                                            ✗✗✗✗✗✗
                (1 char = 10 min)
```

### impossible_016 · `day_capacity` · 3 day(s), 24 POIs

Every POI is open all day, but each one still needs a leg to reach it. Even taking each POI's cheapest incoming leg, visits plus travel come to more than the whole trip.

```
available       ████████████████████████████████████████████████      4320 min (3 × 24 h)
visits          ████████                                               720 min
min travel      ██████████████████████████████████████████            3760 min
needed          ██████████████████████████████████████████████████    4480 min ✗ 160 min over
```
