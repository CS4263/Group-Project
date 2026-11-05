# Trade-off: Solution A against Solution B

Solution A is the course's CSP backtracking solver. Every plan it returns is valid, by construction. Solution B is the LLM planner, which writes the whole itinerary itself and comes with no guarantee. This document weighs the two on correctness, speed, cost and predictability, and says when each one is the better choice.

## Final comparison on all 72 cases

Solution A is the improved CSP solver, 1 run per case through `verify.py` ([STATUS_v2.md](STATUS_v2.md#improved-solver-on-all-72-cases), [csp_v2.csv](timing/csp_v2.csv)). Solution B is the final stack, Base + S1 + S9 + S10 (`schema_proof_durations_temporal`, prompt `v6`), 1 API run per case ([final_stack_cases.csv](timing/llm/final_stack_cases.csv)). **Both are held to an 800 s limit**: a case that takes longer counts as a timeout. The LLM run itself had no limit, so its 4 cases over 800 s (`case_031` 928.6 s and `case_047` 882.2 s, both cut off at the token ceiling; `case_046` 1,012.8 s, an invalid plan; `case_072` 807.1 s, a valid plan) are counted as timeouts afterwards (`outcome_800s`). This section supersedes the speed conclusions below, which were drawn against the earlier, much slower solver.

| | Solution A, CSP | Solution B, final stack |
|---|---:|---:|
| Valid within 800 s | 69 of 72 | 65 of 72 |
| Timeouts at 800 s (visible) | 3 | 4 |
| Invalid plans (silent) | 0 | 3 |
| Median time (timeouts at 800 s) | 2.66 s | 190.4 s |
| Fastest / longest valid answer | 0.18 s / 443.5 s | 76.0 s / 795.5 s |
| Cases under 10 s | 43 | 0 |
| Total time over 72 cases (timeouts at 800 s) | 6,342 s | 18,629 s |

**Solution A is faster on almost every case.** On the 62 cases both solved, the LLM's time is a median of 111 times the solver's. The LLM cannot be fast on an easy case: writing out a full itinerary for 45 to 56 POIs takes it at least 76 s, while 31 cases solve in under a second.

**The LLM was first with a valid answer on 7 cases:**

| Case | Type, size, class | W | CSP | LLM |
|---|---|---:|---:|---:|
| `case_011` | clustered 5x10 c | 108 | 334.3 s | 118.4 s |
| `case_024` | clustered 7x8 d | 120 | 212.5 s | 141.1 s |
| `case_038` | corner 6x9 b | 69 | 443.5 s | 195.3 s |
| `case_039` | corner 6x9 c | 67 | 275.0 s | 172.1 s |
| `case_054` | uniform 6x8 b | 135 | timeout | 230.0 s |
| `case_055` | uniform 6x8 c | 131 | timeout | 96.0 s |
| `case_067` | uniform 5x11 c | 223 | timeout | 320.2 s |

These are the cases where the solver's search runs long; on the other 65 the LLM answered later, not validly, or not within 800 s.

**The two fail on different cases.** Every one of the LLM's 7 failures (invalid: `case_016`, `035`, `053`; timeout: `031`, `046`, `047`, `072`) was solved by the CSP, in 0.26 s to 318.8 s, and every CSP timeout was solved by the LLM. No case failed under both. Their times are only loosely related (Spearman +0.41 between the two times per case), so a case that is slow for the solver is not reliably slow for the LLM.

**How the failures show differs.** The solver's 3 failures are timeouts: the user knows there is no answer. Of the LLM's 7 failures, 4 are timeouts too, but 3 are plans that look exactly like the valid ones: 3 of the 68 plans it returned within 800 s (4.4%) are wrong, with no warning.

**Window slack no longer favours the LLM.** Against the earlier solver, wide windows were the LLM's strongest band. Against the improved one:

| W | Cases | CSP median | LLM median | CSP valid | LLM valid | LLM first and valid |
|---|---:|---:|---:|---:|---:|---:|
| Under 80 | 11 | 28.7 s | 278.2 s | 11 | 9 | 2 |
| 80 to under 130 | 30 | 2.6 s | 216.4 s | 30 | 28 | 2 |
| 130 and over | 31 | 1.0 s | 139.0 s | 28 | 28 | 3 |

Both get faster as windows widen, the solver far more so. The 3 wide-window wins are all solver timeouts, not cases where the LLM was simply quicker.

**Caveats.** Each side has 1 run per case. The solver ran on a teammate's machine; its times are machine dependent, while the LLM's are almost all generation on the API side (7.33 s per 1,000 output tokens). The solver results come from three logs and a rerun of four cases at the 800 s limit; every solver case that finished did so in under 444 s. The LLM ran without a limit and was cut to 800 s afterwards; `case_072` (807.1 s) would have been valid with 8 more seconds. The cases were chosen with the earlier solver's times, so they are not a random sample for the improved one.

## Updated API results and improved CSP comparison

The last safeguard candidate, **Base + combined S1 + S9 + S10**, returned **23 valid answers out of 24 (95.8%)**, one invalid answer and no abstentions or infeasibility claims. The run used `schema_proof_durations_temporal`, prompt `v6`, `claude-sonnet-5-5`, low effort through the API. See [STATUS_v2.md](STATUS_v2.md#s10-clustered-results) and [per-case data](timing/llm/s10_clustered.csv).

All 23 valid plans were valid before the checks, and all 24 final answers were unchanged from generation. S9 and S10 flagged nothing and made no repairs. The result therefore does not establish that S10 improves correctness. The remaining failure, `case_016`, waits one minute between arrival and visit start at P44; neither check verifies travel-derived arrival.

Median workflow time was 157.6 s and total model-call time was 5,189.8 s. S9 and S10 added 624.8 s, of which S10 contributed 428.8 s (17.9 s per case), without an observed correction. The focused S1 + S9 run had 21 valid answers and a lower median of 140.1 s, but a higher total call time of 6,035.8 s. Different generated plans prevent attributing these differences to the added safeguard.

The matching imported API runs now give this comparison:

| Configuration | Valid answers | Calls per case | Median workflow seconds | Total call seconds |
|---|---:|---:|---:|---:|
| Base (`schema`, `v5`) | 20/24 | 1 | 124.0 | 4,799.9 |
| Combined S1 (`schema_proof`, `v6`) | 23/24 | 1 | 196.1 | 5,146.9 |
| Combined S1 + S9 + S10 | 23/24 | 3 | 157.6 | 5,189.8 |

All imported outcomes agree with the current checker; see [per-case Base/S1 data](timing/llm/base_s1_api_clustered.csv). The Base failures involve waiting/arrival times, a closing-time violation and a missing POI. Combined S1's only invalid answer, `case_009`, starts a visit one minute before arrival. Neither imported run claimed infeasibility or triggered a proof retry. The higher valid count with S1 is an observation from different generations, not established evidence of the retry's benefit.

**Selected stack for final evaluation:** Base + combined S1 + S9 + S10 (`schema_proof_durations_temporal`, `v6`), with S4/S7 disabled. Absolute correctness is not a requirement for Solution B. Evaluate risk reduction at the constraint level alongside fully valid answers, invalid answers, abstentions, introduced errors, latency and cost. A partial repair counts as a constraint-level improvement, while the itinerary remains invalid if any required rule still fails.

S9 has repaired known duration errors; S10 repaired an opening-hours violation in the six-plan development replay. The replay used two saved Base window failures and four preselected valid controls. S10 fixed the opening-hours error in `case_016`, leaving a travel-time error, and missed the closing-time error in `case_011`. All four controls stayed valid without flags. Thus one of two targeted window errors was detected and repaired, but valid completion remained 4/6. The replay used seven calls, 169.5 s, 88,671 input tokens and 30,284 output tokens. See [replay data](timing/llm/s10_replay_six.csv).

These measured targeted benefits support retaining S9/S10 as fallible protection with explicit costs. They do not demonstrate a general increase in fully valid completion, and the small selected sample does not establish reliability. Combined S1 alone remains the efficiency comparator: it matched the selected stack's 23/24 valid count with fewer calls and tokens. In the full S10 run the added checks changed no answers; its lower median than the S1 run reflects different generations and execution conditions, not demonstrated acceleration by verification. Generalization and repeated comparisons remain outstanding. Original Base/S1 results and replay results remain separate.

The improved local CSP changes the speed comparison. Its three cases initially reported as 60-second timeouts were subsequently run to completion and validated:

| Case | Local CSP seconds | S10 stack seconds | Faster valid answer |
|---|---:|---:|---|
| `case_011` | 334.3 | 118.4 | LLM |
| `case_023` | 112.1 | 232.3 | CSP |
| `case_024` | 212.5 | 141.1 | LLM |

These are single runs, not repeated estimates. Timeout is failure to finish within a limit, not a measured solve time. The comparison across all 72 cases is in [Final comparison on all 72 cases](#final-comparison-on-all-72-cases).

**Scope of the historical analysis below:** the tables and speed claims below use the older WSL CSP medians and four CLI LLM runs on the clustered cases. They remain evidence about those recorded configurations only. Against the improved solver, the earlier wide-window advantage does not hold: see [Final comparison on all 72 cases](#final-comparison-on-all-72-cases).

## Data

| | What it is | How it was timed |
|---|---|---|
| Solution A | CSP solver | 1 core, median of 3 runs, on a WSL laptop with about 10 solves at once |
| Solution B | `claude-sonnet-5-5` at low effort, through the Claude CLI | 1 run per setup, one call at a time, on a Mac; the S8 run on a second laptop. Wall time includes CLI startup |

Solution B was run in four setups, each one run on all 24 cases:

| Setup | Safeguards | Role here |
|---|---|---|
| Base | Structured output only | The unprotected LLM |
| S4 stack | Base + S1 + S2 + S4 | An earlier stack |
| Kept stack | Base + S1 + S2 + S4 + S7 | The reference for Solution B |
| S8 stack | Kept stack with prompt `v11` | Not kept, but a fourth sample of how much one run varies |

The cases are the 24 clustered cases (`case_001` to `case_024`), 4 to 7 days with 45 to 56 POIs. W is a case's window slack: each POI is open for its visit length plus W minutes around its visit in the planted plan (`widths.json`). The numbers come from `docs/timing/llm/clustered.csv`; the raw run files are in `results/cases_v2/cli/` (not committed). Costs use API prices of $2 per million input tokens and $10 per million output tokens.

## In short

1. **Solution B gives no guarantee, and its errors are invisible.** Across the four runs, 88 of 96 answers were valid, 7 were invalid plans and 1 was no answer. An invalid plan looks exactly like a valid one.
2. **The errors are not tied to hard cases.** 8 cases went wrong in some run, and each of them went wrong in only one of the four runs. A user cannot avoid them by spotting which cases are risky.
3. **Speed depends on window slack, in opposite directions.** Below W = 80, Solution A is about 3.5 times faster. Above W = 130, Solution B is about 4 times faster. In between, Solution B is faster on almost every case.
4. **On the whole set, Solution B saves about half an hour per run**: 29 to 41 minutes over 24 cases, depending on the setup. That is about 17 minutes saved for each answer the user cannot rely on.

## Correctness

| | Valid | Invalid plan returned | No answer | First plans invalid | Guarantee |
|---|---:|---:|---:|---:|---|
| Solution A, CSP | 24 | 0 | 0 | | Every plan valid, by construction |
| Solution B, Base | 21 | 3 | 0 | 3 | None |
| Solution B, S4 stack | 22 | 2 | 0 | 4 | None |
| Solution B, kept stack | 22 | 1 | 1 | 1 | None |
| Solution B, S8 stack | 23 | 1 | 0 | 1 | None |
| Solution B, all four runs | 88 of 96 | 7 | 1 | 9 | None |

### Where the errors fall

Every case that went wrong in any run:

| Case | W | Run that failed | What went wrong |
|---|---:|---|---|
| `case_003` | 61 | S4 stack | 2 POIs never visited; the model said it could not place them |
| `case_005` | 82 | Base | A visit given the wrong length, an early arrival, a visit before opening |
| `case_007` | 106 | Kept stack | P45 given 30 minutes instead of 60 |
| `case_010` | 88 | S8 stack | P16 given 30 minutes instead of 60 |
| `case_012` | 132 | Base | 2 starts that do not match the arrival |
| `case_015` | 72 | S4 stack | A visit ending after closing |
| `case_019` | 184 | Base | A start that does not match the arrival |
| `case_021` | 108 | Kept stack | No answer: the S4 review "fixed" a valid plan into an invalid one, and S7 withheld it |

1. **No case failed twice.** Each of the 8 cases above was valid in the other three runs. The chance of a bad answer belongs to the run, not to the case: about 8 in 96 answers, spread over every band of W.
2. **Arithmetic and copying slips, not search failures.** 6 of the 7 invalid plans have every POI placed, but get a time or a visit length wrong. A wrong visit length is the most common single kind (3 of 7). Only `case_003` is a failure to fit the POIs in.
3. **By band, across the four runs:** 2 bad answers in 24 below W = 80, 4 in 52 between 80 and 130, and 2 in 20 at 130 and over. The kept stack's clean result on wide windows was luck of one run: Base returned 2 invalid plans there.

### What the user sees

Solution A's plan can be trusted as it is. With Solution B, the user gets a plan and nothing to say whether it holds. The only visible signal is S7's "no answer", which turns a plan the LLM's own review rejected into an abstention. Abstaining is better than an invalid plan, but it is still not a plan.

S9, a factored duration check, caught and fixed both wrong visit lengths when replayed on the saved plans (`docs/STATUS_v2.md`, S9 replay). If the full run confirms it, it targets the most common kind of error. It still gives no guarantee: the other kinds remain, and any check made by the LLM can miss.

## Speed

### By window slack

Median seconds per case:

| W | Cases | Solution A | Base | S4 stack | Kept stack | S8 stack |
|---|---:|---:|---:|---:|---:|---:|
| Under 80 (tight) | 6 | 92 | 345 | 454 | 320 | 336 |
| 80 to 130 | 13 | 188 | 155 | 131 | 125 | 150 |
| 130 and over (wide) | 5 | 294 | 78 | 79 | 71 | 121 |
| All | 24 | 211 | 162 | 137 | 155 | 165 |

Valid plans faster than Solution A:

| W | Base | S4 stack | Kept stack | S8 stack |
|---|---:|---:|---:|---:|
| Under 80 | 0 of 6 | 0 of 4 | 1 of 6 | 0 of 6 |
| 80 to 130 | 9 of 12 | 12 of 13 | 11 of 11 | 11 of 12 |
| 130 and over | 3 of 3 | 5 of 5 | 5 of 5 | 5 of 5 |
| All | 12 of 21 | 17 of 22 | 17 of 22 | 16 of 23 |

1. **The two solutions follow different things.** Solution A's time follows size (Spearman +0.96 with total POIs). Solution B's follows window slack (-0.53 for time, -0.61 for the first call's output tokens). The LLM writes much more hidden reasoning when windows are tight; a likely reason is that fewer orders fit, so it tries more of them before answering.
2. **The crossover is near W = 80.** Below it, Solution B was faster on only 1 of its 22 valid plans across the four runs. Above it, Solution B was faster on 61 of its 66 valid plans.
3. **W and size are tied together in this set** (Spearman +0.70), because W was chosen per class and size. The figures in `docs/STATUS_v2.md` give the reasons to read the LLM's time as following slack, not size. A sweep of W on fixed instances would settle it.

### Worst case wait

| | Longest case |
|---|---|
| Solution A | 873 s (`case_024`, 7x8 d) |
| Solution B | 563 s (Base, `case_001`), 659 s (S4 stack, `case_003`), 410 s (kept stack, `case_024`), 659 s (S8 stack, `case_015`) |

Solution A's longest cases are the biggest ones, so its worst case can be foreseen from the instance. Solution B's longest case changes from run to run. It is usually a tight window case, but in the kept stack run it was `case_024` (W 120).

## Time saved against answers that cannot be trusted

Minutes Solution B saves over Solution A (negative means it loses time), with the answers the user cannot rely on (invalid plans plus no answers):

| W | Base | S4 stack | Kept stack | S8 stack |
|---|---|---|---|---|
| Under 80 | lost 23.1, 0 bad | lost 32.0, 2 bad | lost 17.2, 0 bad | lost 25.5, 0 bad |
| 80 to 130 | 30.6, 1 bad | 36.2, 0 bad | 33.6, 2 bad | 36.6, 1 bad |
| 130 and over | 23.5, 2 bad | 25.1, 0 bad | 24.6, 0 bad | 20.9, 0 bad |
| All 24 cases | 31.0, 3 bad | 29.2, 2 bad | 41.0, 2 bad | 32.1, 1 bad |

Solution A's total is 6,917 s (1.9 hours) for the 24 cases.

1. **Tight windows: no case for Solution B.** It loses 17 to 32 minutes over 6 cases and gives no correctness in return.
2. **The middle band is the real trade-off.** Solution B saves 31 to 37 minutes over 13 cases. Across the four runs it gave 4 bad answers in 52, about 1 in 13.
3. **Wide windows are Solution B's strongest ground.** It is about 4 times faster and saves 21 to 25 minutes over 5 cases. Base still gave 2 bad answers in this band, so it is not safe ground either.
4. **The exchange rate.** Pooled over the four runs, Solution B saved 133 minutes and gave 8 answers that cannot be trusted: about 17 minutes saved per bad answer. Whether that is worth it depends on what a bad answer costs. A traveller who acts on an invalid plan reaches a closed POI or misses a visit, which costs far more than a few minutes of waiting.
5. **Using only Solution B where it wins.** W is known before solving, so a planner could send cases with W under 80 to Solution A and the rest to Solution B. With the kept stack that would save 58 minutes over the 24 cases instead of 41, and every bad answer would come from the cases sent to Solution B.

## Cost

| | Per run (24 cases) | Per valid plan | Time per valid plan |
|---|---:|---:|---:|
| Solution A | 1 CPU core for 1.9 hours, no fee | | 288 s |
| Solution B, Base | $7.98 | $0.38 | 241 s |
| Solution B, S4 stack | $9.54 | $0.43 | 235 s |
| Solution B, kept stack | $8.51 | $0.39 | 203 s |
| Solution B, S8 stack | $9.95 | $0.43 | 217 s |

- **The safeguards cost 7 to 25% more** than Base, mostly in output tokens. The review (S4) resends the instance, which adds input tokens, and S8's written out fields add output tokens.
- **S9 adds about $0.02 and 9 s per case** for the check, plus a fix call (39 to 88 s in the replay) on flagged plans.
- **The comparison is not like for like.** The API fee pays for a model hosted elsewhere, while Solution A uses one core of the user's own machine.

## Predictability

| | Same instance, same setup | Time |
|---|---|---|
| Solution A | The same plan every time | Depends on machine load: up to 2.4 times longer at 15 solves at once than at 10 |
| Solution B | A different plan each run; valid in some runs and not in another on 8 of 24 cases | Across the four runs, the slowest run of a case took a median 2.3 times as long as the fastest (up to 3.9 times). First call output tokens vary by a median 2.3 times (up to 4.9 times) |

A user of Solution B can predict neither the wait for a given case nor whether its answer holds. A user of Solution A can predict both: the plan holds, and the wait grows with size.

## What the safeguards changed

| | Base | S4 stack | Kept stack | S8 stack |
|---|---:|---:|---:|---:|
| Invalid plans returned | 3 | 2 | 1 | 1 |
| No answer | 0 | 0 | 1 | 0 |
| Median time | 162 s | 137 s | 155 s | 165 s |
| Cost | $7.98 | $9.54 | $8.51 | $9.95 |

1. **Invalid answers fell from 3 to 1**, partly by turning one into a visible no answer (S7). With one run per setup and 1 to 3 cases moving between identical runs, the trend cannot yet be told apart from noise.
2. **No safeguard closes the gap to Solution A.** Each one reads only the instance and the LLM's own output, so each can miss. The whole plan review (S4) both fixed and broke plans across runs.
3. **A checker would close the gap, but the research rules it out.** Solution A's own checker could test each LLM plan and fall back to Solution A when it fails. That gives the guarantee back, at the cost of Solution A's time on the failed cases. It is the LLM-Modulo design (Kambhampati et al. 2024), and it measures a hybrid, not what the LLM can do on its own.

## When each solution is the better choice

Revised with the improved solver on all 72 cases ([Final comparison on all 72 cases](#final-comparison-on-all-72-cases)); the earlier table gave Solution B the wide-window cases, which no longer holds.

| Situation | Better choice | Why |
|---|---|---|
| Almost any case in this set | Solution A | Median 2.66 s against 190.4 s, and every answer it gives is valid |
| A wrong plan is costly | Solution A | Solution B gives no guarantee and no warning: 3 of the 68 plans it returned within 800 s were invalid |
| The case may be impossible | Solution A | It can prove there is no valid plan; Solution B can only claim it |
| The same answer is needed each time | Solution A | Solution B gives a different plan each run |
| The solver has not finished after a few minutes | Solution B as a fallback, with its plan checked | It returned valid plans on all 3 solver timeouts and was first on 7 cases where the search ran long; no case failed under both |

## Not yet covered

1. **Impossible cases.** Solution A can prove that a case has no valid itinerary; Solution B can only claim it. This half of correctness cannot be measured until the case set has impossible cases.
2. **Corner and uniform.** Covered for the final stack and the improved solver in [Final comparison on all 72 cases](#final-comparison-on-all-72-cases); the historical sections below use the 24 clustered cases only.
3. **Same machine.** The improved solver ran on a teammate's machine and the final stack through the API; the historical sections used a WSL laptop with about 10 solves at once for Solution A, a Mac through the CLI for Solution B, and a second laptop for the S8 run.
4. **Run to run noise.** The repeat runs, planned after all safeguard runs, will give confidence intervals and the share of cases valid in every run.
5. **Slack as the cause.** W rises with size in this set (Spearman +0.70); a sweep of W on fixed instances would show whether slack itself drives Solution B's time.
6. **Incremental S10 benefit.** No S10 repair was triggered on clustered. On corner and uniform it repaired 2 plans into valid ones and made 1 repair that introduced new errors ([STATUS_v2.md](STATUS_v2.md#selected-stack-on-corner-and-uniform)).
