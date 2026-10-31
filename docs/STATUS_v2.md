# Status (v2)

This file covers the current case set in `input/` and `output/`. The earlier sets are in `archive/cases_v1/` (`docs/STATUS_v1.md`) and `archive/cases_v0/` (`docs/STATUS_v0.md`).

## The case set

72 cases: 3 graph types x 6 sizes x 4 constraint classes, 5 to 7 days and 45 to 56 POIs. Every case is solvable; the answer key in `output/` is `{"solvable": true, "infeasibility_type": null}`. The file format is unchanged ([SCHEMA.md](SCHEMA.md)).

Files are `case_001.json` to `case_072.json`, numbered by type, then size, then class:

| Cases | Type |
|---|---|
| `case_001`–`case_024` | clustered |
| `case_025`–`case_048` | corner |
| `case_049`–`case_072` | uniform |

Within a type, each size takes 4 numbers in the order a, b, c, d. For example `case_062` is uniform, 6x9, class b. These numbers restart at 001, so they are not the numbers in the archived sets.

The `id` field inside each file keeps the generator name, `lad3_<type>_<days>x<per_day>_m<map>_<class>`, as in the earlier sets. The timing csvs use this id.

### Graph types

As in v1 ([STATUS_v1.md](STATUS_v1.md#graph-types)). The oneway type has no cases in this set.

### Sizes

Days x POIs per day: 5x9, 6x8, 5x10, 6x9, 5x11, 7x8.

### Constraint classes

As in v1: a = base rules; b = a + 5 ordering pairs; c = a + `max_leg_travel` of the planted plan's longest leg + 8 min; d = a + `min_rest` of 0.6 x the longest rest the planted plan can take. The classes are not cumulative. Each case is checked to accept the planted plan.

### Windows, and how the cases were chosen

At these sizes the v1 recipe solves in seconds, so each POI here has its own window: its visit length + W minutes, around its visit in the planted plan. All classes at a size share one map, but each class has its own W (`widths.json`). So classes at one size differ in windows as well as in their constraint: compare along a line, not between lines.

**The rise comes from selection.** Solve time does not change steadily with W, so each W was chosen by solving with the CSP solver and keeping the case whose time fit a rising curve. The figures show the cases that were picked. They do not show that solve time grows with size or with a class of constraint. Maps and W were also searched per cell, and some target bands were widened along the way.

## Timing: CSP solver

Solver: `solution.py`, 1 core. Time = wall time of `solution.solve` (setup + search). Laptop with 16 logical cores, under WSL, median of 3 runs at about 10 solves in parallel. All 72 cases found a valid plan in all 3 runs. Times depend on load: the same instances took up to 2.4 x longer at 15 solves at once.

The smoothing goal was every step 1.1 to 2 x the one before, with every case at least 60 s. It is only partly met:

| Result | Lines |
|---|---|
| Smooth | corner a |
| Rises, with a large jump or a flat step | clustered a, b, d; corner d |
| Falls at some step, or otherwise breaks | clustered c; corner b, c; uniform a, b, c, d |

Under 60 s: `case_003` (50.6 s), `case_028` (57.0 s), `case_062` (45.5 s).

### Clustered

| Cases | Size | Map | a | b | c | d |
|---|---|---|---:|---:|---:|---:|
| 001–004 | 5x9 | m2 | 110.8 | 65.9 | 50.6 | 73.9 |
| 005–008 | 6x8 | m4 | 176.7 | 138.7 | 160.9 | 107.9 |
| 009–012 | 5x10 | m3 | 187.8 | 186.4 | 177.7 | 171.6 |
| 013–016 | 6x9 | m2 | 234.5 | 257.5 | 242.1 | 237.4 |
| 017–020 | 5x11 | m2 | 294.4 | 519.6 | 241.7 | 670.4 |
| 021–024 | 7x8 | m4 | 632.1 | 650.1 | 456.0 | 872.8 |

![clustered](timing/median3/clustered/fig_clustered.png)

### Corner

| Cases | Size | Map | a | b | c | d |
|---|---|---|---:|---:|---:|---:|
| 025–028 | 5x9 | m3 | 64.2 | 74.4 | 97.9 | 57.0 |
| 029–032 | 6x8 | m4 | 126.8 | 121.3 | 107.7 | 132.1 |
| 033–036 | 5x10 | m4 | 171.5 | 145.1 | 170.6 | 256.0 |
| 037–040 | 6x9 | m2 | 224.6 | 283.3 | 206.1 | 377.2 |
| 041–044 | 5x11 | m3 | 424.5 | 173.0 | 155.1 | 470.4 |
| 045–048 | 7x8 | m2 | 519.5 | 572.8 | 468.4 | 591.1 |

![corner](timing/median3/corner/fig_corner.png)

### Uniform

| Cases | Size | Map | a | b | c | d |
|---|---|---|---:|---:|---:|---:|
| 049–052 | 5x9 | m1 | 73.1 | 97.5 | 120.8 | 61.9 |
| 053–056 | 6x8 | m3 | 114.0 | 130.3 | 107.3 | 76.8 |
| 057–060 | 5x10 | m1 | 147.5 | 67.0 | 187.4 | 177.4 |
| 061–064 | 6x9 | m2 | 191.6 | 45.5 | 200.7 | 129.1 |
| 065–068 | 5x11 | m3 | 431.6 | 268.4 | 190.5 | 189.6 |
| 069–072 | 7x8 | m1 | 409.9 | 312.6 | 578.5 | 277.1 |

![uniform](timing/median3/uniform/fig_uniform.png)

## Timing: CP-SAT

`pilot_v6/cpsat.py` from the experiment folder, outside this repo: feasibility, no objective, no hint. 8 workers, limit 1200 s, 1 run, seed 0, 2 solves at once. 71 of 72 found a valid plan. `case_068` timed out (CSP 189.6 s).

The median CSP time / CP-SAT time on solved cases is 55 x, but this is not like for like: CP-SAT has 8 workers and the CSP solver 1 core. CP-SAT is slower than the CSP solver on `case_064` (248.8 s against 129.1 s) and `case_066` (322.5 s against 268.4 s). Its times do not rise with size: 7x8 takes 0.8 to 85.5 s, 5x11 up to 324.6 s.

Seconds:

| Cases | Clustered a, b, c, d | Cases | Corner a, b, c, d | Cases | Uniform a, b, c, d |
|---|---|---|---|---|---|
| 001–004 | 0.2, 0.2, 0.2, 0.7 | 025–028 | 0.9, 0.3, 0.2, 26.5 | 049–052 | 1.8, 2.7, 1.8, 8.2 |
| 005–008 | 1.5, 2.3, 1.4, 9.2 | 029–032 | 1.8, 1.4, 1.2, 5.2 | 053–056 | 7.6, 2.0, 2.4, 68.7 |
| 009–012 | 3.5, 1.3, 1.6, 31.9 | 033–036 | 8.5, 2.6, 8.4, 121.4 | 057–060 | 1.5, 1.4, 0.6, 40.7 |
| 013–016 | 1.3, 2.0, 0.4, 5.9 | 037–040 | 0.8, 0.5, 0.8, 3.2 | 061–064 | 9.3, 9.2, 93.5, 248.8 |
| 017–020 | 202.7, 61.1, 31.7, 88.0 | 041–044 | 15.2, 29.3, 9.8, 35.1 | 065–068 | 324.6, 322.5, 14.5, timeout |
| 021–024 | 3.3, 5.9, 5.4, 27.1 | 045–048 | 1.0, 0.8, 0.8, 15.6 | 069–072 | 6.8, 4.2, 3.9, 85.5 |

## Files

- `input/`, `output/`: the 72 cases and answer keys, byte-identical to the instances timed in the experiment folder.
- `docs/timing/median3/<type>/`: `runs_1.csv` to `runs_3.csv`, `medians.csv` (its `case` column is the size step 1 to 6, not the file number), `widths.json`, `fig_<type>.png` and `.pdf`.
- `docs/timing/cpsat/results.csv`: the CP-SAT run.
- `archive/cases_v1/`: the 112 cases, their answer keys and their timing.

## Open

- A second smoothing pass was stopped on 2026-10-31 before it produced any measured results, so the rise breaks above stand as measured.
- The case pictures (`scripts/draw_cases.py`) have not been drawn for this set.
- No LLM results on this set yet.
