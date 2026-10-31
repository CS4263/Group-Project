# Status (v1)

This file covers the earlier 112-case set, now in `archive/cases_v1/` (case numbers below refer to it). The current set is in `docs/STATUS_v2.md`.

## The case set

112 cases: 4 graph types x 7 sizes x 4 constraint classes. Every case is solvable; the answer key in `output/` is `{"solvable": true, "infeasibility_type": null}`. The file format is unchanged ([SCHEMA.md](SCHEMA.md)).

File names follow the original numbering, `case_001.json` to `case_112.json`, numbered by type, then size, then class:

| Cases | Type |
|---|---|
| `case_001`–`case_028` | clustered |
| `case_029`–`case_056` | corner |
| `case_057`–`case_084` | oneway |
| `case_085`–`case_112` | uniform |

Within a type, each size takes 4 numbers in the order a, b, c, d, from 10x8 up to 11x10. For example `case_102` is uniform, 10x12, class b. The timing tables below give the 4 numbers for every size, and the figures show them on the x axis.

The `id` field inside each file keeps the generator name, `lad3_<type>_<days>x<per_day>_m<map>_<class>` (`case_102` is `lad3_uniform_10x12_m1_b`), as in the v0 set. The timing csvs use this id. It gives away the type and class, so `schemas.planner_view` drops `id` before the LLM sees a case, as before. These numbers restart at 001, so `case_001` here is not `case_001` in `archive/cases_v0/`.

### Graph types

All on a 40 x 40 area, travel in minutes (at least 3 per leg):

| Type | Layout |
|---|---|
| clustered | hotel (20, 20); POIs in 5 neighbourhoods |
| corner | hotel at the corner (0, 0); POIs uniform |
| oneway | hotel (20, 20); POIs uniform; each node has a height, so uphill legs cost up to 30% more and downhill up to 30% less (asymmetric travel) |
| uniform | hotel (20, 20); POIs uniform; symmetric straight-line travel (the control) |

### Sizes

Step 1 to 7 = days x POIs per day: 10x8, 10x9, 10x10, 10x11, 10x12, 10x13, 11x10.

### Constraint classes

All four use the map's own opening hours, and the base rules always apply (opening hours, visit lengths, each POI once, back at the hotel by 24:00, no waiting). The classes are not cumulative.

| Class | Rules |
|---|---|
| a | base rules only |
| b | a + 5 ordering pairs |
| c | a + `max_leg_travel` = the planted plan's longest leg + 8 min |
| d | a + `min_rest` = 0.6 x the longest rest the planted plan can take |

Each map is built with a planted plan, and every case is checked to accept it.

### Map rule

Each size has two maps, m1 and m2, built before any timing. A size uses m1; if any class on m1 found no valid plan in run 1, the size uses m2 for all four classes. The maps used are in `archive/cases_v1/docs/timing/median3/<type>/chosen.json`:

- clustered: m1 for all 7 sizes
- corner: m1, except 10x10 on m2 (class b on m1 hit the 1200 s limit)
- oneway: m1, except 10x9 and 10x11 on m2 (class b on m1 hit the 1200 s limit on both)
- uniform: m1 for all 7 sizes

No map was swapped by hand and no size was retuned after timing.

## Timing: CSP solver

Solver: Zhao Rui's CSP solution (`solution.py`). Time = wall time of `solution.solve` (setup + search), search limit 1200 s. Laptop with 16 logical cores, under WSL.

### Median of 3 runs, 10 solves in parallel

Each figure has one line per class. A point is one case: its x position is the size (with the 4 case numbers at that size, a to d left to right), its y value the wall time in seconds. The dashed line is the 1 minute floor.

Seconds. All 112 cases found a valid plan in all 3 runs; every median is at least 60 s and every search ended under 1200 s.

#### Clustered

| Cases (a–d) | Shape | Map | a | b | c | d |
|---|---|---|---|---|---|---|
| 001–004 | 10x8 | m1 | 74.0 | 73.0 | 77.4 | 89.4 |
| 005–008 | 10x9 | m1 | 102.6 | 621.6 | 100.3 | 100.5 |
| 009–012 | 10x10 | m1 | 136.6 | 133.5 | 141.8 | 139.1 |
| 013–016 | 10x11 | m1 | 184.9 | 166.6 | 179.9 | 199.0 |
| 017–020 | 10x12 | m1 | 222.5 | 207.4 | 221.8 | 211.4 |
| 021–024 | 10x13 | m1 | 261.3 | 260.6 | 257.1 | 258.7 |
| 025–028 | 11x10 | m1 | 369.6 | 344.2 | 362.1 | 366.8 |

Rise check: a rises, b NOT RISING, c rises, d rises. Class b breaks only at 10x9 (`case_006`, 621.6 s). The class b times for clustered were carried over from an earlier batch of the same instances (identical apart from the id).

![clustered](../archive/cases_v1/docs/timing/median3/clustered/fig_clustered.png)

#### Corner

| Cases (a–d) | Shape | Map | a | b | c | d |
|---|---|---|---|---|---|---|
| 029–032 | 10x8 | m1 | 98.2 | 96.6 | 95.4 | 98.7 |
| 033–036 | 10x9 | m1 | 129.3 | 129.6 | 127.4 | 130.1 |
| 037–040 | 10x10 | m2 | 170.2 | 142.9 | 141.2 | 141.3 |
| 041–044 | 10x11 | m1 | 216.6 | 219.7 | 214.0 | 209.6 |
| 045–048 | 10x12 | m1 | 275.7 | 277.8 | 284.4 | 279.8 |
| 049–052 | 10x13 | m1 | 316.0 | 326.6 | 309.0 | 310.3 |
| 053–056 | 11x10 | m1 | 436.0 | 438.8 | 447.4 | 432.3 |

Rise check: a rises, b rises, c rises, d rises. Load noise: 7 rows of run 3 were rerun after a pause with 7 solves in parallel instead of 10 (about 30% faster); they are the low value in their medians, so those medians come from runs 1 and 2. 10x10_m2_a (141 / 170 / 170 s) overlapped other work in runs 2 and 3, which puts a (`case_037`) about 28 s above b to d at 10x10.

![corner](../archive/cases_v1/docs/timing/median3/corner/fig_corner.png)

#### Oneway

| Cases (a–d) | Shape | Map | a | b | c | d |
|---|---|---|---|---|---|---|
| 057–060 | 10x8 | m1 | 72.6 | 73.8 | 73.4 | 77.1 |
| 061–064 | 10x9 | m2 | 98.8 | 98.6 | 97.0 | 112.3 |
| 065–068 | 10x10 | m1 | 132.4 | 135.2 | 125.8 | 140.2 |
| 069–072 | 10x11 | m2 | 163.7 | 190.9 | 158.8 | 171.3 |
| 073–076 | 10x12 | m1 | 207.2 | 205.8 | 212.3 | 210.5 |
| 077–080 | 10x13 | m1 | 256.8 | 259.9 | 261.6 | 269.6 |
| 081–084 | 11x10 | m1 | 353.5 | 350.1 | 343.6 | 764.8 |

Rise check: a rises, b rises, c rises, d rises. 10x9 and 10x11 are on m2. 11x10 d (`case_084`) is about 2.2 x the other classes in all 3 runs (761 to 780 s); it is the last size, so the line still rises.

![oneway](../archive/cases_v1/docs/timing/median3/oneway/fig_oneway.png)

#### Uniform

| Cases (a–d) | Shape | Map | a | b | c | d |
|---|---|---|---|---|---|---|
| 085–088 | 10x8 | m1 | 82.0 | 82.9 | 84.5 | 83.1 |
| 089–092 | 10x9 | m1 | 106.6 | 195.7 | 108.8 | 108.5 |
| 093–096 | 10x10 | m1 | 139.1 | 138.6 | 145.9 | 157.6 |
| 097–100 | 10x11 | m1 | 162.0 | 191.0 | 287.7 | 190.1 |
| 101–104 | 10x12 | m1 | 204.2 | 640.8 | 190.6 | 204.6 |
| 105–108 | 10x13 | m1 | 261.8 | 267.2 | 249.2 | 268.4 |
| 109–112 | 11x10 | m1 | 350.2 | 348.7 | 343.7 | 370.0 |

Rise check: a rises, b NOT RISING, c NOT RISING, d rises. Breaks: b at 10x9 (`case_090`, 195.7 s) > 10x10 (138.6 s); b at 10x12 (`case_102`, 640.8 s) > 10x13 (267.2 s); c at 10x11 (`case_099`, 287.7 s) > 10x12 (190.6 s). These are the same in all 3 runs (10x9 b 193 / 196 / 215; 10x12 b 674 / 641 / 624; 10x11 c 288 / 282 / 290), so they come from how hard that one map is for that one class, not from noise.

![uniform](../archive/cases_v1/docs/timing/median3/uniform/fig_uniform.png)

### One more run, 4 solves in parallel

All 112 cases once more, 4 at a time, longest first (81 min 46 s in total). Each solve took about 0.82 x its 3-run median. All 112 found a valid plan; the lowest time was 60.1 s (oneway 10x8 a, `case_057`), and every search ended under 1200 s. Results in `archive/cases_v1/docs/timing/procs4/` (`runs.csv`, `table.txt`, one figure per type). This run is kept separate and is not part of the medians above.

| Type | Rise check | Slow cases |
|---|---|---|
| clustered | a rises, b NOT RISING, c rises, d rises | 10x9 b (`case_006`) 543.9 s |
| corner | a rises, b rises, c rises, d rises | none |
| oneway | a rises, b rises, c rises, d rises | 11x10 d (`case_084`) 697.3 s (last size) |
| uniform | a rises, b NOT RISING, c NOT RISING, d rises | 10x9 b (`case_090`) 159.2 s, 10x12 b (`case_102`) 647.9 s, 10x11 c (`case_099`) 250.8 s |

The same cases are slow as in the 3-run medians, and the rise checks agree: running fewer solves at once makes every case faster but does not change which ones break the rise.

## Files

- `archive/cases_v1/input/`, `archive/cases_v1/output/`: the 112 cases and answer keys.
- `archive/cases_v1/docs/timing/median3/<type>/`: `runs_1.csv` to `runs_3.csv` (run 1 also has the m1 rows of sizes that moved to m2), `chosen.json`, `medians.csv` (its `case` column is the size step 1 to 7, not the file number), `table.txt` (the rise check), `fig_<type>.png` and `.pdf`.
- `archive/cases_v1/docs/timing/procs4/`: `runs.csv`, `table.txt`, and `<type>/medians.csv` (one run each) with `fig_<type>.png` and `.pdf`.

## Open

- The rise breaks (clustered b; uniform b and c) are reported as they are. Whether to keep them as a finding or try other maps for those cases is not decided.
- The case pictures (`scripts/draw_cases.py`) have not been drawn for this set; the old pictures are in `archive/cases_v0/docs/`.
- No LLM results on this set yet.
