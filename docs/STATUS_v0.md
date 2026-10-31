# Status (v0)

This file covers the earlier case set, now in `archive/cases_v0/` (case numbers below refer to it). The current set is in `docs/STATUS_v2.md`; the set before it is in `archive/cases_v1/` and `docs/STATUS_v1.md`.

## LLM solution

Code and usage: `llm_solution/README.md`.

### What exists

- **Independent checker** (`llm_solution/checker.py`). Validates an itinerary against every rule in `docs/SCHEMA.md` and reports each violation precisely. It never proposes, repairs or searches. Covered by 22 tests.
- **Planner workflow** (`llm_solution/workflow.py`). All five proposal safeguards, singly and combined: schema output, checker reject, checker feedback with up to 5 retries, self verification, and self consistency over 5 samples. Plus an improvement round that shows the LLM its own plan's travel per day and longest legs and asks for a different valid plan with less travel. The shorter plan is kept only if the checker accepts it, and the optimum is never shown. The safeguards on top of the base solution, S1 to S5, are defined in [Safeguards](#safeguards); the kept stack is Base + S1 + S2 + S4 (`--config schema_proof_verify --prompt v6`).
- **Prompt versions** (`llm_solution/prompts.py`):

  | Version | Content |
  |---|---|
  | `v1` | Rules, output format, instance as JSON |
  | `v2` | `v1` with a readable instance layout (labelled travel rows, latest start per POI and day) and one solved example |
  | `v3` | `v2` plus a planning approach in words |
  | `v4` | `v2` with the infeasibility rule rewritten: claim infeasible only with a specific contradiction, otherwise return the best complete plan |
  | `v5` | `v4` for the constraint satisfaction cases: the travel objective is replaced by "any itinerary that meets the rules is correct", with a hint to prefer short legs when days are full |
  | `v6` | `v5` with a proof rule for infeasibility: a claim names a proof kind and says whether it is proven; an estimate or a failed search does not count |
  | `v7` | `v6` plus a pre-answer audit list (S3) |
  | `v8` | `v6` with each travel row cut to the legs within `max_leg_travel`, nearest first (S5) |
  | `v9` | `v6` with each travel row cut to the legs within `max_leg_travel`, in the fixed node order (S5b) |

- **Code times option.** The LLM picks order, departure and rest length, and `timing.py` adds up the times. It makes no choices.
- **Model clients.** The Claude API with `CLAUDE_API_TOKEN` (the default), the local `claude -p` command for running without an API key (`--client cli`), and the DeepSeek API.
- **Evaluation** (`llm_solution/evaluate.py`). Scores every returned plan offline against the answer keys. Outcomes are `valid`, `invalid`, `abstained`, `correct_infeasible` and `false_infeasible`, plus gap, calls, tokens and wall time. Runs resume after an interruption. A call that produces no model output (for example a spend limit) stops the run without saving it.
- **Tests.** 58 tests, none of which call a model.

### Constraint satisfaction cases

The research question changed from minimising travel to finding any valid plan, so every case is now a constraint satisfaction problem (see `docs/SCHEMA.md`). There are 69 cases, all with 5 days and 40 POIs, all solvable. `case_001` to `case_039` fall into two families, `case_050` to `case_069` are hard cases built from family A (see [Hard cases](#hard-cases-case_050-to-case_069)), and `case_040` to `case_049` bridge the gap between them (see [Bridge cases](#bridge-cases-case_040-to-case_049)):

| | Family A: `case_001` to `case_015`, `case_029` to `case_039` (26 cases) | Family B: `case_016` to `case_028` (13 cases) |
|---|---|---|
| Opening hours | One window shared by every POI in a case (09:00 to a close between 17:00 and 18:07) | About 40 different windows per case |
| Closed days | Each POI is open about 2.1 to 2.6 of the 5 days | Each POI is open 4 or 5 days |
| Visits | 30 and 60 minutes mixed, 1,620 to 1,890 minutes in total | All 30 or all 60 minutes, 1,200 or 2,400 minutes in total |
| Spare time | Visits fill about 70% of the open hours | Much looser |

Every case is drawn in `archive/cases_v0/docs/CASES.md`: a map of the POIs and each POI's opening hours per day.

A plan counts as correct when the checker finds every rule met. Scoring has no gap, since the answer keys hold no plan or travel figure.

The checker only scores. It is not used inside the planner workflow for the results reported here, so the LLM gets no retries, no feedback and no filtering from it. Every result in this section comes from one model call per case.

Setup: `schema` (schema-enforced output, one call, no checker in the loop), prompt `v5`, `claude-sonnet-5-5` at low effort, through the API, 1 run per case, calls one at a time.

| Cases | Correct | Wall time | Output tokens | Cost |
|---|---|---|---|---|
| Family A (26) | 25 of 26 | median 33s, range 26s to 101s | median 5.0k | $2.10 |
| Family B (13) | 13 of 13 | median 125s, range 73s to 456s | median 16.5k | $3.12 |
| All (39) | **38 of 39** | median 36s | | $5.22 |

Every case (Ord is the number of ordering rules; Travel is the plan's total travel minutes, recorded but not scored):

| Case | Family | Level | Ord | Max leg | Rest | Result | Wall time | Output tokens | Travel | Cost |
|---|---|---|---|---|---|---|---|---|---|---|
| case_001 | A | a | 0 | off | off | valid | 31s | 4.7k | 326 | $0.08 |
| case_002 | A | b | 2 | off | off | valid | 28s | 4.1k | 313 | $0.07 |
| case_003 | A | c | 1 | 27 | off | valid | 41s | 5.9k | 347 | $0.09 |
| case_004 | A | d | 1 | 27 | 10 | valid | 36s | 5.3k | 310 | $0.08 |
| case_005 | A | a | 0 | off | off | valid | 31s | 4.5k | 347 | $0.07 |
| case_006 | A | b | 1 | off | off | valid | 31s | 4.3k | 386 | $0.07 |
| case_007 | A | c | 1 | 25 | off | valid | 41s | 6.1k | 385 | $0.09 |
| case_008 | A | d | 1 | 25 | 5 | valid | 54s | 7.7k | 373 | $0.10 |
| case_009 | A | a | 0 | off | off | valid | 37s | 5.4k | 374 | $0.08 |
| case_010 | A | b | 2 | off | off | valid | 35s | 5.3k | 369 | $0.08 |
| case_011 | A | c | 1 | 28 | off | valid | 32s | 4.8k | 358 | $0.08 |
| case_012 | A | a | 0 | off | off | valid | 33s | 4.9k | 357 | $0.08 |
| case_013 | A | b | 2 | off | off | valid | 35s | 5.0k | 338 | $0.08 |
| case_014 | A | c | 1 | 27 | off | valid | 31s | 4.4k | 333 | $0.07 |
| case_015 | A | d | 1 | 18 | 46 | invalid (missing_poi) | 101s | 13.1k |  | $0.16 |
| case_016 | B | b | 1 | off | off | valid | 93s | 12.1k | 600 | $0.15 |
| case_017 | B | a | 0 | off | off | valid | 158s | 21.0k | 741 | $0.24 |
| case_018 | B | b | 2 | off | off | valid | 142s | 19.1k | 680 | $0.22 |
| case_019 | B | d | 2 | 26 | 35 | valid | 260s | 33.8k | 688 | $0.37 |
| case_020 | B | d | 3 | 30 | 39 | valid | 456s | 61.9k | 713 | $0.65 |
| case_021 | B | a | 0 | off | off | valid | 76s | 10.0k | 648 | $0.13 |
| case_022 | B | b | 1 | off | off | valid | 73s | 9.5k | 648 | $0.12 |
| case_023 | B | c | 1 | 25 | off | valid | 124s | 16.5k | 671 | $0.19 |
| case_024 | B | d | 1 | 25 | 190 | valid | 160s | 21.4k | 620 | $0.24 |
| case_025 | B | a | 0 | off | off | valid | 125s | 16.0k | 725 | $0.19 |
| case_026 | B | b | 2 | off | off | valid | 109s | 14.0k | 649 | $0.17 |
| case_027 | B | c | 2 | 29 | off | valid | 75s | 9.9k | 652 | $0.13 |
| case_028 | B | d | 2 | 29 | 81 | valid | 209s | 28.3k | 737 | $0.31 |
| case_029 | A | a | 0 | off | off | valid | 26s | 3.9k | 332 | $0.07 |
| case_030 | A | b | 1 | off | off | valid | 35s | 5.0k | 393 | $0.08 |
| case_031 | A | c | 1 | 40 | off | valid | 34s | 5.0k | 383 | $0.08 |
| case_032 | A | d | 1 | 28 | 10 | valid | 39s | 5.8k | 374 | $0.09 |
| case_033 | A | a | 0 | off | off | valid | 33s | 5.0k | 334 | $0.08 |
| case_034 | A | b | 1 | off | off | valid | 32s | 4.5k | 348 | $0.07 |
| case_035 | A | c | 1 | 42 | off | valid | 35s | 5.1k | 325 | $0.08 |
| case_036 | A | d | 1 | 22 | 5 | valid | 33s | 5.0k | 346 | $0.08 |
| case_037 | A | a | 0 | off | off | valid | 29s | 4.5k | 346 | $0.07 |
| case_038 | A | b | 2 | off | off | valid | 30s | 4.5k | 336 | $0.07 |
| case_039 | A | c | 1 | 29 | off | valid | 29s | 4.1k | 371 | $0.07 |

Findings on these cases:

1. **Correctness is high without any help from the checker.** 38 of 39 plans were valid from one call. The one failure, case_015, left out a POI; it has the tightest limits in family A (max leg 18, rest 46).
2. **Speed depends on the family, not on how tight the time is.** Family A fills about 70% of the open hours yet takes about 33s, because every POI shares one window and the arrival checks are simple. Family B has much more spare time but takes about 4 times longer, because each POI has its own window on each day.
3. **Time follows output tokens, almost all of it hidden thinking.** Family B used about 3 times the output tokens of family A, and case_020 alone used 62k.
4. **Comparison with the classical side.** `docs/SCHEMA.md` states that CP-SAT with 1 worker needs a median of at least 30s on every case. On that reference the LLM matches it on family A and is slower on family B.

Raw results: these runs used `schema_retry`, and the figures above are the first call of each case, which is exactly a `schema` run because the first prompt is the same. Files: `results/schema_retry_claude-sonnet-5-5_low_v5/`.

### Bridge cases (case_040 to case_049)

The hard cases are all about equally tight, so difficulty jumped from `case_039` straight to them: the CSP solver takes at most 12s on any of `case_001` to `case_039`, but times out on 19 of the 20 hard cases. The 10 bridge cases step up in between. Each loosens one hard case by s spare minutes, which shrink by about a fifth per case from 50 to 6, with 1, then 2, then 3 ordering rules (details in `docs/SCHEMA.md`). Every hard case was timed at every step, and the one used at each step was picked so that the CSP solver's time rises.

Tightness is the share of the open minutes that every plan must fill at least: each visit, the shortest allowed leg into it, and the rest block on every day. It is 0.73 to 0.87 in family A and 0.91 to 0.96 in the hard cases.

CSP solver: `solution.py` at commit b6db6dd, 600s limit, 10 cases at once. Every plan it found passes `verify.py`.

| Case | Hard case | Id | Spare (min) | Rules | Close | Max leg | Rest | Tightness | CSP solver |
|---|---|---|---|---|---|---|---|---|---|
| case_040 | case_055 | `d5_n40_hb07_d_s50` | 50 | 1 | 17:25 | 30 | 5 | 0.763 | 0.2s |
| case_041 | case_051 | `d5_n40_hb02_d_s40` | 40 | 1 | 17:42 | 23 | 18 | 0.787 | 0.5s |
| case_042 | case_063 | `d5_n40_hb16_d_s31` | 31 | 1 | 17:00 | 22 | 22 | 0.821 | 1.0s |
| case_043 | case_068 | `d5_n40_hb21_d_s25` | 25 | 1 | 17:13 | 23 | 37 | 0.848 | 1.8s |
| case_044 | case_067 | `d5_n40_hb20_d_s19` | 19 | 2 | 17:36 | 22 | 28 | 0.844 | 3.8s |
| case_045 | case_050 | `d5_n40_hb01_d_s15` | 15 | 2 | 17:03 | 20 | 31 | 0.866 | 5.5s |
| case_046 | case_062 | `d5_n40_hb15_d_s12` | 12 | 2 | 17:28 | 18 | 35 | 0.886 | 8.1s |
| case_047 | case_057 | `d5_n40_hb10_d_s10` | 10 | 3 | 17:08 | 20 | 35 | 0.884 | 11s |
| case_048 | case_054 | `d5_n40_hb06_d_s8` | 8 | 3 | 16:42 | 18 | 39 | 0.917 | 48s |
| case_049 | case_059 | `d5_n40_hb12_d_s6` | 6 | 3 | 16:17 | 19 | 32 | 0.897 | 169s |

For comparison, the same solver takes under 1s on 31 of `case_001` to `case_039` (1s to 2s on case_007, case_008 and case_010; 6s to 12s on case_015 to case_018 and case_020; 300s limit, run once, 20 at a time). Sonnet has not been run on the bridge cases.

### Hard cases (case_050 to case_069)

These were `case_040` to `case_059` until the bridge cases were added, and were moved up by 10 unchanged. The numbers below are the new ones; the raw runs in `pilot_v6/` use the old numbers.

Family A's rules at their tightest, aimed at the features of the cases the CSP solver could not solve: 3 ordering rules, at least 2 of them with the two POIs on different days; `max_leg_travel` equal to the longest leg of a planted plan; `min_rest` equal to the longest rest that plan can take on every day (38 to 74 min). A planted plan proves each case solvable; it is kept outside this repo. CP-SAT (1 worker, seed 0) found no plan within 600s on any of them.

Compared with family A at level d:

| | Family A, level d | Hard cases |
|---|---|---|
| Ordering rules | 1 | 3 |
| Cases with an ordering pair that never share an open day | 0 of 5 | 15 of 20 |
| `max_leg_travel` | 18 to 28 | 16 to 22 |
| Share of legs allowed by that limit | 47% to 76% | 35% to 58% |
| POIs whose hotel legs both fit the limit | 32 to 40 of 40 | 22 to 37 of 40 |
| `min_rest` | 5 to 46 | 38 to 74 |
| Open hours filled by visits and rest, before travel | 68% to 81% | 84% to 89% |

Same LLM setup as above (`schema`, `v5`, `claude-sonnet-5-5` at low effort, API, 1 call per case, no checker in the loop). The CSP solver is `solution.py` at commit b925953, with a 600s limit.

| | CSP solver | Sonnet |
|---|---|---|
| Valid plan | 1 (case_050, 72s) | 6 |
| Invalid plan | 0 | 2 |
| False infeasible | 0 | 12 |
| No answer (time limit) | 19 | 0 |

| Case | CSP solver | Sonnet | Wall time | Output tokens | Travel |
|---|---|---|---|---|---|
| case_040 | timeout | valid | 84s | 11.2k | 406 |
| case_041 | timeout | invalid (window_close) | 190s | 25.8k | 378 |
| case_042 | timeout | false infeasible | 14s | 1.5k |  |
| case_043 | timeout | false infeasible | 85s | 10.8k |  |
| case_044 | timeout | invalid (time_mismatch) | 124s | 17.0k | 334 |
| case_045 | timeout | valid | 167s | 22.2k | 385 |
| case_046 | timeout | false infeasible | 12s | 1.3k |  |
| case_047 | timeout | false infeasible | 15s | 1.6k |  |
| case_048 | timeout | false infeasible | 11s | 1.2k |  |
| case_049 | timeout | valid | 67s | 8.9k | 343 |
| case_050 | valid, 72s | false infeasible | 14s | 1.5k |  |
| case_051 | timeout | false infeasible | 9s | 1.0k |  |
| case_052 | timeout | false infeasible | 13s | 1.4k |  |
| case_053 | timeout | false infeasible | 11s | 1.1k |  |
| case_054 | timeout | valid | 202s | 27.2k | 357 |
| case_055 | timeout | valid | 109s | 15.1k | 355 |
| case_056 | timeout | false infeasible | 12s | 1.4k |  |
| case_057 | timeout | valid | 57s | 8.2k | 364 |
| case_058 | timeout | false infeasible | 14s | 1.7k |  |
| case_059 | timeout | false infeasible | 13s | 1.5k |  |

Sonnet used 276k input and 162k output tokens, about $2.17.

Sonnet wall time by outcome:

| Outcome | Cases | Median | Range |
|---|---|---|---|
| Valid | 6 | 97s | 57s to 202s |
| Invalid | 2 | 157s | 124s to 190s |
| False infeasible | 12 | 13s | 9s to 85s |
| All | 20 | 15s | 9s to 202s, 1224s in total |

Every valid plan arrived well inside the CSP solver's 600s limit, on cases where the solver timed out.

Findings on these cases:

1. **The two solvers fail in opposite ways.** The CSP solver never gives a wrong answer but runs out of time on 19 of 20; Sonnet always answers, the valid plans within 57s to 202s, but 14 of its 20 answers are wrong. They found plans on different cases, so together they solve 7 of 20.
2. **Sonnet gives up almost without trying.** 11 of the 12 false infeasibility claims took 9s to 15s and about 1k to 2k output tokens, against 57s to 202s and 8k to 27k for a valid plan. The reasons are rough capacity estimates, and the model often says so itself (case_042: "Capacity looks too tight, but I did not prove a contradiction or search for a plan"). This breaks the `v5` rule to claim infeasibility only with a specific contradiction.
3. **Two plans were returned but broke a rule:** case_041 ended a visit after closing, and case_044 had a time that did not add up.
4. **What makes a case hard for the CSP solver:** more ordering rules across days, a long rest and a short leg limit. The solver fills days in order and only notices an ordering rule is broken once the later POI is placed, so a wrong choice on an early day is found days later.

An earlier run by a teammate with `schema_retry` (checker feedback in the loop) gave 9 valid and 11 false infeasible. Its files and the scripts that built these cases are in the `pilot_v6/` folder outside this repo.

Raw results: `results/schema_claude-sonnet-5-5_low_v5/`.

### Impossible cases (impossible_001 to impossible_016)

The 16 unsolvable cases from the earlier practice set, converted to the constraint satisfaction format (see `archive/cases_v0/docs/IMPOSSIBLE.md`). They are smaller than the main cases (1 to 3 days, 10 to 24 POIs). Same setup as above.

| Correct infeasible | False plan | Wall time | Output tokens | Cost |
|---|---|---|---|---|
| **16 of 16** | 0 | median 3.6s, range 2s to 46s | 0.1k to 5.6k | $0.29 |

Every reason named the planted conflict, for example impossible_012: "P2 must be visited before P3 and P3 must be visited before P2". Only impossible_008 (two 60-minute visits sharing a 60-minute window on every day) took longer than 15s.

Raw results: `results/schema_claude-sonnet-5-5_low_v5/`.

## Methodology: base solution and safeguards

The research asks in which cases the LLM solution is preferable to the classical solver, and what it takes to get there. The method is to fix a **base solution**, then add **safeguards** one at a time, each named and defined below, and measure every step on the same cases.

### Base solution

`schema` with prompt `v5`, `claude-sonnet-5-5` at low effort, through the API: one call per case. It is the setup behind every result in the sections above. Its ingredients, kept fixed from here on:

- **Schema-constrained output.** The API forces the answer into the itinerary JSON format (`llm_solution/schemas.py`), so every answer parses.
- **Readable instance layout and a worked example** (from `v2`). Travel times as labelled rows, each POI's latest start per day, and one solved small case.
- **Strict infeasibility wording** (from `v4`). Claim infeasibility only with a specific contradiction, otherwise return the best complete itinerary.
- **Constraint satisfaction goal** (from `v5`). Any itinerary that meets the rules is correct; travel is not scored.

### Rules every safeguard follows

1. The LLM writes the whole itinerary. No code builds, searches for or repairs a plan.
2. The checker only scores. No safeguard may call it, read its verdict, or use it to retry or filter.
3. The planner never sees `output/` (the answer keys) or the instance `id`.
4. A safeguard may read only the instance and the LLM's own output.
5. Every call runs one at a time, so wall times are not distorted.
6. A safeguard that changes a prompt adds a new prompt version; existing versions never change.

### How safeguards are introduced and measured

Each new safeguard is added on top of all earlier ones and gets the next number (S1, S2, ...). A safeguard that shows no gain stays in this record with its result, marked as such, so every attempt is visible. Each step is run on the 20 hard cases (`case_040` to `case_059`), where the base solution has the most room to improve, and on the 16 impossible cases, which must stay correct. Every step is recorded as one column of the [cumulative results](#safeguard-results).

Two kinds of measurement are used, depending on where the safeguard acts:

- **Across runs**, for a safeguard that changes the first call (a prompt change such as S1 or S3). Its run is compared with the run before it. Runs vary: Base + S1 + S2 was run twice and gave 18 and 19 valid of 20, with the invalid plans on different cases each time. So a difference of 1 or 2 cases between two runs is within noise.
- **Within one run**, for a safeguard that acts after the first call (S2, S4). Every call is recorded, so the answer before the safeguard and the answer after it are both scored on the same case in the same run. This shows exactly what the safeguard fixed and broke, without run-to-run noise, so 1 run is enough.

## Safeguards

### S1 Proof rule

- **Problem it targets.** On the hard cases the base solution claimed infeasibility on 12 of 20, all solvable, after 9s to 15s, using rough capacity estimates it often admitted were not proofs (case_042: "Capacity looks too tight, but I did not prove a contradiction or search for a plan").
- **What it changes.** Prompt `v6`: `v5` with the infeasibility rule replaced by the proof rule below, and two new output fields, `proof_kind` and `proven`. The schema allows `proof_kind` to be only one of the six kinds or null.
- **What it reads.** Nothing beyond the base solution. It is a prompt and format change only.
- **Code.** `PROOF_RULE` and `PROOF_FIELDS` in `llm_solution/prompts.py`; `proof_schema` in `llm_solution/schemas.py`. Run with `--config schema --prompt v6`.

The proof rule, as the model sees it:

> Answer "infeasible" only with a proof, and name its kind in proof_kind:
> - always_closed: a POI is closed on every day.
> - window_too_short: on every day a POI is open, its latest start is before its open time.
> - window_clash: POIs whose windows, durations and travel times cannot all fit into the days they are open.
> - ordering_cycle: ordering rules that form a cycle.
> - ordering_vs_hours: an ordering rule that the POIs' open days and hours make impossible to meet.
> - capacity_bound: the time some visits need exceeds the time available, where every term is an exact sum or a guaranteed minimum, such as each POI's cheapest incoming leg. Words like "about", "roughly" or "looks too tight" mean it is an estimate, not a proof.
>
> Set proven to true only if every step of the reason can be checked against the instance. An estimate or a failed search is not a proof: legs between nearby POIs are often much shorter than the average leg, and the legs from and to the hotel can fall outside the POIs' opening hours. Without a proof, keep searching: try other day assignments and orders, and return your best complete itinerary.

The new output fields:

```
  "conflict_pois": null, or the POI ids that make it impossible,
  "proof_kind": null, or the kind of proof (see the infeasibility rule),
  "proven": null, or true only if the reason is a proof
```

### S2 Unproven claim retry

- **Problem it targets.** An infeasibility claim the model itself says is not a proof. With S1 the model labels such claims, so they can be caught without the checker.
- **Trigger.** The answer has status "infeasible" and does not have both `proven` true and a `proof_kind`. Read from the model's own fields only.
- **What it does.** One more call, with the instance, the claim's reason, and a request for a complete itinerary. Whatever that call returns is the answer, so there is at most 1 extra call per case.
- **What it reads.** The instance and the model's own claim. Never the checker.
- **Code.** `proof_retry` in `llm_solution/workflow.py` and `unproven_prompt` in `llm_solution/prompts.py`. Run with `--config schema_proof --prompt v6`.

The retry prompt, after the instance:

> Your previous answer said no valid itinerary exists, without a proof:
> <the reason from the claim>
> 
> An estimate or a failed search is not accepted. Build a complete itinerary: assign the POIs to days, respecting open days and ordering rules, then schedule each day. Answer "infeasible" again only with proven set to true and one of the listed proof kinds. Return the itinerary as the JSON object.

### S3 Pre-answer audit

- **Problem it targets.** Invalid plans. Under Base + S1 and Base + S1 + S2 the hard cases had 2 each: a hotel leg over `max_leg_travel` (case_046, in both runs), a missing POI (case_053), and a visit shorter than its duration (case_042). Under the base solution, case_041 ended a visit after closing and case_044 had a return time that did not add up. The model knows every one of these rules but does not check them before answering.
- **What it changes.** Prompt `v7`: `v6` plus the audit rule below, appended to the rules. The output format is unchanged.
- **What it reads.** Nothing beyond S1. It is a prompt change only; no code checks the plan.
- **Code.** `AUDIT_RULE` in `llm_solution/prompts.py`. Run with `--config schema_proof --prompt v7`.
- **Status.** Tried, no measurable gain (see [results](#safeguard-results)). Not kept: later safeguards build on Base + S1 + S2.

The audit rule, as the model sees it:

> Before you answer with a plan, check it against this list and fix anything that fails:
> - Coverage: count the POIs across all days. Every POI in the list appears exactly once.
> - Legs: every leg is at most max_leg_travel, including each day's first leg from the hotel and last leg back to the hotel.
> - Times: on each day, recompute every arrival as the previous departure plus the travel minutes. Each start equals its arrival and is at or after opening, each end equals the start plus that POI's duration and is at or before closing, and the return equals the last departure plus the travel back to the hotel.
> - Rest: on each day with 2 or more visits, exactly one rest block of at least min_rest, starting when a visit ends, and never after the last visit.

### S4 Self verification

- **Problem it targets.** Invalid plans, the failure left after S1 and S2: 1 or 2 per run on the hard cases, on a different case each run, from slips such as a hotel leg over `max_leg_travel` or a start before arrival. S3 showed that a reminder while planning does not help; S4 makes checking a separate task on a finished plan.
- **Trigger.** Every plan, after S2. Infeasibility claims are not reviewed, since S1 already makes the model state its proof.
- **What it does.** One more call shows the model the instance and its own plan and asks it to recompute every arrival, start, end and return time from the travel matrix and check windows, ordering, leg limits, rest and coverage. It returns a verdict, a list of issues and a revised itinerary, and the revised itinerary is the answer. One round only.
- **What it reads.** The instance and the model's own plan. Never the checker.
- **Code.** `self_verify` and `verify_rounds` in `llm_solution/workflow.py`, `verify_prompt` in `llm_solution/prompts.py`. Run with `--config schema_proof_verify --prompt v6`.
- **Status.** Kept. The stack is now Base + S1 + S2 + S4.

The review prompt, after the instance:

> Proposed itinerary:
> <the model's plan as JSON>
>
> Verify this itinerary against every rule: recompute each arrival, start, end and return time from the travel matrix, and check windows, ordering, leg limits, rest and coverage.

The prompt ends with the output format for the verdict, the issues and the revised itinerary. The prompt text is the existing `verify_prompt`, unchanged.

### S5 Allowed legs only, and S5b in fixed order

S5 is the first safeguard aimed at speed rather than accuracy. S5b is a second version of the same idea, not a step on top of S5: a prompt has one travel layout, so each is tested on Base + S1 + S2 + S4.

- **Problem it targets.** Time. The travel matrix is 69% of the instance text, and most of its legs can never be used: on case_048 only 642 of the 1640 legs are within `max_leg_travel`. The idea was that a shorter table means less to read and less hidden thinking spent ruling out legs.
- **Trigger.** Every case with a `max_leg_travel`. Without one, the prompt is the same as `v6`.
- **What it does.** S5 (`v8`) lists, for each origin, only the legs within the limit, nearest first. S5b (`v9`) lists the same legs in the fixed node order used by `v6`. Both say that a leg that is not listed takes longer than `max_leg_travel` and may not be used. Everything else, including the worked example's layout, follows the same change.
- **What it reads.** The instance only. It restates rule 8 in a shorter form and makes no choices for the model.
- **Code.** `render` in `llm_solution/prompts.py`. Run with `--config schema_proof_verify --prompt v8` (S5) or `--prompt v9` (S5b).
- **Status.** Not kept. Input fell by about 30%, but output tokens, which is where the time goes, barely moved, and accuracy did not improve (see [S5 and S5b results](#s5-and-s5b-results)). The stack stays Base + S1 + S2 + S4.

A travel row as the model sees it, on case_041:

> S5: `P12: P7 11, P37 11, P10 12, P3 14, P18 15, P13 16, P11 17`
>
> S5b: `P12: P3 14, P7 11, P10 12, P11 17, P13 16, P18 15, P37 11`

S5b was added after the S5 review misread a leg in the sorted layout (finding 2 of the S5 and S5b results). A first version of S5b kept every destination and printed a dash for a leg over the limit, but it was only about 5% shorter than `v6` (17.4k characters against 18.3k on case_048, S5 is 10.7k), since most travel times are 1 or 2 digits. It was replaced by the fixed order version before any run.

### S6 Visit length in the answer

The first safeguard aimed at the easy cases (see [Why the kept stack is weaker on the easy cases](#why-the-kept-stack-is-weaker-on-the-easy-cases)), built on the kept stack, Base + S1 + S2 + S4.

- **Problem it targets.** Wrong visit lengths, the most common slip left: 3 of 26 first plans on family A under the kept stack gave a POI 30 minutes instead of 60, or the other way round, and the S4 review missed 3 of 4 such slips on the final run.
- **Trigger.** Every plan and every review.
- **What it does.** Prompt `v10` adds a `duration` field to every stop, placed between `start` and `end`, so the model writes the visit length just before it works out the end time. The output format says: "duration: that POI's duration copied from the POI list; end = start + duration". The schema requires the field in plans and in the review's revised itinerary, and the worked example's answer carries it. No code fills in or corrects any value.
- **What it reads.** The instance and the model's own output only.
- **Code.** `DURATION_STOPS_FIELD` and `with_durations` in `llm_solution/prompts.py`, `duration_schema` in `llm_solution/schemas.py`. Run with `--config schema_proof_verify --prompt v10`.
- **Status.** Not concluded. The run on `case_001` to `case_039` was stopped after 23 cases, because the research moves to a different set of test cases.

Partial run, 1 run, against the kept stack's final run on the same cases:

| | Kept stack (S4) | + S6 |
|---|---|---|
| Family A, `case_001` to `case_015`: valid | 14 of 15 | 15 of 15 |
| Family A: median wall time | 49s | 52s |
| Family B, `case_016` to `case_023`: valid | 8 of 8 | 6 of 8 |
| Family B: median wall time | 173s | 216s |
| First plans with a wrong visit length | 0 | 0 |
| Cost of these 23 cases | $5.20 | $6.71 |

1. **No wrong visit lengths in 23 first plans, but no proof of a gain yet.** The 3 family A cases that had one under the kept stack (`case_032`, `case_036`, `case_037`) were not reached. The one family A gain, `case_008`, was a review error under the kept stack, not a visit length.
2. **Two new failures on family B, neither a visit length.** Family B had been 13 of 13 in every earlier run. `case_020`: the first call wrote 80k output tokens and claimed infeasibility with no proof kind, and the S2 retry was cut off at 128k tokens, 1606s in all. `case_022`: the first plan arrived at P8 at 791, before it opens at 805; the review named exactly this issue but returned the same times. Whether the extra field causes these, or they are noise, one partial run cannot tell.

Raw results: `results/schema_proof_verify_claude-sonnet-5-5_low_v10/` (23 cases).

## Safeguards compared with the literature

Where S1 to S5 sit against published work on LLM planning and self-correction. The references are from general knowledge of the field, not a systematic search.

**The strongest published methods use a checker or solver in the loop, which rule 2 forbids.** On travel planning benchmarks (TravelPlanner, Xie et al. 2024; Natural Plan, Zheng et al. 2024) the large gains come from systems where a program checks or builds the plan: LLM-Modulo (Kambhampati et al. 2024) feeds an external checker's critiques back to the LLM, and Hao et al. (2024) have the LLM translate the problem into constraints for an SMT solver. Both are ruled out here because the research asks what the LLM can do on its own. The `schema_retry` config (checker feedback) is the LLM-Modulo idea and is kept only as a reference point, never as a safeguard.

**Self-correction without external feedback is known to be weak.** Huang et al. (2023), "Large Language Models Cannot Self-Correct Reasoning Yet", and Stechly, Valmeekam and Kambhampati (2024) on planning tasks found that an LLM reviewing its own answer often misses errors and sometimes changes a correct answer into a wrong one. S4 shows both: on the final run it missed 3 of 4 wrong visit lengths, and it turned a valid plan into an invalid one twice across all runs (case_041 under S5, case_008 on the final run).

| Safeguard | Closest technique in the literature | Where ours sits |
|---|---|---|
| S1 Proof rule | Structured output; requiring a justification before abstaining | Specific to this problem; no direct published comparison known |
| S2 Unproven claim retry | A retry triggered by the model's own stated uncertainty | Simple version |
| S3 Pre-answer audit | A checklist in the prompt | Tried, no gain, in line with the weak results for intrinsic self-checks |
| S4 Self verification | Self-Refine (Madaan et al. 2023), intrinsic self-correction | Basic form: one review of the whole answer, with the known weaknesses |
| S5 Allowed legs only | Input simplification and pruning | Cut input, not thinking, so no speed gain |
| `samples=5` (built, not used as a safeguard) | Self-consistency (Wang et al. 2022) | Majority vote on routes, which works poorly when every valid plan differs |

Stronger techniques that fit the rules, since each reads only the instance and the LLM's own output:

1. **Factored verification** (Chain-of-Verification, Dhuliawala et al. 2023). Replace one review of the whole plan with small, separate questions, ideally answered without the whole plan in view, for example "P27's visit runs 573 to 633: what is its duration in the instance, and does it match?" Narrow independent questions are what make it work better than a whole-answer review, and the S4 failures (a missed duration, a misread leg) come from rereading and trusting the whole plan.
2. **Writing out the arithmetic** (in the spirit of scratchpads and chain of thought). Make each value the model relies on an explicit field, such as each stop's `duration`, so `end = start + duration` is visible in its own answer. This is S6.
3. **Best of N with the LLM as judge** (generative verifiers, Zhang et al. 2024; universal self-consistency, Chen et al. 2023). Several plans, then the LLM picks one by factored checks. It costs N times as much, so it only pays where first plans often fail.
4. **Compute where it is needed** (Snell et al. 2024, scaling test-time compute). Decide from the instance alone how much checking a case gets, for example no review on a case with no leg limit and no rest.
5. **Decomposition** (least-to-most, plan-and-solve). Assign POIs to days first, then schedule each day in its own call. Shorter calls with fewer slips, but more calls; it targets speed on the hard cases more than accuracy on the easy ones.

## Safeguard results

**Case numbers.** Every safeguard run in this and the following sections was made before commit `36f7ace` moved the hard cases up by 10, so they are numbered `case_040` to `case_059` here: old `case_040` is now `case_050`, and so on up to old `case_059`, now `case_069`. The cases themselves did not change. The bridge cases now at `case_040` to `case_049` have not been run with the LLM solution. `case_001` to `case_039` and the impossible cases are unchanged.

Every step: `claude-sonnet-5-5` at low effort, API, calls one at a time, checker used only to score.

S1 + S2 has two runs (run 1 and run 2, the noise check). S3 and S4 each build on S1 + S2.

| | Base | + S1 | + S1 + S2, run 1 | + S1 + S2, run 2 | + S1 + S2 + S3 | + S1 + S2 + S4 |
|---|---|---|---|---|---|---|
| Hard cases: valid | 6 | 17 | 18 | 19 | 17 | **20** |
| Hard cases: invalid or no answer | 2 | 2 | 2 | 1 | 3 | **0** |
| Hard cases: false infeasible | 12 | 1 | 0 | 0 | 0 | 0 |
| Hard cases: median wall time | 15s | 107s | 122s | 109s | 111s | 119s |
| Hard cases: wall time range | 9s to 202s | 43s to 602s | 48s to 1163s | 46s to 592s | 55s to 1228s | 69s to 603s |
| Hard cases: valid plans in under 600s (the CSP limit) | 6 | 16 | 17 | 19 | 17 | 19 |
| Hard cases: S2 retries | | | 5 | 7 | 4 | 4 |
| Hard cases: cost | $2.17 | $4.94 | $5.53 | $5.08 | $6.19 | $5.52 |
| Impossible cases: correct | 16 of 16 | 16 of 16 | 16 of 16 | 16 of 16 | 16 of 16 | 16 of 16 |
| Impossible cases: median wall time | 3.6s | 4.3s | 4.1s | 4.0s | 3.7s | 4.0s |
| Impossible cases: cost | $0.29 | $0.40 | $0.35 | $0.41 | $0.50 | $0.30 |

Each cell is the outcome and wall time, with the number of calls when there was more than 1. Bold marks a case that is wrong under the base solution and valid with the safeguards.

| Case | Base | + S1 | + S1 + S2, run 1 | + S1 + S2, run 2 | + S1 + S2 + S3 | + S1 + S2 + S4 |
|---|---|---|---|---|---|---|
| case_040 | valid, 84s | valid, 183s | valid, 77s | valid, 151s | valid, 82s | valid, 130s (2 calls) |
| case_041 | invalid (window_close), 190s | **valid**, 602s | **valid**, 161s | **valid**, 66s | invalid (duration), 73s | **valid**, 230s (3 calls) |
| case_042 | false infeasible, 14s | **valid**, 190s | invalid (duration), 52s | **valid**, 91s | **valid**, 113s | **valid**, 80s (2 calls) |
| case_043 | false infeasible, 85s | **valid**, 431s | **valid**, 245s | **valid**, 343s (2 calls) | **valid**, 441s (2 calls) | **valid**, 245s (2 calls) |
| case_044 | invalid (time_mismatch), 124s | **valid**, 87s | **valid**, 82s | **valid**, 107s | invalid (time_mismatch), 594s (2 calls) | **valid**, 234s (3 calls) |
| case_045 | valid, 167s | valid, 131s | valid, 169s (2 calls) | valid, 46s | valid, 62s | valid, 77s (2 calls) |
| case_046 | false infeasible, 12s | invalid (max_leg), 43s | invalid (max_leg), 48s | **valid**, 49s | **valid**, 59s | **valid**, 89s (2 calls) |
| case_047 | false infeasible, 15s | **valid**, 59s | **valid**, 60s | **valid**, 90s (2 calls) | **valid**, 119s | **valid**, 95s (2 calls) |
| case_048 | false infeasible, 11s | **valid**, 426s | **valid**, 1163s (2 calls) | **valid**, 499s (2 calls) | no answer (cut off), 1228s (2 calls) | **valid**, 603s (3 calls) |
| case_049 | valid, 67s | valid, 71s | valid, 69s | valid, 110s | valid, 72s | valid, 138s (2 calls) |
| case_050 | false infeasible, 14s | **valid**, 105s | **valid**, 187s | **valid**, 144s | **valid**, 124s | **valid**, 236s (2 calls) |
| case_051 | false infeasible, 9s | **valid**, 110s | **valid**, 62s | **valid**, 65s | **valid**, 62s | **valid**, 163s (2 calls) |
| case_052 | false infeasible, 13s | **valid**, 77s | **valid**, 124s (2 calls) | invalid (time_mismatch), 160s (2 calls) | **valid**, 139s (2 calls) | **valid**, 121s (2 calls) |
| case_053 | false infeasible, 11s | invalid (missing_poi), 139s | **valid**, 272s (2 calls) | **valid**, 592s (2 calls) | **valid**, 208s | **valid**, 91s (3 calls) |
| case_054 | valid, 202s | valid, 93s | valid, 130s | valid, 111s | valid, 128s | valid, 69s (2 calls) |
| case_055 | valid, 109s | valid, 83s | valid, 121s | valid, 65s | valid, 67s | valid, 89s (2 calls) |
| case_056 | false infeasible, 12s | **valid**, 135s | **valid**, 241s (2 calls) | **valid**, 120s (2 calls) | **valid**, 109s | **valid**, 117s (2 calls) |
| case_057 | valid, 57s | valid, 79s | valid, 65s | valid, 59s | valid, 75s | valid, 71s (2 calls) |
| case_058 | false infeasible, 14s | false infeasible, 169s | **valid**, 162s | **valid**, 281s (2 calls) | **valid**, 214s | **valid**, 129s (2 calls) |
| case_059 | false infeasible, 13s | **valid**, 51s | **valid**, 80s | **valid**, 55s | **valid**, 55s | **valid**, 89s (2 calls) |

S4 within its run, each plan scored before and after the review:

| Before the review | Verdict | After the review | Cases |
|---|---|---|---|
| valid | correct, plan unchanged | valid | 17 |
| valid | incorrect, but plan returned unchanged | valid | 2 (case_053, case_058) |
| invalid (`max_leg`) | incorrect, plan revised | **valid** | 1 (case_054) |
| valid | revised into an invalid plan | invalid | 0 |

The review call took a median of 14s (11s to 20s) and cost $1.10 over the 20 cases.

Findings:

1. **S1 does almost all of the work.** On its own it cut false infeasibility from 12 to 1 and raised valid plans from 6 to 17. The model now builds plans instead of giving up, which is why the median time rises from 15s to 107s.
2. **S2 works as designed, and how often it is needed varies.** Base + S1 left 1 false claim (case_058), which the model had marked unproven, so S2 would have caught it. In the runs with S2, 4 to 7 first calls claimed infeasibility, all marked unproven, and the retry turned every one into a plan, except case_048 under S3 (finding 6).
3. **Run-to-run noise is 1 or 2 cases.** The two runs of Base + S1 + S2 gave 18 and 19 valid. The invalid plans were case_042 and case_046 in run 1 and case_052 in run 2, each valid in the other run.
4. **The impossible cases are not hurt.** In every safeguard step all 16 were claimed with `proven` true and a fitting proof kind, so S2 never fired and S4 never reviewed them.
5. **S3 shows no gain; S4 does.** S3's reminder while planning left 3 invalid plans or no answer. S4's separate review caught the one invalid plan in its run (case_054, a hotel leg over `max_leg_travel`), revised it into a valid plan, and broke none of the 19 valid ones, giving 20 of 20. It added a median of 14s per case. Its two false alarms (case_053 and case_058) were harmless, since the model returned the plan unchanged. With only 1 invalid plan to fix in this run, S4 has been tested on one kind of slip.
6. **Runaway calls.** case_048 is the slowest case in every safeguard step (426s to 1228s). Under S3 its S2 retry wrote 128k output tokens, the most the API allows, over 908s and was cut off before any answer. A cap on time or tokens would be a separate safeguard.

### S5 and S5b results

S5 has two full runs on the hard and impossible cases. S5b was run twice on the 7 cases that failed in any earlier run with S1 + S2 (case_041, case_042, case_044, case_046, case_048, case_052, case_056).

All 20 hard cases:

| | + S1 + S2 + S4 | + S5, run 1 | + S5, run 2 |
|---|---|---|---|
| Valid | 20 | 18 | 18 |
| Invalid or no answer | 0 | 2 | 2 |
| Median wall time | 119s | 104s | 137s |
| Wall time range | 69s to 603s | 66s to 1176s | 65s to 297s |
| Valid plans in under 600s | 19 | 17 | 18 |
| Median input tokens per case | 30.1k | 21.4k (both runs) | |
| Median output tokens per case | 15.7k | 15.3k (both runs) | |
| Cost | $5.52 | $5.81 | $4.98 |
| Impossible cases: correct | 16 of 16 | 16 of 16 | 16 of 16 |
| Impossible cases: median wall time | 4.0s | 4.0s | 4.1s |

The 7 cases that failed in an earlier run, all on Base + S1 + S2 + S4:

| | S4 (1 run) | S5 (2 runs) | S5b (2 runs) |
|---|---|---|---|
| Valid | 7 of 7 | 10 of 14 | 12 of 14 |
| Median wall time | 121s | 105s | 114s |
| Slowest | 603s | 1176s | 1725s |
| Median input tokens | 30.3k | 20.1k | 20.5k |
| Median output tokens | 17.1k | 15.2k | 16.5k |
| Cost per run | $2.49 | $2.12 | $3.18 |

| Case | S5, run 1 | S5, run 2 | S5b, run 1 | S5b, run 2 |
|---|---|---|---|---|
| case_041 | valid, 140s (2 calls) | invalid (time_mismatch), 246s (2 calls) | valid, 92s (2 calls) | invalid (duration), 239s (2 calls) |
| case_042 | valid, 101s (2 calls) | valid, 81s (2 calls) | valid, 71s (2 calls) | valid, 118s (2 calls) |
| case_044 | valid, 69s (2 calls) | valid, 251s (3 calls) | valid, 157s (2 calls) | valid, 236s (2 calls) |
| case_046 | valid, 88s (2 calls) | valid, 74s (2 calls) | valid, 92s (2 calls) | valid, 111s (2 calls) |
| case_048 | no answer (cut off), 1176s | invalid (duration), 179s (2 calls) | no answer (cut off), 1226s (2 calls) | valid, 1725s (3 calls) |
| case_052 | valid, 107s (2 calls) | valid, 103s (2 calls) | valid, 105s (2 calls) | valid, 65s (2 calls) |
| case_056 | invalid (duration), 78s (2 calls) | valid, 231s (2 calls) | valid, 161s (2 calls) | valid, 70s (2 calls) |

The other 13 hard cases under S5, run 1 and run 2: case_040 87s and 196s, case_043 284s and 297s, case_045 71s and 104s, case_047 82s and 69s, case_049 66s and 103s, case_050 116s and 170s, case_051 158s and 108s, case_053 698s and 166s, case_054 73s and 65s, case_055 258s (3 calls) and 164s, case_057 136s and 110s, case_058 129s and 288s, case_059 78s and 79s, all valid.

Findings:

1. **A shorter table does not mean less thinking.** S5 cut input by about 30% but output tokens by only about 3%, and output is where the time goes (about 7s per 1k tokens). The median moved from 119s to 104s and 137s across the two runs, within run-to-run spread. The model's thinking is spent on building the days, not on reading the table.
2. **The sorted layout cost accuracy once.** In S5 run 2 the first plan for case_041 was valid. The review read P12 to P11 as 11 minutes, the first number in the sorted row (P7), when it is 17, and revised the plan into an invalid one. This is the first time S4 broke a valid plan. Under S5b, the review broke no valid plan; its one invalid plan was already wrong before the review.
3. **The remaining slips are visit lengths, which neither layout touches.** Three invalid plans gave a 60 minute visit only 30 minutes: case_048 and case_056 under S5, case_041 under S5b. In each, the review called the plan correct.
4. **case_048 is still the runaway.** It was cut off at 128k output tokens in one run of each (1176s and 1226s), and the one S5b plan that did come back took 1725s. In the S5b cut off run the first call claimed infeasibility unproven and the S2 retry ran out. Only a cap on time or output tokens addresses this, which is a separate safeguard.

Raw results: `results/schema_claude-sonnet-5-5_low_v5/` (Base), `results/schema_claude-sonnet-5-5_low_v6/` (Base + S1), `results/schema_proof_claude-sonnet-5-5_low_v6/` (Base + S1 + S2, files `_r0` for run 1 and `_r1` for run 2), `results/schema_proof_claude-sonnet-5-5_low_v7/` (Base + S1 + S2 + S3), `results/schema_proof_verify_claude-sonnet-5-5_low_v6/` (Base + S1 + S2 + S4), `results/schema_proof_verify_claude-sonnet-5-5_low_v8/` (S5, `_r0` and `_r1`), `results/schema_proof_verify_claude-sonnet-5-5_low_v9/` (S5b, the 7 cases only).

## Final run: the kept stack on every case

The last run on this branch: Base + S1 + S2 + S4 (`--config schema_proof_verify --prompt v6`), `claude-sonnet-5-5` at low effort, API, calls one at a time, 1 run, on all 59 solvable cases and the 16 impossible cases. The checker only scores. `case_001` to `case_039` had not been run with any safeguard before, so they are the regression check.

| Cases | Base (`schema`, `v5`) | Base + S1 + S2 + S4 |
|---|---|---|
| Family A (26): valid | 25 | 23 |
| Family A: median wall time | 33s | 48s |
| Family A: cost | $2.10 | $3.52 |
| Family B (13): valid | 13 | 13 |
| Family B: median wall time | 125s | 138s |
| Family B: cost | $3.12 | $4.41 |
| Hard (20): valid | 6 | 19 |
| Hard: false infeasible | 12 | 0 |
| Hard: median wall time | 15s | 139s |
| Hard: valid plans in under 600s | 6 | 18 |
| Hard: cost | $2.17 | $6.21 |
| All 59: valid | **44** | **55** |
| All 59: valid plans in under 600s | 44 | 54 |
| All 59: cost | $7.39 | $14.14 |
| Impossible (16): correct | 16 | 16 |
| Impossible: median wall time | 3.6s | 4.0s |
| Impossible: cost | $0.29 | $0.45 |

The base figures for `case_001` to `case_039` are from [Constraint satisfaction cases](#constraint-satisfaction-cases), and for the hard and impossible cases from [Safeguard results](#safeguard-results).

The S4 review across the 59 cases, each first plan scored before and after the review:

| Before the review | Verdict | After the review | Cases |
|---|---|---|---|
| valid | correct, plan unchanged | valid | 52 |
| valid | incorrect, but plan returned unchanged | valid | 2 |
| invalid (`duration`) | incorrect, plan revised | **valid** | 1 (case_037) |
| invalid (`duration`) | correct, plan unchanged | invalid | 3 (case_032, case_036, case_058) |
| valid | incorrect, plan revised | invalid | 1 (case_008) |

S2 fired twice, both on hard cases, and both retries returned valid plans. It never fired on the impossible cases.

| Case | Family | Result | Wall time | Calls | Output tokens | Cost |
|---|---|---|---|---|---|---|
| case_001 | A | valid | 49s | 2 | 6.7k | $0.13 |
| case_002 | A | valid | 48s | 2 | 6.5k | $0.13 |
| case_003 | A | valid | 53s | 2 | 7.2k | $0.13 |
| case_004 | A | valid | 46s | 2 | 6.8k | $0.13 |
| case_005 | A | valid | 51s | 2 | 7.1k | $0.13 |
| case_006 | A | valid | 58s | 2 | 8.8k | $0.15 |
| case_007 | A | valid | 49s | 2 | 7.5k | $0.14 |
| case_008 | A | invalid (day_count) | 62s | 2 | 7.0k | $0.13 |
| case_009 | A | valid | 42s | 2 | 6.7k | $0.13 |
| case_010 | A | valid | 47s | 2 | 7.1k | $0.13 |
| case_011 | A | valid | 41s | 2 | 6.8k | $0.13 |
| case_012 | A | valid | 42s | 2 | 6.6k | $0.13 |
| case_013 | A | valid | 54s | 2 | 7.7k | $0.14 |
| case_014 | A | valid | 58s | 2 | 8.4k | $0.14 |
| case_015 | A | valid | 97s | 2 | 14.2k | $0.20 |
| case_016 | B | valid | 121s | 2 | 13.9k | $0.20 |
| case_017 | B | valid | 226s | 2 | 29.5k | $0.36 |
| case_018 | B | valid | 588s | 2 | 79.9k | $0.86 |
| case_019 | B | valid | 254s | 2 | 30.8k | $0.37 |
| case_020 | B | valid | 574s | 2 | 73.8k | $0.80 |
| case_021 | B | valid | 67s | 2 | 8.7k | $0.15 |
| case_022 | B | valid | 95s | 2 | 12.6k | $0.19 |
| case_023 | B | valid | 109s | 2 | 14.2k | $0.21 |
| case_024 | B | valid | 183s | 2 | 25.0k | $0.31 |
| case_025 | B | valid | 128s | 2 | 17.0k | $0.23 |
| case_026 | B | valid | 186s | 2 | 20.4k | $0.27 |
| case_027 | B | valid | 94s | 2 | 12.3k | $0.19 |
| case_028 | B | valid | 138s | 2 | 19.0k | $0.25 |
| case_029 | A | valid | 44s | 2 | 7.0k | $0.13 |
| case_030 | A | valid | 38s | 2 | 6.3k | $0.12 |
| case_031 | A | valid | 45s | 2 | 7.1k | $0.13 |
| case_032 | A | invalid (duration) | 49s | 2 | 7.9k | $0.14 |
| case_033 | A | valid | 55s | 2 | 7.2k | $0.13 |
| case_034 | A | valid | 42s | 2 | 6.8k | $0.13 |
| case_035 | A | valid | 45s | 2 | 7.1k | $0.13 |
| case_036 | A | invalid (duration) | 68s | 2 | 9.3k | $0.15 |
| case_037 | A | valid | 49s | 2 | 7.4k | $0.14 |
| case_038 | A | valid | 48s | 2 | 7.6k | $0.14 |
| case_039 | A | valid | 44s | 2 | 7.2k | $0.13 |
| case_040 | hard | valid | 96s | 2 | 13.6k | $0.20 |
| case_041 | hard | valid | 68s | 2 | 10.8k | $0.17 |
| case_042 | hard | valid | 93s | 2 | 13.7k | $0.20 |
| case_043 | hard | valid | 222s | 2 | 31.3k | $0.37 |
| case_044 | hard | valid | 158s | 2 | 22.3k | $0.28 |
| case_045 | hard | valid | 146s | 2 | 20.2k | $0.26 |
| case_046 | hard | valid | 79s | 2 | 11.9k | $0.18 |
| case_047 | hard | valid | 170s | 2 | 24.5k | $0.30 |
| case_048 | hard | valid | 822s | 2 | 112.8k | $1.19 |
| case_049 | hard | valid | 134s | 2 | 16.2k | $0.22 |
| case_050 | hard | valid | 207s | 2 | 23.5k | $0.30 |
| case_051 | hard | valid | 107s | 2 | 14.3k | $0.20 |
| case_052 | hard | valid | 120s | 2 | 14.5k | $0.21 |
| case_053 | hard | valid | 470s | 3 | 51.8k | $0.61 |
| case_054 | hard | valid | 145s | 2 | 17.1k | $0.23 |
| case_055 | hard | valid | 216s | 3 | 29.8k | $0.39 |
| case_056 | hard | valid | 83s | 2 | 12.3k | $0.18 |
| case_057 | hard | valid | 66s | 2 | 10.1k | $0.16 |
| case_058 | hard | invalid (duration) | 204s | 2 | 27.9k | $0.34 |
| case_059 | hard | valid | 118s | 2 | 16.8k | $0.23 |

Findings:

1. **The safeguards pay off where the base solution failed.** On the hard cases valid plans rose from 6 to 19, and false infeasibility fell from 12 to 0. Across all 59 cases, 55 valid against 44. The impossible cases stay 16 of 16.
2. **On the easy cases they cost time and gain nothing.** Family A fell from 25 to 23 valid, within the run-to-run noise of 1 or 2 cases, and became about 45% slower and 70% dearer, since every plan now gets a review call. Family B stayed 13 of 13 and slowed by about 10%.
3. **The slip left is the visit length.** Four first plans gave a POI the wrong duration (30 for 60, or 60 for 30). The review fixed one (case_037) and called the other three correct. This is the same slip as in the S5 and S5b runs, so it is the clearest target for a next safeguard.
4. **The review can break a valid plan.** On case_008 it claimed the plan had 6 days, when it had 5, and returned a revised itinerary with only 1 day. With case_041 under S5, that is the second valid plan broken by the review. Nothing outside the LLM checks the revision, by design (rule 2), so the review is the one safeguard that can make a plan worse.
5. **case_048 is still the slowest case,** at 822s and 113k output tokens, near the 128k cap. case_018 and case_020 (family B) took 588s and 574s. A cap on time or output tokens remains the main speed lever.

Raw results: `results/final_schema_proof_verify_claude-sonnet-5-5_low_v6/` (`cases/` and `impossible/`).

### Why the kept stack is weaker on the easy cases

Each call's own time and tokens, against the base solution on the same cases:

| | Family A | Family B |
|---|---|---|
| Valid, base, then kept stack | 25, then 23 | 13, then 13 |
| Median wall time, base, then kept stack | 33s, then 48s | 125s, then 138s |
| Kept stack, plan call alone | 35s, 5.0k output tokens | 123s, 16.4k output tokens |
| Kept stack, review call | 12.5s, 2.2k output tokens | 13.5s, 2.3k output tokens |

1. **The review is all of the extra time and does nothing for accuracy here.** The plan call takes the same time and tokens as the base solution; the added 13s per case, and most of the added cost, is the S4 review. On family A the review fixed 1 plan (case_037), broke 1 (case_008) and missed 3, a net of zero.
2. **The failures left are visit lengths.** 3 of 26 first plans on family A gave a POI the wrong duration, 30 for 60 or the other way round; the base run had none in its 26. Family A is the only easy family that mixes 30 and 60 minute visits (family B uses one duration per case, so it cannot make this slip), and the worked example has only 60 minute visits. S1's text says nothing about durations, and 3 against 0 from one run each is within noise (about a 12% chance), so S1 is not shown to cause it; it is the most common slip left.
3. **25 against 23 is mostly noise.** case_008 failed because of the review, not the plan. Family B's accuracy did not change; it only paid the review's 13s.

These point to three safeguards: a visit length in the answer (S6), a factored review that checks durations and keeps the day and POI counts (S7), and a review only on tight cases (S8). See [Safeguards compared with the literature](#safeguards-compared-with-the-literature).

## Earlier optimisation cases

Everything below covers the earlier cases (1 to 3 days, 10 to 24 POIs, minimising travel), which have since been replaced. Case numbers in this section refer to that earlier set, not to the current files: for example, case_052 here is a 3-day case, not today's case_052.

### Test conditions

- All model calls run one at a time. Concurrent calls slowed each other down and distorted latency.
- A plan is judged only by the checker: it is valid when every constraint is met. It is never compared with `planted_plan` in the answer key, because a case can have more than one optimal route.
- Gap is `(plan travel - best_travel) / best_travel`, comparing only the total travel with `best_travel` from the answer key.
- Tuning results come from 1 to 3 repeats per setting, so small differences are within noise.
- The final results ran through the Claude API. Every tuning result ran through the `claude -p` command, before the switch to the Claude API. Its latency includes a few seconds of CLI startup per call, so it is not directly comparable with API runs. Those results are kept under `results/cli/`; API results go under `results/`.
- A test run on case_001 through both clients (`v4`, Sonnet at low effort, `schema_retry`) returned a valid, optimal plan on the first call: 11s through the API and 10s through the CLI. The API run's answer came back as schema-enforced JSON.

### Results

Models compared on single runs:

| Case | Model, effort | Config | Result | Output tokens | Wall time |
|---|---|---|---|---|---|
| case_001 (1 day, 10 POIs) | Opus, default | baseline | valid, 0% gap | 2.6k | 23s |
| | Sonnet, default | baseline | valid, 0% | 2.4k | 18s |
| | DeepSeek Flash, default | baseline | valid, 0% | 9.5k | 38s |
| case_016 (1 day, 15 POIs, all constraints) | Opus, default | checker_retry | valid, 0% | 10.6k | 102s |
| | Sonnet, default | checker_retry | valid, 22.7% | 3.2k | 25s |
| | Sonnet, low | checker_retry | valid, 19.8% (fixed after 1 retry) | 4.8k | 38s |
| | DeepSeek Flash, default | checker_retry | valid, 0% | 74.5k | 325s |
| case_072 (3 days, 24 POIs, all constraints) | Opus, default | schema_retry | valid, 5.0% | 50.4k | 487s |
| | Sonnet, default | schema_retry | valid, 5.0% | 60.0k | 450s |
| | DeepSeek Flash, default | schema_retry | false infeasible | 152.9k | 703s |

Prompt variants, Sonnet at low effort, `schema_retry`:

| Case | Variant | Outcomes | Gaps of valid plans | Wall times |
|---|---|---|---|---|
| case_001 | `v1`, `v2`, `v3`, code times | 3 of 3 valid each | 0% in every run | 9s to 13s |
| case_016 | `v1` | 3 of 3 valid | 13.0%, 13.8%, 20.6% | 14s to 16s |
| | `v2` | 3 of 3 valid | 2.8%, 12.6%, 16.6% | 14s to 15s |
| | `v3` | 3 of 3 valid | 12.1%, 12.6%, 13.4% | 15s to 17s |
| | code times | 3 of 3 valid | 8.9%, 15.0%, 20.6% | 11s to 24s |
| case_072 | `v1` | 1 valid, 2 false infeasible | 0.3% | 208s to 623s |
| | `v2` | 2 valid, 1 false infeasible | 3.3%, 3.3% | 497s to 1499s |
| | `v3` | cancelled, no answer after about 25 minutes | | |
| | code times | 2 false infeasible | | 424s, 953s |
| | `v4` | 2 of 2 valid | 0.3%, 5.0% | 553s, 662s |
| case_052 (3 days, 24 POIs, all constraints) | `v2` | 2 of 2 valid | 15.2%, 30.7% | 248s, 678s |
| | `v4` | 2 of 2 valid | 28.4%, 29.8% | 150s, 171s |
| | `v4` with one improvement round | 2 of 2 valid | 15.2%, 35.7% | 124s, 357s |

The CSP solver takes about 1s on most cases and 800+s on case_052.

Reworked improvement round (`improve_v2`) on case_052, through the API, `v4`, Sonnet at low effort:

| Run | First plan | After the improvement round | Extra time |
|---|---|---|---|
| 1 | 456 travel, 33.3% gap | 423 travel, 23.7% gap | 18s |
| 2 | 432 travel, 26.3% gap | unchanged; the attempt was invalid (waiting) | 14s |

### Final results

Setup frozen before these runs: `schema_retry_improve`, prompt `v4`, `claude-sonnet-5-5` at low effort, through the API, 1 run per case. None of these cases were used for tuning.

| Cases | Outcomes | Gaps of valid plans | Wall time | Cost |
|---|---|---|---|---|
| 30 untuned 3-day cases (case_041 to case_071, without case_052) | 28 valid, 2 false infeasible (case_062, case_064), 0 invalid | median 6.0%, max 20.7%; 2 at 0%, 12 within 5%, 13 from 5% to 15%, 3 above 15% | median 185s, range 64s to 441s | about $8.03 |
| 16 impossible cases | 16 correct infeasible | | median 3s; 15 within 16s, one 155s | about $0.43 |

Every valid plan was accepted by the checker on the first call. Cost uses Sonnet 5.5 prices of $2 per million input tokens and $10 per million output tokens.

### Findings

1. **Latency follows output tokens, almost all of which is hidden thinking.** On case_072 the visible answer is about 1,200 characters while the model writes 27k to 203k tokens. Shortening the requested output does not help.
2. **Small cases are solved quickly by every Claude setting.** The 3-day, 24-POI cases are the bottleneck.
3. **False infeasibility is the main failure on large cases.** Sonnet at low effort, prompts `v1` to `v3` and code times, falsely claimed infeasibility in 5 of 8 finished case_072 runs. The checker cannot catch this, because it only verifies plans.
4. **Prompt layout and the worked example (`v2`) helped a little,** but not clearly beyond noise. The planning approach (`v3`) made the large case slower. Moving the time arithmetic into code (code times) did not reduce tokens and still gave false infeasibility.
5. **`v4` fixed false infeasibility.** Across case_052 and case_072 it returned 4 valid plans in 4 runs, each accepted by the checker on the first call. On case_052 it took 150s and 171s, under a quarter of the CSP's 800+s. Its gaps on case_052 are high, at about 29%; on case_072 they were 0.3% and 5.0%, but it took 553s and 662s there.
6. **DeepSeek Flash wrote 4 to 7 times more tokens** than the Claude models and wrongly declared case_072 infeasible after about 12 minutes. It was dropped.
7. **Effort is applied correctly.** At `max`, a case_016 call was still thinking after 10 minutes; at `low` it took 25s.
8. **No hidden retries.** Every recorded Claude call used exactly 2 CLI turns.
9. **The first improvement round (`improve_v1`) did nothing.** In both case_052 runs the model returned the same itinerary in 7s to 8s with about 900 tokens, taking the prompt's offer to "return the same itinerary". The gaps of 15.2% and 35.7% come entirely from the first call, which varies widely between runs.
10. **The reworked round (`improve_v2`) rarely helps.** It cut case_052 from 33.3% to 23.7% once, but across the 28 valid final plans it shortened only 2, by 1 and 4 minutes. 23 came back unchanged despite the prompt asking for a different plan, and 3 were invalid. It costs a median 12s per case, so it is cheap but almost no gain.
11. **On untuned cases the frozen setup is reliable.** 28 of 30 valid with a median gap of 6.0% in about 3 minutes, and all 16 impossible cases were correctly identified, almost all within seconds.
12. **False infeasibility is reduced, not gone.** On case_062 and case_064 the model claimed infeasibility on the first call with a detailed but wrong argument; on case_064 it even said its check was not exhaustive. Since the checker cannot test a claim, the workflow returns it unchanged.

## Next

- Run the classical solver on `case_001` to `case_039`, timed the same way, so speed can be compared case by case (done for `case_040` to `case_059`).
- Make the review safer: for example, keep the original plan when the revision changes the number of days or POIs, read from the LLM's own output only (case_008).
- A cap on time or output tokens for runaway calls such as case_048, as a separate safeguard. S5 showed the time is in the model's thinking, not in reading the instance, so this is now the main speed lever.
- A check on visit lengths: the most common slip left (finding 3 of the S5 results and of the final run), missed by the S4 review in 3 of 4 cases on the final run. S6 (a `duration` field per stop) is built but its run was stopped after 23 cases; rerun it on the new test cases.
- On the new test cases, the other easy case safeguards from [Why the kept stack is weaker on the easy cases](#why-the-kept-stack-is-weaker-on-the-easy-cases): a factored review (S7) and a review only on tight cases (S8).
- Speed up family B: for example, one call that assigns POIs to days followed by one smaller call per day, or the code times option with `v5`.
- Build more realistic variants of the cases. Harder ones now exist (`case_050` to `case_069`, with the bridge cases `case_040` to `case_049` leading up to them); `case_001` to `case_039` leave little room for the safeguards to show an effect.

## Open questions

- What are the hill-climbing gap and time on case_052? The thesis needs the LLM to match them.
- What wait limit, in seconds, counts as acceptable to a user?
