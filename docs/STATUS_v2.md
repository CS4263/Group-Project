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

### Improved solver on all 72 cases

The medians above are from the earlier solver, which was used to choose the cases. The improved `solution.py` was then run on all 72 cases with `verify.py`: one case at a time, 1 run per case, on a teammate's machine. Time is the wall time of `solution.solve` (setup and search); `verify.py` checks every returned plan with its own rule code and never reads the answer keys. **The time limit is 800 s**: past it a case counts as a timeout.

The results come from three `verify.py` logs (in `logs/`, git ignored) and one rerun. In the run that covered `case_054` to `case_072`, verify.py's 180 s limit was in force and four cases hit it; the teammate reran those four with the 800 s limit: `case_059` then found a valid plan in 268.542 s (travel 638), and `case_054`, `case_055` and `case_067` ran past 800 s. Every other case finished well inside 800 s (the longest, `case_038`, took 443.5 s), so the 800 s limit applies to every case. `scripts/csp_logs_to_csv.py` collects the logs and the rerun into [csp_v2.csv](timing/csp_v2.csv) and checks that each case appears exactly once.

| | Clustered | Corner | Uniform | All 72 |
|---|---:|---:|---:|---:|
| Valid | 24 | 24 | 21 | 69 |
| Timeout at 800 s | 0 | 0 | 3 | 3 |
| Invalid or unproven | 0 | 0 | 0 | 0 |
| Median time | 0.83 s | 9.99 s | 1.52 s | 2.66 s |
| Longest valid solve | 334.3 s | 443.5 s | 268.5 s | 443.5 s |
| Under 1 s / under 10 s / over 60 s | 13 / 14 / 4 | 7 / 12 / 9 | 11 / 17 / 6 | 31 / 43 / 19 |

- **The improved solver is far faster than the one the cases were chosen with.** On clustered, its median is 0.83 s against the earlier 211.1 s, and it is faster on 23 of 24 cases. The rising curves above no longer describe it: its time follows size only weakly (Spearman +0.27 over all 72; +0.58 on corner, +0.16 on clustered and uniform).
- **Its time is bimodal.** 31 cases solve in under 1 s, but 19 take over 60 s and 3 do not finish in 800 s. By size, the medians range from 0.6 s (6x8) to 39.0 s (5x10).
- **All three timeouts are uniform cases** (`case_054` and `case_055` at 6x8, `case_067` at 5x11), and the final LLM stack returned valid plans for all three.
- **The same 800 s limit applies to the LLM** when the two are compared: 4 final-stack cases ran past it and count as timeouts (`outcome_800s` in `docs/timing/llm/final_stack_cases.csv`), leaving it valid on 65 of 72.

## Timing: CP-SAT

CP-SAT is planned to be adapted for use as our checker, not as Solution A. Solution A remains the CSP backtracking solver. The timings below record the existing CP-SAT experiment; CP-SAT comparisons have been removed from [TRADEOFF.md](TRADEOFF.md).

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

## LLM solution

Clustered cases (`case_001` to `case_024`), except [Selected stack on corner and uniform](#selected-stack-on-corner-and-uniform), which covers `case_025` to `case_072`; the evaluation plan below also specifies API Base runs on corner and uniform. Model `claude-sonnet-5-5` at low effort, called through the Claude CLI (`--client cli`) with tools off and an empty working folder, one call at a time, 1 run per case. Time = wall time of the whole workflow, including CLI startup. Machine: a Mac, not the laptop used for the CSP and CP-SAT timings. The S8 run was made on a second laptop (see [S8 results](#s8-results)).

Setups:

| Setup | Command options | What it adds |
|---|---|---|
| Base | `--config schema --prompt v5` | Structured output only |
| S4 stack | `--config schema_proof_verify --prompt v6` | Base, plus the proof rule (S1), a retry when an infeasible claim has no proof (S2), and a self review call (S4) |
| Kept stack | `--config schema_proof_verify_recheck --prompt v6` | The S4 stack, plus a second review of plans the first review calls incorrect, with no answer if still incorrect (S7) |
| S8 stack | `--config schema_proof_verify_recheck --prompt v11` | The kept stack, with every leg, arrival, duration and end written out in the answer (S8, not kept) |

Every call is scored separately, so one run of a stack also gives the result of its first call (Base + S1) and of each later safeguard on the same plans.

**Kept stack and reference.** The kept stack is Base + S1 + S2 + S4 + S7 (S7 was kept after its clustered run, see [S7 results](#s7-results)). It is the reference every new safeguard (S8 onward) is compared against. Base keeps its meaning: the plain LLM with structured output, so the report can show what each safeguard adds to the unprotected model.

**Base coverage.** The completed Base run covers clustered cases only. The evaluation plan adds API Base and final-stack comparisons on all three graph types. The first call of a safeguarded run is Base + S1, not an identical substitute for Base, even when no infeasibility claim occurs.

### Results

| | Base | S4 stack: first call (Base + S1) | S4 stack: after review (S4) |
|---|---:|---:|---:|
| Valid | 21 of 24 | 20 of 24 | 22 of 24 |
| False infeasible | 0 | 0 | 0 |
| Median time, all cases | 162 s | | 137 s |
| Median time, valid plans | 191 s | | 121 s |
| Range | 55 to 563 s | | 73 to 659 s |
| Total time | 1.4 h | | 1.43 h |
| Input / output tokens | 502k / 697k | | 1,063k / 741k |
| Cost at API prices ($2 / $10 per million) | $7.98 | | $9.54 |

- The review (S4) fixed 2 plans (`case_007`, `case_020`) and broke none. It took 14 to 28 s per case (median 17 s). On the 112 case set it damaged plans at 130 POIs; at 45 to 56 POIs it did not.
- S2 never fired: no run claimed infeasibility, which is expected since every case is solvable. S1 and S2 can only be judged on a set with impossible cases.
- Base failed `case_005` (early arrival, window open, duration), `case_012` (2 time mismatches) and `case_019` (1 time mismatch). The S4 stack failed `case_003` (2 POIs missing; the model said in its reason that it could not place them) and `case_015` (1 window close). The cases that fail differ between the two runs, so with 1 run per case the gap between 21 and 22 valid is within run to run noise.
- The planning call takes almost all the time. The review adds input tokens (it resends the instance), so the S4 stack costs about 20% more.

### Against the classical solvers

| Valid LLM plans faster than | Base | S4 stack |
|---|---|---|
| CSP median | 12 of 21 | 17 of 22 |
| CP-SAT | 2 of 21 (`case_017`, `case_020`) | 2 of 22 (`case_017`, `case_020`) |

The LLM time follows window slack W, not size. Spearman correlation of first call output tokens with W is -0.47 (Base) and -0.71 (S4 stack); with total POIs it is -0.20 and -0.21. This is the opposite of the classical solvers:

- Tight windows (5x9, W 56 to 61): the LLM is slowest here (196 to 659 s), while the CSP takes 51 to 111 s and CP-SAT under 1 s.
- Wide windows (5x11, W 162 to 187): the LLM takes 55 to 191 s, while the CSP takes 242 to 670 s and CP-SAT 31 to 203 s. Both LLM runs beat CP-SAT on `case_017` and `case_020`.

![time against size and window slack](timing/llm/fig_time_vs_size_and_window.png)

Time per case for the kept stack run, the CSP median and CP-SAT. Hollow circles are the kept stack's invalid plan (`case_007`) and its no answer (`case_021`). Against size, the CSP rises steadily (+0.96) while the LLM does not (-0.14). Against window slack, the LLM falls (-0.53).

![output tokens against size and window slack](timing/llm/fig_tokens_vs_size_and_window.png)

The LLM's first call output tokens, which set its time, averaged over the 3 runs (Base, S4 stack, kept stack) with the range as a bar. The mean falls with window slack (-0.61) and barely follows size (-0.20). The tightest windows (5x9, W 56 to 61) take 32k to 62k tokens on average; W above 160 takes 8k to 16k. The bars are long: the same case can take 2 to 3 times as many tokens in one run as in another.

**Caveat: W and size are not independent in this set.** W was chosen per class and size by CSP solve time, so it rises with size (Spearman +0.70 between W and total POIs). The two axes cannot be fully separated here. Two things point to slack, not size, as the LLM's driver: its correlation with size is weakly negative where a size effect would be positive, and the CSP's +0.63 against W is what its +0.96 against size predicts. A controlled sweep (the same instance with only W changed) would settle it. Both figures are drawn by `scripts/plot_llm_windows.py` from `docs/timing/llm/clustered.csv`.

The comparison is not like for like: different machines, the CSP on 1 core at about 10 solves at once, CP-SAT on 8 workers, and the LLM time includes CLI startup.

Seconds per case (W from `widths.json`). Base + S1 is the first call of the S4 run, so it shows only whether that plan was valid; its time is the first number in the next column. The S4 and S7 columns come from two separate runs. "inv" marks an invalid plan, "fixed" a plan the review fixed, "no answer" a plan S7 withheld:

| Case | Size, class | W | Base | Base + S1 | Base + S1 + S2 + S4: plan + review | Base + S1 + S2 + S4 + S7: plan + review (+ recheck) | CSP | CP-SAT |
|---|---|---:|---:|---|---:|---:|---:|---:|
| 001 | 5x9 a | 56 | 563 | valid | 562 + 17 | 260 + 14 | 110.8 | 0.2 |
| 002 | 5x9 b | 61 | 415 | valid | 344 + 14 | 293 + 15 | 65.9 | 0.2 |
| 003 | 5x9 c | 61 | 375 | inv | 631 + 28 (inv) | 368 + 17 | 50.6 | 0.2 |
| 004 | 5x9 d | 59 | 202 | valid | 181 + 15 | 316 + 15 | 73.9 | 0.7 |
| 005 | 6x8 a | 82 | 57 (inv) | valid | 82 + 18 | 75 + 15 | 176.7 | 1.5 |
| 006 | 6x8 b | 102 | 125 | valid | 65 + 16 | 82 + 16 | 138.7 | 2.3 |
| 007 | 6x8 c | 106 | 104 | inv | 83 + 18 (fixed) | 62 + 18 (inv) | 160.9 | 1.4 |
| 008 | 6x8 d | 109 | 163 | valid | 80 + 16 | 76 + 18 | 107.9 | 9.2 |
| 009 | 5x10 a | 108 | 71 | valid | 81 + 16 | 155 + 19 | 187.8 | 3.5 |
| 010 | 5x10 b | 88 | 477 | valid | 125 + 18 | 156 + 16 | 186.4 | 1.3 |
| 011 | 5x10 c | 108 | 161 | valid | 281 + 15 | 107 + 18 | 177.7 | 1.6 |
| 012 | 5x10 d | 132 | 96 (inv) | valid | 60 + 20 | 125 + 16 | 171.6 | 31.9 |
| 013 | 6x9 a | 78 | 315 | valid | 389 + 16 | 326 + 16 | 234.5 | 1.3 |
| 014 | 6x9 b | 105 | 76 | valid | 113 + 18 | 74 + 16 | 257.5 | 2.0 |
| 015 | 6x9 c | 72 | 294 | inv | 485 + 17 (inv) | 149 + 19 | 242.1 | 0.4 |
| 016 | 6x9 d | 112 | 267 | valid | 89 + 21 | 182 + 18 | 237.4 | 5.9 |
| 017 | 5x11 a | 187 | 191 | valid | 67 + 16 | 64 + 16 | 294.4 | 202.7 |
| 018 | 5x11 b | 187 | 78 | valid | 62 + 19 | 48 + 20 | 519.6 | 61.1 |
| 019 | 5x11 c | 184 | 55 (inv) | valid | 57 + 16 | 43 + 17 | 241.7 | 31.7 |
| 020 | 5x11 d | 162 | 67 | inv | 56 + 22 (fixed) | 54 + 17 | 670.4 | 88.0 |
| 021 | 7x8 a | 108 | 129 | valid | 132 + 17 | 151 + 23 + 21 (no answer) | 632.1 | 3.3 |
| 022 | 7x8 b | 108 | 155 | valid | 321 + 20 | 379 + 17 | 650.1 | 5.9 |
| 023 | 7x8 c | 124 | 298 | valid | 214 + 17 | 82 + 18 | 456.0 | 5.4 |
| 024 | 7x8 d | 120 | 322 | valid | 168 + 23 | 390 + 20 | 872.8 | 27.1 |

### What each safeguard did on these cases

- **S1 Proof rule and S2 Unproven claim retry: not exercised.** Neither run claimed infeasibility, and Base did not either, so there was nothing for them to correct. They stay in the stack for the impossible cases, where they were measured on the earlier case set (`docs/STATUS_v0.md`).
- **S4 Self review: effective.** As a detector it called 3 of the 4 invalid first plans incorrect (`case_003`, `case_007`, `case_020`), missed 1 (`case_015`, a visit ending after closing), and called all 20 valid first plans correct. It fixed 2 of the 3 it flagged. It cost $1.86 of the $9.54 run (most of it the resent instance) and a median 17 s per case.
- **A gap S4 leaves.** On `case_003` the review said "incorrect: P41 and P44 are never visited", could not fix it, and the workflow still returned that plan as the answer. S7 targets this.

### S7 Recheck of flagged plans

- **Problem it targets.** A plan the LLM's own review calls incorrect is still returned as an answer, so the user receives an invalid plan with nothing to warn them (`case_003`).
- **Trigger.** The S4 review's verdict is "incorrect". Plans the review calls correct are not touched.
- **What it does.** If the review gave a revised itinerary, one more review call (the same `verify_prompt`, unchanged) checks the revised itinerary. If that review says "correct", the revised itinerary is the answer, as under S4. If it says "incorrect", or the first review gave no revision, the run returns no answer (`flagged_by_review`) instead of a plan.
- **What it reads.** The instance and the LLM's own review verdicts. Never the checker.
- **Cost.** One extra call, only on flagged plans (3 of 24 in the S4 run).
- **How it is measured.** Within one run: every call is recorded, so the answer S4 alone would have returned (the first review's revision) and the answer after S7 are both scored on the same case. S7 can turn an invalid answer into an abstention (the aim), or a valid answer into an abstention when the second review wrongly says "incorrect" (the cost).
- **Code.** `recheck_flagged` in `llm_solution/workflow.py`. Run with `--config schema_proof_verify_recheck --prompt v6`.
- **Status.** Kept. It removed one invalid answer at the cost of one extra call on one case, and changed nothing where the review said "correct". The kept stack is now Base + S1 + S2 + S4 + S7.

### S7 results

1 run on the clustered cases, same model, effort, prompt and CLI client as the S4 run. The run stopped once at `case_022` on the subscription spend limit and was resumed; no case was lost or rerun.

| | S4 run | S7 run |
|---|---:|---:|
| First call valid (Base + S1) | 20 of 24 | 23 of 24 |
| Answer S4 alone gives (first review's revision) valid | 22 of 24 | 22 of 24 |
| Final: valid | 22 | 22 |
| Final: invalid plan returned as an answer | 2 | 1 |
| Final: no answer, flagged by the LLM's own review | | 1 |
| Reviews that said "incorrect" | 3 | 1 |
| Median time, all cases | 137 s | 155 s |
| Range | 73 to 659 s | 60 to 410 s |
| Total time | 1.43 h | 1.24 h |
| Input / output tokens | 1,063k / 741k | 1,113k / 629k |
| Cost at API prices | $9.54 | $8.51 |
| Valid plans faster than the CSP median | 17 of 22 | 17 of 22 |
| Valid plans faster than CP-SAT | 2 (`case_017`, `case_020`) | 2 (`case_017`, `case_020`) |

Within the S7 run, S7 changed one answer:

- **`case_021`.** The first plan was valid. The S4 review called it incorrect and "fixed" it into an invalid plan (P44 starts at 603, the traveller arrives at 607). The S7 recheck also said incorrect, so the run returned no answer instead of that invalid plan. S7 did what it is for: an invalid answer became a visible abstention. The valid first plan was lost by S4, not by S7.
- **Not reached by S7.** `case_007`: the review called a plan correct that gives P45 30 minutes instead of 60, so S7 never triggered. This is the review missing an error, which S7 cannot see; it is the target of a factored review (S9).

What this shows:

1. **S7 works as designed and costs almost nothing.** It ran one extra call (21 s) on the one flagged case and removed one invalid answer. Invalid plans returned as answers fell from 2 (what S4 alone gives in this run) to 1.
2. **The S4 review is weaker than the first run suggested.** In this run it fixed nothing, broke one valid plan (`case_021`) and missed one error (`case_007`). Across both runs: 2 fixed, 1 broken, 2 missed (`case_015`, `case_007`), and 1 false alarm on a valid plan. Whole-plan self review both misses errors and damages correct plans, as reported by Huang et al. (2023) and Stechly et al. (2024).
3. **Run to run noise is large.** The first call is identical in both runs (same prompt `v6`), yet it was valid on 20 of 24 in one and 23 of 24 in the other. Differences of 1 to 3 cases between runs are not evidence for or against a prompt change.

### S8 Worked times per stop

Built on the kept stack (Base + S1 + S2 + S4 + S7).

- **Problem it targets.** Invalid plans from time arithmetic, the most common failure on these cases: a start before the traveller arrives (`case_007` in the S4 run), an arrival before opening (`case_005`, `case_020`), times that do not add up (`case_012`, `case_019`), and a visit given the wrong length (`case_007` in the kept stack run, 30 minutes instead of 60). That is 6 of the 8 invalid first plans across the three runs (Base, S4 stack, kept stack); the other two are missing POIs (`case_003`) and a visit ending after closing (`case_015`). Each value is computed in the model's hidden reasoning and only the result is written down, so a slip leaves no trace the review can follow.
- **What it changes.** Prompt `v11`: `v6` with every stop written as `travel` (minutes of the leg into it, from the hotel, the previous stop or the rest), `arrive` (the departure before that leg plus `travel`), `start` (equal to `arrive`), `duration` (copied from the POI list) and `end` (`start` plus `duration`), and every day gaining `return_travel` before `return`. The schema requires the fields in that order, in plans and in the review's revised itinerary, so each number is written after the numbers it is added from. The worked example's answer carries the fields. This absorbs S6 (`v10`, the `duration` field), which was not concluded.
- **What it reads.** The instance and the model's own output only. No code fills in, checks or corrects any of the new fields; the checker ignores them and scores `start`, `end`, `depart`, `rest` and `return` as before.
- **How it is measured.** Across runs, against the kept stack run: it changes the first call, so it cannot be scored within one run. Because the valid count moves by 1 to 3 cases from noise alone, the main measure is the number of time arithmetic violations (arrival, start, duration, end and return mismatches) in first plans, then output tokens and time, since writing out more fields may cost tokens or save hidden reasoning.
- **Code.** `WORKED_STOPS_FIELD`, `WORKED_RETURN_FIELD` and `with_worked_times` in `llm_solution/prompts.py`; `worked_schema` in `llm_solution/schemas.py`. Run with `--config schema_proof_verify_recheck --prompt v11`.
- **Status.** Not kept, see [S8 results](#s8-results). It did not lower the number of first plans invalid from time arithmetic, the review missed its one error with the fields written out in full, and it costs about 17% more. The kept stack stays Base + S1 + S2 + S4 + S7 with prompt `v6`. Prompt `v11` stays in the code in case a field by field review (S9) needs the written out times.

### S8 results

1 run on the clustered cases, same model, effort, stack and CLI client as the kept stack run, prompt `v11`. It was made on a second laptop. This does not affect the times, which are almost all generation on the API side: 6.6 s per 1k output tokens here against 6.8 s in the kept stack run. The run stopped once after `case_022` on the usage limit and was resumed; no case was lost or rerun.

| | Kept stack run | S8 run |
|---|---:|---:|
| First call valid (Base + S1) | 23 of 24 | 23 of 24 |
| First plans invalid from time arithmetic | 1 (`case_007`, duration) | 1 (`case_010`, duration) |
| Answer S4 alone gives (first review's revision) valid | 22 of 24 | 23 of 24 |
| Final: valid | 22 | 23 |
| Final: invalid plan returned as an answer | 1 | 1 |
| Final: no answer, flagged by the LLM's own review | 1 | 0 |
| Reviews that said "incorrect" | 1 | 0 |
| First call output tokens, median | 18.9k | 19.7k |
| Review call, median | 17 s | 27 s |
| Median time, all cases | 155 s | 165 s |
| Range | 60 to 410 s | 86 to 659 s |
| Total time | 1.24 h | 1.39 h |
| Input / output tokens | 1,113k / 629k | 1,240k / 747k |
| Cost at API prices | $8.51 | $9.95 |
| Valid plans faster than the CSP median | 17 of 22 | 16 of 23 |
| Valid plans faster than CP-SAT | 2 (`case_017`, `case_020`) | 1 (`case_017`) |

What this shows:

1. **No gain on the measure S8 targets.** One first plan was invalid from time arithmetic in both runs, and both were a visit given the wrong length. The earlier runs had 3 such first plans (Base), 2 (S4 stack) and 1 (kept stack), so S8 sits inside the range the unchanged prompts already give.
2. **The written out sums were right; the error was in a copied input.** 1,231 of the 1,232 stops have every new field correct: `travel` matches the travel matrix, and `arrive`, `start`, `end` and `return_travel` add up. The one wrong field is `case_010`, Day 4, where P16 is written `duration: 30` although the POI list gives 60; its `end` is correctly added from the wrong 30. Writing a sum out does not catch a wrong number fed into it.
3. **The review did not use the trace.** S8 rested on the idea that a slip written down gives the review something to follow. The wrong duration was in plain sight and the review still called the plan correct, the same miss as `case_007` in the kept stack run. Catching it needs a check that compares each field with the instance, which is the aim of S9.
4. **It costs more, most of all where Solution B is strongest.** Output tokens rose 19%, cost 17% and total time 12%. The review call is 10 s slower, since it reads and rewrites the extra fields. On wide windows (W 130 and over) the first call's median output tokens rose from 8.0k to 13.7k and the median time from 71 to 121 s, so the band where the LLM beats the CSP by the most loses part of that lead, and `case_020` is no longer faster than CP-SAT.
5. **The better final count is noise.** 23 valid against 22, and no abstention, come from the review calling every plan correct: S4 broke nothing this time and S7 had nothing to do. `case_021`, which the S4 review broke in the kept stack run, was simply left alone here. With 1 to 3 cases moving between identical runs, one case is not evidence for S8.

### S9 Factored duration check

Built on the kept stack (Base + S1 + S2 + S4 + S7), prompt `v6`.

- **Problem it targets.** A visit given the wrong length, which the whole plan review misses: `case_007` in the kept stack run (P45, 30 minutes instead of 60) and `case_010` in the S8 run (P16, the same swap). The review called both plans correct. On `case_010` the slip sits in a run of 30 minute POIs on Day 4 (P27, P16, P21, P24, P2), and P16 is the only 60 minute one among them.
- **Trigger.** Every plan that comes out of the kept stack.
- **What it does.** One narrow call, after Chain-of-Verification (Dhuliawala et al. 2023). The LLM gets only the POI durations and the plan's visits, listed in the order of the POI list rather than the day's sequence, so each visit lines up with its POI. For each visit it copies the listed duration, then writes end minus start, then says whether the two match; the schema fixes that order. If it marks any visit as not matching, one more call gets the full instance, the plan and the LLM's own mismatch lines, and returns a corrected itinerary, which becomes the answer. A reply that is not a plan keeps the earlier plan.
- **What it reads.** The instance and the LLM's own output only. Code lists the plan's visits and writes the mismatch lines from the LLM's own lookup; it never compares a duration itself.
- **Cost.** One call on every plan (about 9 s, 3.5k input and 1.5k output tokens, about $0.02), plus one fix call on flagged plans.
- **How it is measured.** First by replay: the S9 calls alone, on the exact plans earlier runs returned, since rerunning a case makes a new plan that may not repeat the slip. Then a full clustered run against the kept stack, which must also count false alarms (a valid plan flagged and sent to a fix call).
- **Code.** `duration_check_prompt` and `duration_fix_prompt` in `llm_solution/prompts.py`, `DURATION_CHECK_SCHEMA` in `llm_solution/schemas.py`, `check_durations` in `llm_solution/workflow.py`. Replay with `scripts/replay_duration_check.py`. Run with `--config schema_proof_verify_recheck_durations --prompt v6`.
- **Status.** Experimental. The replay fixed both failed plans. In the completed API clustered run, S9 checked 18 already-valid plans, raised no flags and changed no answers. The six abstentions occurred before S9. The focused run without S4/S7 repaired one duration error but did not increase valid completion; compare S1 + S4 + S9 without S7 before selecting the final stack.

### S9 replay

Through the Claude API (`--client api`), same model and effort, 1 call per step. The S8 plan was cut to the `v6` fields first, so it reads as a `v6` plan with the same slip.

| Plan replayed | Plan | Flagged | Check call | Fix call | Answer |
|---|---|---|---:|---:|---|
| `case_010`, S8 run | invalid: P16 runs 30 minutes, the POI list gives 60 | P16 | 9.8 s, 1.5k output tokens | 39 s, 4.9k | valid |
| `case_007`, kept stack run | invalid: P45 runs 30 minutes, the POI list gives 60 | P45 | 7.5 s, 1.5k | 88 s, 12.2k | valid |
| `case_010`, kept stack run (control) | valid | nothing | 9.0 s, 1.5k | none | valid |

1. **The narrow check finds what the whole plan review missed.** All 148 lookups were correct, and in each failed plan exactly the wrong visit was flagged.
2. **The fix call is the costly part** (39 to 88 s), but it runs only on flagged plans. In the kept stack and S8 runs that would be 2 of 48 answers, if the check flags nothing else.
3. **No false alarm on the one valid plan tried.** One control is not a false alarm rate; the full run gives it.
4. **API times are a little lower than CLI times**, since the API has no CLI startup.

### S9 full clustered run through the API

Config `schema_proof_verify_recheck_durations`, prompt `v6`, `claude-sonnet-5-5`, low effort, one run on each of `case_001` to `case_024`. Saved in `results/cases_v2/api/schema_proof_verify_recheck_durations_claude-sonnet-5-5_low_v6/`.

- **Final answers:** 18 valid, 0 invalid, 6 abstentions. Valid completion is 75%; validity among returned answers is 100%.
- **Intermediate plans, scored by the repository checker:** 22 first plans were valid. S4 fixed the two invalid plans (`case_019`, `case_024`) but produced invalid revisions of five valid plans (`case_005`, `case_006`, `case_007`, `case_013`, `case_015`). S7 withheld those five revisions and the valid revision of `case_008`.
- **S9 contribution:** 18 duration checks on already-valid plans, no mismatches flagged and no fix calls. The checks added 148.2 s in total, averaging 8.2 s per checked plan. Both four-call cases used an S7 recheck, not an S9 fix.
- **Efficiency:** median workflow time 181.7 s; 1,275,819 input tokens and 732,803 output tokens. Initial plan calls took 4,620.2 s of 5,152.0 s total model-call time, about 90%.

Comparison with the recorded CSP medians, joined by case number to `docs/timing/llm/clustered.csv`. Workflow times include all calls, including those ending in abstention:

| Window slack W | Cases | CSP median seconds | S9 stack median seconds | Valid answers | Valid answers faster than CSP |
|---|---:|---:|---:|---:|---:|
| Under 80 | 6 | 92.4 | 371.0 | 4 | 0 of 4 |
| 80 to under 130 | 13 | 187.8 | 175.4 | 9 | 8 of 9 |
| 130 and over | 5 | 294.4 | 104.2 | 5 | 5 of 5 |
| All | 24 | 211.1 | 181.7 | 18 | 13 of 18 |

The wide-window pattern in [TRADEOFF.md](TRADEOFF.md) also appears here: all five wide-window cases returned valid plans faster than CSP, with a ratio of group medians of about 2.8. This is an association on selected instances, not evidence that slack alone causes the speed difference. CSP timings retain their recorded hardware/load conditions; this S9 run uses API while the earlier LLM runs use CLI.

### Focused S9 clustered run without S4/S7

Config `schema_proof_durations`, prompt `v6`, `claude-sonnet-5-5`, low effort, API, one run per clustered case. This is Base + combined S1 (old S1/S2) + S9. Saved in `results/cases_v2/api/schema_proof_durations_claude-sonnet-5-5_low_v6/`.

**Outcome:** 21 of 24 valid (87.5%), 3 invalid, no abstentions. The initial answers already contained 21 valid plans, and all remained valid. S9 checked 23 plans, flagged one real duration mismatch and requested one fix. No false alarms were observed. Valid completion did not increase.

| Case | Failure | What S9 did |
|---|---|---|
| `case_015` | Generation reached the output-token limit, leaving no parseable itinerary | Did not run; the evaluator records this as invalid |
| `case_017` | P37 lasted 30 minutes instead of 60; P51 also ended after closing | Detected and fixed P37's duration; the closing-time violation remained |
| `case_019` | Arrival and visit start at P22 were before opening | Flagged nothing; opening-time errors are outside its duration-only scope |

**Cost:** the 23 duration checks took 198.0 s and the one fix took 9.6 s, adding 207.6 s in total. Median workflow time was 140.1 s. Total model-call time was 6,035.8 s, of which initial generation took 5,828.1 s. Usage was 604,519 input tokens and 826,895 output tokens. S2's proof retry never fired.

| Measure | Full S4 + S7 + S9 API run | Focused S9 API run |
|---|---:|---:|
| Valid answers | 18 | 21 |
| Invalid answers | 0 | 3 |
| Abstentions | 6 | 0 |
| Median workflow seconds | 181.7 | 140.1 |
| Total model-call seconds | 5,152.0 | 6,035.8 |
| Valid answers faster than CSP | 13 of 24 cases | 14 of 24 cases |

Successful speed wins require both a valid final answer and workflow time below the recorded CSP median for that case:

| Window slack W | Cases | Focused S9 valid answers | Focused S9 successful speed wins | Full S9 successful speed wins |
|---|---:|---:|---:|---:|
| Under 80 | 6 | 5 | 0 | 0 |
| 80 to under 130 | 13 | 13 | 11 | 8 |
| 130 and over | 5 | 3 | 3 | 5 |

The focused run gained speed wins on `case_005`, `case_006` and `case_007`, but lost them on `case_017` and `case_019` because their final plans were invalid. The median improved while total call time increased, so this run was not uniformly faster. Different initial generations prevent attributing the changes solely to removing S4/S7.

**Interpretation:** S9 repaired a duration error without observed damage, although valid completion did not increase in this run. Targeted constraint repair is a useful safeguard outcome even when another violation leaves the itinerary invalid. The earlier CLI S4 and S7 stacks each returned 22 valid answers; differences between these runs do not establish a winner. The completed API comparisons and final selection rationale are recorded below.

### Planned S1 + S4 + S9 comparison without S7

Config `schema_proof_verify_durations`, prompt `v6`: structured output, combined S1, one S4 review, then S9 on the surviving plan. S7 is disabled. The workflow uses only the model's review and duration judgments; the external checker scores outputs afterward.

**Question:** does focused duration verification after whole-plan review improve valid completion, and at what latency and token cost? Compare with focused S1 + S9 to assess broad review, and with the full S1 + S4 + S7 + S9 run to assess the trade-off from rechecking and withholding answers. Removing abstention alone is not success: in the completed full run, S7 withheld five invalid S4 revisions and one valid revision. Returning those revisions without fixing them would increase invalid answers.

Score the first plan, S4 revision and S9 result separately. Record corrections, damage, missed errors, invalid answers, abstentions and overhead. A fresh run evaluates the complete configuration but does not isolate effects from generation variability. An optional targeted replay of S9 on the six saved S4 revisions withheld by S7 would test those same revisions directly; it has not been run.

### S10 Focused temporal consistency verification

**Selected stack for final evaluation:** Base + combined S1 + S9 + S10, config `schema_proof_durations_temporal`, prompt `v6`. S4/S7 are disabled. The API clustered run is complete: 23 of 24 valid, with no repairs triggered. Selection also considers the targeted replay evidence and overhead recorded below.

- **Risk targeted:** opening/closing violations left in the focused S9 run (`case_017`, `case_019`) and duration errors missed by forward duration checking. In the S4 + S9 run, S9 reported a 60-minute visit length for `case_003`'s actual 30-minute P31 visit, motivating a backward consistency check.
- **Research basis:** an adaptation inspired by [Self-Verification](https://arxiv.org/abs/2212.09561) and [Chain-of-Verification](https://arxiv.org/abs/2309.11495). The combined method is not a reproduction of either paper or an established state-of-the-art result on this task.
- **Input:** required durations and opening hours from the instance, and the plan's scheduled visits with day and stop numbers. Every occurrence is preserved, including repeated POIs. No previous verdicts or travel matrix are supplied to the focused check.
- **Check:** the LLM copies the duration, applicable open/close times and scheduled start/end. It computes `implied_start = end - listed_duration`, then judges whether this equals the scheduled start and whether the visit fits within the window. Closed days use null windows; equality at opening or closing is allowed. Code only assembles source values and routes the model's Boolean flags, without comparing times or consulting a solver.
- **Repair:** any model-flagged duration or window mismatch triggers one call with the full instance, itinerary and the model's findings. The model returns a complete corrected itinerary, accounting for travel, later visits, rest and all other rules. A repair that is not a plan keeps the preceding plan. A failed/unparseable check likewise leaves the plan unchanged. There is no S7-style abstention or external approval of the repair.
- **Order and call budget:** generation, optional S1 retry, S9 check and optional repair, then S10 check and optional repair. S10 sees S9's repaired plan if one exists. Three calls on the normal path, at most six; infeasibility claims and missing plans skip the checks.
- **Limits:** S10 does not independently check travel-derived arrival, coverage, ordering or rest. It cannot recover a truncated generation. Its own arithmetic and window judgments can be wrong, and its repair can damage other constraints. It overlaps with S9; the additional benefit must justify its cost.
- **Implementation:** `TEMPORAL_CHECK_SCHEMA`, `temporal_check_prompt`, `temporal_fix_prompt` and `Planner.check_temporal`. Check/repair attempts use `temporal_check_v1`; existing generation prompts and S9 prompts are unchanged. Tests cover each flag, no-flag behavior, no checker feedback, repair fallback, closed-day source data, repeated visits, using the S9 repair, skipping claims and the six-call bound.
- **Evaluation:** compare the new clustered run with S1 + S9, scoring the same plan before and after S10 to count fixes, damage, missed errors and false alarms. Report final valid completion, invalid answers, infeasibility claims, latency and tokens. Cross-run differences also include generation variability. This is the last planned safeguard addition; select the final stack from evidence before proceeding to the other graph types and slack analysis.

### S10 clustered results

One API run per clustered case, `schema_proof_durations_temporal`, prompt `v6`, `claude-sonnet-5-5`, low effort. Per-case outcomes, call timings and tokens are in [s10_clustered.csv](timing/llm/s10_clustered.csv); raw attempts are in `results/cases_v2/api/schema_proof_durations_temporal_claude-sonnet-5-5_low_v6/`.

| Measure | Result |
|---|---:|
| Initial plans valid | 23 of 24 |
| Final plans valid | 23 of 24 (95.8%) |
| Invalid / abstained / false infeasible | 1 / 0 / 0 |
| Answers unchanged from initial generation | 24 of 24 |
| Calls | 72, exactly 3 per case |
| S1 retries / S9 repairs / S10 repairs | 0 / 0 / 0 |
| Median workflow time | 157.6 s |
| Median workflow time among valid answers | 174.2 s |
| Total model-call time | 5,189.8 s |
| Input / output tokens | 855,797 / 760,619 |

**The remaining failure is outside these checks.** In `case_016`, Day 1, travel from P4 ends at P44 at minute 697, but the visit starts at 698. That minute of waiting is forbidden. The visit duration and opening-hours checks pass; neither safeguard computes travel-derived arrival. The error was already in the initial plan and remained in the final answer.

**No observed correction or damage.** S9 and S10 each ran 24 times and raised no flags. All 24 final answers are identical to the first plans. Thus 95.8% is the observed performance of this run, not evidence that adding S10 caused the higher valid count. The run demonstrates preservation of these plans without false alarms, but does not exercise S10's detection or repair on a targeted violation.

**Measured overhead:** generation took 4,565.0 s, S9 checks 196.1 s and S10 checks 428.8 s. S10 averaged 17.9 s per case; both checks together added 624.8 s, about 12.0% of total call time. S10 provided no demonstrated correctness gain for this cost in this run.

| API configuration, one run on 24 cases | Valid | Invalid plans | False infeasible | Abstained | Median workflow seconds | Total call seconds |
|---|---:|---:|---:|---:|---:|---:|
| Base | 20 | 4 | 0 | 0 | 124.0 | 4,799.9 |
| Combined S1 | 23 | 1 | 0 | 0 | 196.1 | 5,146.9 |
| Combined S1 + S9 | 21 | 3 | 0 | 0 | 140.1 | 6,035.8 |
| Combined S1 + S4 + S9 | 19 | 4 | 1 | 0 | 184.6 | 6,129.7 |
| Combined S1 + S4 + S7 + S9 | 18 | 0 | 0 | 6 | 181.7 | 5,152.0 |
| Combined S1 + S9 + S10 | 23 | 1 | 0 | 0 | 157.6 | 5,189.8 |

These runs generated different initial plans. Neither the valid-count improvement nor the lower total time against focused S9 can be attributed to S10: within this run it only added a check and left every answer unchanged.

**Against the improved local CSP:** the completed local runs of `solution.py` found valid plans in 334.300 s (`case_011`), 112.141 s (`case_023`) and 212.480 s (`case_024`). The S10 stack returned valid answers in 118.4 s, 232.3 s and 141.1 s respectively, faster on cases 11 and 24 and slower on case 23. These are single-run comparisons; the earlier 60-second timeouts are not solve times. The older WSL CSP medians in the historical comparison are not interchangeable with these improved local timings.

**Selection status:** this full run shows 23/24 valid completion but no corrections attributable to S9/S10. The six-plan replay below supplies separate targeted repair evidence. Selection weighs both constraint-level risk reduction and fully valid completion against overhead; perfect correctness is not required. No further safeguard addition is planned. The selected stack's corner/uniform run is recorded in [Selected stack on corner and uniform](#selected-stack-on-corner-and-uniform); API Base on those sets and the controlled slack sweep remain outstanding.

### Six-plan S10 replay selection

A small exploratory replay is prepared in `scripts/replay_temporal_check.py`, using saved Base outputs without generating fresh initial plans. The six approved API replays are complete; results follow below. Source files remain unchanged and replay outputs will be saved separately in `results/cases_v2/replay_temporal_check_six/`.

- **Targeted failures:** `case_011` (closing-time violation) and `case_016` (opening-time violation plus a separate travel-time mismatch). Fixing the opening violation in case 16 may leave the other error unresolved.
- **Boundary controls:** valid Base plans `case_004` and `case_003`, selected by the highest fraction of visits whose smaller opening/closing margin is at most five minutes, with ties resolved by lower mean margin and then case number.
- **Larger-margin controls:** valid Base plans `case_018` and `case_017`, selected by the lowest fraction near a boundary, ties resolved by higher mean margin and then case number. All valid Base plans contain boundary visits; these controls have relatively larger margins rather than universally comfortable margins.
- **Provenance:** `selection.json` records this rule, selected source files and their SHA256 hashes before any API execution. This is development evidence using known failures, not an independent generalization test. Four valid controls cannot establish a reliable false-alarm rate.
- **Budget estimate:** six check calls, approximately 107 s, 68k input tokens and 23k output tokens based on the previous S10 run. Each flagged plan permits at most one extra repair, for a maximum of 12 calls. Repair time and tokens are additional and uncertain.
- **Measurements:** validity and violations before/after, detection of targeted errors, false alarms, damage to valid controls, call errors, latency and token usage. Failed checks or repairs must not be counted as successful verification.

### Six-plan S10 replay results

The preselected sample was replayed with `claude-sonnet-5-5`, low effort, API, generation prompt `v6` and check version `temporal_check_v1`. Only S10 was applied to the exact saved Base plans; S1/S9 were not rerun. [s10_replay_six.csv](timing/llm/s10_replay_six.csv) records results and source hashes. All six source files still match the hashes recorded before API execution.

| Case | Role | S10 finding and outcome |
|---|---|---|
| `case_011` | Closing-time failure | Missed P10 ending at 772 after closing at 752, despite copying both values correctly; marked the window valid and made no repair |
| `case_016` | Opening-time failure | Flagged P54 starting at 696 before opening at 698; one repair removed the opening/early-arrival violations, but P38 still started at 928 before arrival at 929 |
| `case_004`, `case_003` | Boundary controls | No flags or repairs; both stayed valid |
| `case_018`, `case_017` | Larger-margin controls | No flags or repairs; both stayed valid |

**Observed effect:** one of two targeted window errors was detected and repaired. Both initially invalid plans remained invalid overall. Valid completion stayed at 4 of 6; no false alarms or damage were observed among four valid controls. The closing-time miss shows that copying correct source values does not ensure a correct Boolean judgment. A single targeted repair demonstrates a capability, not reliable coverage of the constraint.

**Actual cost:** seven calls (six checks and one repair), 169.5 s total replay wall time, 88,671 input tokens and 30,284 output tokens. Case 16 took 80.5 s including its repair; no call or parsing errors occurred. Check-only estimates excluded this repair cost.

**Selection implication:** the opening-hours repair is a demonstrated constraint-level benefit, even though valid completion stayed unchanged. It supports retaining S10 as targeted protection when weighed against its overhead. The closing-time miss and small, selected development sample limit the claim: S10 is fallible, and broad reliability or an increase in fully valid completion is not established. Report the replay separately from the original Base and S1 run totals.

### API Base and combined S1 results

Both imported runs cover `case_001` to `case_024`, one run per case, `claude-sonnet-5-5`, low effort. Base uses `schema`, prompt `v5`; combined S1 (old S1/S2) uses `schema_proof`, prompt `v6`. All 48 saved outcomes agree with rescoring using the current checker. Per-case data is in [base_s1_api_clustered.csv](timing/llm/base_s1_api_clustered.csv). The original ZIP files and raw results are retained locally; the imported runs were performed by another group member, so runtime comparisons also depend on execution conditions.

| Measure | API Base | API combined S1 | API combined S1 + S9 + S10 |
|---|---:|---:|---:|
| Valid answers | 20/24 (83.3%) | 23/24 (95.8%) | 23/24 (95.8%) |
| Invalid answers | 4 | 1 | 1 |
| Abstentions / false infeasibility | 0 / 0 | 0 / 0 | 0 / 0 |
| Calls per case | 1 | 1 | 3 |
| Median workflow seconds | 124.0 | 196.1 | 157.6 |
| Total model-call seconds | 4,799.9 | 5,146.9 | 5,189.8 |
| Input tokens | 501,127 | 511,887 | 855,797 |
| Output tokens | 655,643 | 711,637 | 760,619 |

**Base failures:** `case_001` waited before opening at P42 and P19; `case_011` ended P10 after closing; `case_013` omitted P49; `case_016` arrived/started before P54 opened and started P38 before arrival. **Combined S1 failure:** `case_009`, Day 5, starts P40 at 872 although arrival is 873. These are real itinerary violations, not schema-only failures.

**What this establishes:** combined S1 had three more valid answers than Base in these single runs. It also had a higher median latency and used more tokens. Neither run claimed infeasibility, and no retry occurred, so this comparison does not exercise the retry or directly establish suppression of unsupported infeasibility claims. The prompt changed from `v5` to `v6`, but generation variability prevents treating three extra successes as a confirmed causal effect. Retain the targeted earlier-case-set evidence for S1 separately.

**Selected stack for final evaluation:** **Base + combined S1 + S9 + S10**, config `schema_proof_durations_temporal`, prompt `v6`, with S4/S7 disabled. The project does not require the LLM to be absolutely correct. Safeguard selection considers measured reduction in specific risks, preservation or damage of valid answers, fully valid completion, abstentions, latency and token cost.

The rationale is targeted protection rather than an established increase in overall success:

- **Combined S1:** targets unsupported infeasibility claims through the proof rule and bounded retry. It returned 23/24 valid answers here, but no retry fired; its targeted earlier-case-set evidence must remain separate from this observation.
- **S9:** targets wrong visit durations. Earlier replay corrected two known failures into valid answers, and the focused run repaired a duration violation even though a closing-time error remained. It also missed a duration error in the S4 + S9 run, so it is not a reliable correctness certificate.
- **S10:** adds opening-hours verification and a backward duration check. The six-plan replay repaired one of two targeted window errors, while all four valid controls stayed valid. This is evidence of partial risk reduction, with an observed closing-time miss and no increase in fully valid completion in that replay.
- **S4/S7 excluded:** broad review repeatedly damaged valid plans, while rechecking withheld both invalid revisions and a valid revision. Their observed benefits and harms remain part of the safeguard evaluation.

The simpler combined-S1 configuration remains the efficiency comparator: it matched the selected stack's 23/24 valid count using one call rather than three and fewer tokens. The selected stack accepts additional overhead for the demonstrated targeted repair capabilities. In the full S10 run, S9/S10 added 624.8 s and changed no answers, so the 23/24 result cannot be attributed to their checks. Neither stack's residual travel/waiting error is covered by those checks. The larger stack's lower median latency comes from different initial generations and execution conditions, not evidence that adding verification accelerates generation.

Freeze this configuration for the corner/uniform comparison and report both whole-plan and constraint-level outcomes. Retaining a safeguard does not establish that every added stage improves overall accuracy; continued evaluation must include missed errors, false alarms, introduced violations and cost.

### Selected stack on corner and uniform

One API run per case of the selected stack (`schema_proof_durations_temporal`, prompt `v6`, `claude-sonnet-5-5`, low effort) on corner (`case_025` to `case_048`) and uniform (`case_049` to `case_072`), one case at a time on the Mac. The corner run was interrupted during `case_048` when the laptop went to sleep, then resumed; `case_048` was run again from the start and no saved case was affected. Per-case W, first-plan outcome, seconds per stage, tokens and violations are in [final_stack_corner_uniform.csv](timing/llm/final_stack_corner_uniform.csv). Raw attempts are in `results/cases_v2/api/corner/` and `results/cases_v2/api/uniform/`, each under `schema_proof_durations_temporal_claude-sonnet-5-5_low_v6/`.

| Measure | Clustered | Corner | Uniform | All 72 |
|---|---:|---:|---:|---:|
| First plans valid | 23 of 24 | 17 of 24 | 21 of 24 | 61 of 72 |
| Final answers valid | 23 of 24 (95.8%) | 20 of 24 (83.3%) | 23 of 24 (95.8%) | 66 of 72 (91.7%) |
| Invalid / abstained / false infeasible | 1 / 0 / 0 | 4 / 0 / 0 | 1 / 0 / 0 | 6 / 0 / 0 |
| Planning calls cut off at the output limit | 0 | 2 | 0 | 2 |
| S1 retries / S9 repairs / S10 repairs | 0 / 0 / 0 | 1 / 1 / 1 | 0 / 2 / 3 | 1 / 3 / 4 |
| Calls | 72 | 71 | 77 | 220 |
| Median workflow time | 157.6 s | 231.3 s | 145.7 s | 190.4 s |
| Median workflow time among valid answers | 174.2 s | 229.4 s | 142.6 s | 190.4 s |
| Range | | 100 to 1,013 s | 85 to 807 s | |
| Total model-call time | 5,189.8 s | 8,840.3 s | 5,028.8 s | 19,058.8 s |
| Input / output tokens | 855,797 / 760,619 | 885,149 / 1,264,088 | 967,433 / 751,339 | 2,708,379 / 2,776,046 |

The clustered column is the [S10 clustered run](#s10-clustered-results). No API Base run exists yet for corner or uniform, so the gain over Base on these sets is not measured. Each safeguard's effect below is measured within the run instead: the same plan is scored before and after the step, so a fix is attributable to that step, unlike the comparisons between runs above.

**What each safeguard did.** In the clustered run no safeguard fired. Here they changed 5 answers from invalid to valid and broke none that were valid:

| Case | First plan | Step | Final |
|---|---|---|---|
| `case_039` | Claimed infeasible without a proof (`proven: false`) | S1 retry returned a plan | valid |
| `case_032` | Day 2 P39 visit 30 minutes, required 60 | S9 flagged P39; the fix corrected it | valid |
| `case_051` | Day 3 P27 visit 60 minutes, required 30 | S9 flagged P27; the fix corrected it | valid |
| `case_028` | Day 1 P2 starts at 473, opens at 487 | S10 flagged the P2 window; the fix corrected it | valid |
| `case_054` | Day 2 P9 starts at 575, opens at 585 | S10 flagged the P9 window; the fix corrected it | valid |
| `case_053` | Day 2 P9 starts at 575, opens at 585 | S10 flagged the P9 window; the fix removed that error but ended P38 at 888 (closes 882) and P3 at 1019 (closes 1013) | invalid |
| `case_063` | valid | S9 false alarm: reported the P53 visit as 30 minutes when it was 60; the fix returned the same plan | valid |
| `case_069` | valid | S10 false alarm: computed P10's implied start as 512 for an end of 572 and a 30 minute duration (should be 542); the fix returned the same plan | valid |

- **S1:** 1 unproven infeasibility claim, retried into a valid plan. This is the first time the retry fired on the current case set, on a solvable case.
- **S9:** 3 flags, 2 correct (both fixed) and 1 false alarm with no damage. It missed no duration error: the only first plans with a wrong duration were `case_032` and `case_051`.
- **S10:** 4 flags, 3 correct and 1 false alarm with no damage. Of the 3 correct flags, 2 repairs gave valid plans and 1 (`case_053`) swapped one opening violation for two closing violations. Nothing checks the repair afterwards, so that new error went out in the answer. It missed no first-plan window error in these sets; the `case_011` closing miss in the replay shows it can.
- **Cost:** S9 checks and fixes took 557.8 s, S10 checks and fixes 877.7 s and the S1 retry 136.6 s: 1,572.1 s, or 11.3% of the model-call time on these two sets. Planning took the other 12,297.0 s.

**Remaining failures:**

- **`case_031`, `case_047` (corner): no plan.** The planning call hit the 128,000 output token cap (`MAX_TOKENS` in `llm_client.py`) after 929 s and 882 s. With no plan, the run made no further calls and the evaluator scored a format failure. These two calls are 1,811 s of corner's 8,840 s and much of its higher token count. No earlier run of this stack was cut off.
- **`case_035` (corner): travel-derived arrival.** Day 3 P37 starts at 1008, but the traveller arrives at 1014. The same kind of error as clustered `case_016`, outside what S9 and S10 check.
- **`case_046` (corner): coverage.** P35 is never visited, also outside both checks. The case took 1,013 s.
- **`case_053` (uniform):** closing violations introduced by the S10 repair, above.

**Window slack.** In clustered, W rose with size (Spearman +0.70), so the two could not be separated. In corner and uniform they are close to independent (W against total POIs -0.04 and +0.19), which makes these sets a cleaner test. Here, planning-call output tokens follow W only weakly (-0.06 corner, -0.30 uniform, -0.27 both; truncated calls excluded) and size slightly more (+0.39, +0.24, +0.30). Workflow time gives -0.26 and -0.30 against W, +0.37 and +0.23 against size. So these single runs do not support slack as the main driver of LLM time outside clustered. The controlled W sweep remains the test that can settle it.

**Against Solution A:** both solutions are compared under an 800 s limit. The LLM run had no limit, so its 4 cases over 800 s count as timeouts afterwards: `case_031` (928.6 s) and `case_047` (882.2 s), both cut off at the token ceiling; `case_046` (1,012.8 s), an invalid plan; and `case_072` (807.1 s), a valid plan. Under the limit the final stack is valid on 65 of 72 (3 invalid, 4 timeouts), against the improved CSP solver's 69 of 72 (3 timeouts) with a median of 2.66 s ([Improved solver on all 72 cases](#improved-solver-on-all-72-cases)). The LLM returned a valid answer before the solver finished on 7 cases (`case_011`, `case_024`, `case_038`, `case_039`, and the three solver timeouts `case_054`, `case_055`, `case_067`). No case failed under both solutions. The full comparison is in [TRADEOFF.md](TRADEOFF.md#final-comparison-on-all-72-cases).

## Evaluation plan for `feat/llm-runs-v2`

### Scope and safeguard selection

Keep Solution A as the course CSP backtracking solver. Every version of Solution B generates and reviews answers using the LLM only. External checkers score saved outputs after generation and never feed findings into generation, repair, selection or abstention. CP-SAT's planned checker role must validate the submitted itinerary with its decisions fixed, rather than find a different feasible itinerary.

Group S1 (the infeasibility proof rule) and S2 (retry of an unproven claim) as one safeguard for reporting: **evidence-gated infeasibility with retry**. Preserve the S1/S2 identifiers in code and existing results. Structured output is already part of Base (`schema`, prompt `v5`); it is not S1. The combined safeguard uses `schema_proof`, prompt `v6`. Its evidence fields are the model's claims, not externally verified proofs. Evaluate the combined effect without claiming to isolate each component's contribution.

Use clustered cases for safeguard selection:

1. Compare the completed API Base and Base + combined S1/S2 runs with the same model, effort and cases; their outcomes are recorded above.
2. Reuse the completed S4, S7 and S8 experiments, including intermediate plans, to report fixes, damage, missed errors, abstentions and overhead. No matching API S4 rerun is planned. Treat the CLI/API difference and generation variability as limitations of comparisons between runs.
3. Analyse the completed Base + combined S1/S2 + S9 run without S4/S7, then run combined S1 + S4 + S9 without S7 (`schema_proof_verify_durations`, `v6`). The completed focused configuration is `schema_proof_durations`, with prompt `v6`; it tests duration verification without whole-plan review and recheck. S9 is an adaptation inspired by [Chain-of-Verification](https://arxiv.org/abs/2309.11495), not a complete reproduction or a check of all itinerary constraints.
4. Use the selected S1 + S9 + S10 stack for final evaluation. Assess both fully valid completion and targeted constraint-error reduction, alongside invalid answers, abstentions, damage, latency and token cost. Report trade-offs explicitly: neither perfect correctness nor an increase in fully valid plans is required to recognise a targeted repair, while partial repairs must not be counted as fully valid answers.

The current solvable clustered cases did not trigger S2. Audit the earlier S1/S2 experiments and reuse their evidence with the case set clearly identified. If it is insufficient, compare Base and the combined safeguard on a targeted set containing solvable cases that provoked false infeasibility claims and genuinely impossible cases. Record false and correct infeasibility, recovered valid plans, retry counts and cost. No triggered claims means no direct evidence of retry effectiveness, not proof that it works.

### Generalization, efficiency and window slack

Freeze the selected stack before evaluating corner and uniform. Run both API Base and the selected stack on `case_025` to `case_048` and `case_049` to `case_072`, and compare with Solution A. Report each graph type separately. Reuse completed clustered runs when their configurations match; repeat the principal Base/final-stack comparisons where feasible to quantify variation. Do not treat the first call with the S1 proof prompt as pure Base.

An optional efficiency experiment can test a new prompt inspired by [Chain of Draft](https://arxiv.org/abs/2502.18600) on the selected correctness stack. Preserve required itinerary fields and change only the reasoning instructions. Measure actual output tokens, end-to-end latency and valid completion; shorter requested reasoning does not guarantee less hidden computation. This is an efficiency technique, not a replacement for correctness safeguards or a demonstrated state-of-the-art result on this task. Prioritize completing the main evaluation before adding it.

After selecting the final stack, test the slack hypothesis with a controlled sweep. For several fixed underlying instances, hold POIs, travel times, durations, ordering rules and other constraints constant while changing only W using a consistent window rule around the same planted plan. Preserve feasibility and do not select variants by observed solver time. Run Solution A and the final Solution B at each W, repeat LLM calls and vary execution order. Measure valid completion, abstentions, latency and tokens. This separates slack from size and supports conclusions within the tested instances and construction procedure, rather than a universal causal claim.

### Next runs and implementation checklist

The API Base and combined S1/S2 runs from another group member are imported, rescored and documented. Our focused `schema_proof_durations` run is complete. The S1 + S4 + S9 run is also complete. The last safeguard candidate, `schema_proof_durations_temporal` (Base + combined S1 + S9 + S10, without S4/S7), has completed its clustered run and is selected for final evaluation based on the whole-plan and targeted replay evidence above. Existing S1/S2 labels remain in earlier results for traceability.

Use `--client api --model claude-sonnet-5-5 --effort low` for new comparisons, and distinct output folders so the evaluator's resume behavior does not reuse results from a different setup.

- [x] Run API Base on clustered: 20 valid, 4 invalid; imported and rescored.

```bash
python3 -m llm_solution.evaluate --client api \
  --config schema --prompt v5 \
  --model claude-sonnet-5-5 --effort low --cases 1-24 \
  --out results/cases_v2/api/schema_claude-sonnet-5-5_low_v5
```

- [x] Run the combined S1/S2 safeguard on clustered: 23 valid, 1 invalid; no proof retries.

```bash
python3 -m llm_solution.evaluate --client api \
  --config schema_proof --prompt v6 \
  --model claude-sonnet-5-5 --effort low --cases 1-24 \
  --out results/cases_v2/api/schema_proof_claude-sonnet-5-5_low_v6
```

- [x] Implement the focused `schema_proof_durations` configuration with structured output, proof retry and S9 enabled, and S4/S7 disabled. Tests cover duration fixes, unchanged plans without a flag, no external checker calls, and proven/unproven infeasibility handling.
- [x] Run the focused configuration on clustered (21 valid, 3 invalid, no abstentions):

```bash
python3 -m llm_solution.evaluate --client api \
  --config schema_proof_durations --prompt v6 \
  --model claude-sonnet-5-5 --effort low --cases 1-24 \
  --out results/cases_v2/api/schema_proof_durations_claude-sonnet-5-5_low_v6
```
- [x] Implement and test `schema_proof_verify_durations`: S4's revision goes to S9, with no S7 recheck, review-based abstention or external checker feedback.
- [x] Run combined S1 + S4 + S9 on clustered: 19 valid, 4 invalid and 1 false infeasibility claim; detailed analysis remains to be recorded.

```bash
python3 -m llm_solution.evaluate --client api \
  --config schema_proof_verify_durations --prompt v6 \
  --model claude-sonnet-5-5 --effort low --cases 1-24 \
  --out results/cases_v2/api/schema_proof_verify_durations_claude-sonnet-5-5_low_v6
```

- [x] Implement and test S10 after S9, with S4/S7 disabled and one bounded repair.
- [x] Run the final safeguard candidate on clustered: 23 valid, 1 invalid; no retry or repair calls.

```bash
python3 -m llm_solution.evaluate --client api \
  --config schema_proof_durations_temporal --prompt v6 \
  --model claude-sonnet-5-5 --effort low --cases 1-24 \
  --out results/cases_v2/api/schema_proof_durations_temporal_claude-sonnet-5-5_low_v6
```

- [ ] Audit earlier S1/S2 evidence; fill any gap with the targeted Base versus combined-safeguard comparison described above.
- [x] Score intermediate plans and document the selected S1 + S9 + S10 stack, including targeted repairs, remaining errors, overhead and the S4/S7 alternatives.
- [x] Run the selected stack on corner and uniform: 20 and 23 valid; see [Selected stack on corner and uniform](#selected-stack-on-corner-and-uniform).

```bash
python3 -m llm_solution.evaluate --client api \
  --config schema_proof_durations_temporal --prompt v6 \
  --model claude-sonnet-5-5 --effort low --cases 25-48 \
  --out results/cases_v2/api/corner/schema_proof_durations_temporal_claude-sonnet-5-5_low_v6

python3 -m llm_solution.evaluate --client api \
  --config schema_proof_durations_temporal --prompt v6 \
  --model claude-sonnet-5-5 --effort low --cases 49-72 \
  --out results/cases_v2/api/uniform/schema_proof_durations_temporal_claude-sonnet-5-5_low_v6
```

- [x] Compare the final stack with the improved CSP solver on all 72 cases, with an 800 s limit for Solution A: see [Improved solver on all 72 cases](#improved-solver-on-all-72-cases) and [TRADEOFF.md](TRADEOFF.md#final-comparison-on-all-72-cases).
- [ ] Run API Base (`schema`, `v5`) on corner (`--cases 25-48`) and uniform (`--cases 49-72`), using distinct output folders for each set.
- [ ] Repeat principal comparisons where feasible; report the number of runs and uncertainty rather than interpreting small single-run differences as established improvements.
- [ ] Run the controlled W sweep for Solution A and the final Solution B; update the trade-off analysis with results by graph type and slack.
- [ ] Optional: implement and evaluate the concise-reasoning prompt separately, after the main comparison is complete.

## Impossible cases

`input/impossible_001` to `impossible_009` have no valid plan: one per map type and difficulty level, with CP-SAT's proofs behind the labels. Each solution ran once per case under the 800 s limit; per-case results are in [IMPOSSIBLE.md](IMPOSSIBLE.md).

| | Solution A, CSP | Solution B, final stack |
|---|---:|---:|
| Correct answer within 800 s | 9 of 9 | 1 of 9 |
| Correct answer, ignoring the limit | 9 of 9 | 2 of 9 |
| False plans (silent) | 0 | 2 (`impossible_003`, `004`) |
| Timeouts | 0 | 6 |
| Median time per case | 420.0 s | 905.6 s |
| Total time | 3,273.6 s | 8,419.2 s |

- **Solution A answered first on all 9.** `verify.py` marks its answers `UNPROVEN` because these cases have no short certificate, so its correctness here rests on exhausting the search and agreeing with CP-SAT.
- **Solution B only counts claims it marked proven.** `evaluate.py` also scores the unproven claim on `impossible_009` as correct, which gives 3. Nobody has checked the reasoning in its two proven claims.
- **Proving no plan costs Solution A far more than finding one.** Its median rises 158-fold from the 72 solvable cases, against Solution B's 4.8-fold.

## Trade-off: Solution A against Solution B

The trade-off between the CSP solver and the LLM, on correctness, speed, cost and predictability, is in [TRADEOFF.md](TRADEOFF.md). The current analysis, including the impossible cases, is Section 5 of [SUMMARY.md](SUMMARY.md).

## Files

- `input/`, `output/`: the 72 cases and answer keys, byte-identical to the instances timed in the experiment folder.
- `docs/timing/median3/<type>/`: `runs_1.csv` to `runs_3.csv`, `medians.csv` (its `case` column is the size step 1 to 6, not the file number), `widths.json`, `fig_<type>.png` and `.pdf`.
- `docs/timing/csp_v2.csv`: the improved CSP solver on all 72 cases (seconds, outcome, travel, and the log or rerun each result comes from), built by `scripts/csp_logs_to_csv.py` from the `verify.py` logs in the ignored `logs/` folder.
- `docs/timing/cpsat/results.csv`: the CP-SAT run.
- `docs/timing/llm/s10_replay_six.csv`: six-plan S10 replay outcomes, costs, violations and source hashes; selection and raw replay records remain in `results/cases_v2/replay_temporal_check_six/`.
- `docs/timing/llm/base_s1_api_clustered.csv`: imported API Base and combined-S1 outcomes, timings, tokens and violations for all 24 clustered cases.
- `docs/timing/llm/final_stack_corner_uniform.csv`: the selected stack on corner and uniform, per case: size, class, W, first-plan outcome, final outcome, seconds per stage, tokens and violations; raw attempts remain in the ignored `results/cases_v2/api/corner/` and `results/cases_v2/api/uniform/` folders.
- `docs/timing/llm/s10_clustered.csv`: per-case S10 API results, call timings and token counts; raw attempts remain in the ignored `results/cases_v2/api/` folder.
- `docs/timing/llm/clustered.csv`: the Base, S4 stack, kept stack and S8 runs on the clustered cases, per case (outcome, call times, tokens, first call tokens, violations), with W, total POIs and the CSP and CP-SAT times alongside. `scripts/plot_llm_windows.py` draws `fig_time_vs_size_and_window.png` and `fig_tokens_vs_size_and_window.png` from it. The raw run files are in `results/cases_v2/cli/` (not committed).
- `docs/IMPOSSIBLE.md`: both solutions' results on the 9 impossible cases.
- `archive/cases_v1/`: the 112 cases, their answer keys and their timing.

## Open

- A second smoothing pass was stopped on 2026-10-31 before it produced any measured results, so the rise breaks above stand as measured.
- The case pictures (`scripts/draw_cases.py`) have not been drawn for this set.
- The selected stack has one run on all 72 cases: 66 valid, 6 invalid. API Base exists for clustered only; Base on corner and uniform is listed in the evaluation plan.
- The S10 clustered run is complete: 23 valid, 1 invalid, with all initial plans unchanged. The API Base/combined-S1 comparisons are complete. S1 + S9 + S10 is selected for final evaluation. Complete the API Base corner/uniform runs and the slack sweep. The six-plan replay exercised S10 detection/repair separately; the full clustered run triggered no repairs.
- Two corner planning calls (`case_031`, `case_047`) hit the 128,000 output token cap and returned no plan. The cap is already the model maximum, so it cannot be raised.
- The improved CSP solver has 1 run per case on a teammate's machine, collected from three logs and one rerun; its times are not medians, and the machine differs from the earlier CSP timings.
