# Impossible test cases: timings and trade-off

This document records how both solutions did on the 9 impossible cases, `input/impossible_001` to `input/impossible_009`, and why we think Solution B is weaker than Solution A on them. These cases test the opposite of the 72 cases in the paper: there, every instance has a plan, so a claim of infeasibility is always wrong; here, no instance has a plan, so returning any plan is always wrong.

**Setup.** Base + S1 + S5 + S6 (config `schema_proof_durations_temporal`, prompt `v6`, `claude-sonnet-5-5`, low effort, Claude API), 1 run per case, one call at a time. S5 and S6 are the paper's labels; `STATUS_v2.md` and the code call them S9 and S10. The run had no time limit, so the 800 s limit is applied afterwards, as it was for the 72 cases.

**Raw results** are in `results/cases_v2/api/impossible/schema_proof_durations_temporal_claude-sonnet-5-5_low_v6/`. `results/` is git ignored, so the tables below are the repo's only copy of these numbers.

## In short

- **1 of 9 is valid within 800 s.** Only 2 of 9 are valid at all, and `impossible_002` took 813.9 s, so it counts as a timeout.
- **6 of 9 time out, and 2 of 9 are silent invalid plans.** The two plans leave out POIs and look like normal answers.
- **The cases take about 5 times as long as solvable ones.** Median time per case is 905.6 s, against 190.4 s on the 72 solvable cases.
- **Solution A reported no plan on all 9 within the limit,** at a median of 420.0 s, and answered before Solution B on every case.

## The cases

The answer keys in `output/` mark all 9 as `solvable: false` with `infeasibility_type: tight_windows`. No case turns on the ordering, leg limit or rest constraints, so only the base rules apply. Map type, size and window slack W are read from each case's generator id.

| Case | Map type | Size (days x POIs per day) | POIs | W |
|---|---|---|---:|---:|
| `impossible_001` | clustered | 5x10 | 50 | 60 |
| `impossible_002` | clustered | 6x8 | 48 | 60 |
| `impossible_003` | clustered | 5x9 | 45 | 100 |
| `impossible_004` | corner | 5x9 | 45 | 100 |
| `impossible_005` | corner | 5x10 | 50 | 120 |
| `impossible_006` | corner | 6x8 | 48 | 80 |
| `impossible_007` | uniform | 6x8 | 48 | 80 |
| `impossible_008` | uniform | 5x9 | 45 | 100 |
| `impossible_009` | uniform | 5x9 | 45 | 80 |

## Results

| Case | Final answer | Model's proof kind | Time | Result at 800 s |
|---|---|---|---:|---|
| `impossible_001` | Infeasible, marked proven | `window_clash` | 522.3 s | **Valid** |
| `impossible_002` | Infeasible, marked proven | `window_clash` | 813.9 s | Timeout |
| `impossible_003` | Plan missing P15, P23, P24, P25 | | 787.7 s | Invalid (silent) |
| `impossible_004` | Plan missing P20, P24 | | 511.0 s | Invalid (silent) |
| `impossible_005` | No answer: S1 retry cut off | | 1,479.8 s | Timeout |
| `impossible_006` | No answer: first call cut off | | 905.6 s | Timeout |
| `impossible_007` | No answer: S1 retry cut off | | 1,571.2 s | Timeout |
| `impossible_008` | No answer: first call cut off | | 920.9 s | Timeout |
| `impossible_009` | Infeasible, marked unproven | | 906.8 s | Timeout |

| Outcome | Within the 800 s limit | Ignoring the limit |
|---|---:|---:|
| Valid (infeasible, marked proven) | 1 | 2 |
| Infeasible, marked unproven | 0 | 1 |
| Invalid plan (silent) | 2 | 2 |
| No answer | 0 | 4 |
| Timeout | 6 | |

**How this differs from the scorer.** `evaluate.py` reports 3 `correct_infeasible` and 6 `invalid`. We count differently in two places:

- **`impossible_009` is not counted as valid.** The scorer accepts any infeasibility claim on an impossible case, but both of this run's claims were marked unproven, and the last one says "this is a failed search, not a proof".
- **The 4 runs with no answer are not called invalid plans.** The scorer labels them `invalid` with "The itinerary is not a JSON object", but the user receives nothing, so the failure is visible.

**"Proven" is the model's own label.** Nothing has checked the reasoning in the two proven claims. Only their conclusion is confirmed, by the answer keys.

Solution A, CSP, through `verify.py`:

| Case | Final answer | `verify.py` outcome | Time | Result at 800 s |
|---|---|---|---:|---|
| `impossible_001` | Infeasible | `UNPROVEN` | 167.2 s | Unproven |
| `impossible_002` | Infeasible | `UNPROVEN` | 391.6 s | Unproven |
| `impossible_003` | Infeasible | `UNPROVEN` | 420.0 s | Unproven |
| `impossible_004` | Infeasible | `UNPROVEN` | 92.7 s | Unproven |
| `impossible_005` | Infeasible | `UNPROVEN` | 434.7 s | Unproven |
| `impossible_006` | Infeasible | `UNPROVEN` | 734.8 s | Unproven |
| `impossible_007` | Infeasible | `UNPROVEN` | 96.4 s | Unproven |
| `impossible_008` | Infeasible | `UNPROVEN` | 454.2 s | Unproven |
| `impossible_009` | Infeasible | `UNPROVEN` | 482.0 s | Unproven |

**Unproven** because a "no plan exists" answer has no output for the constraint tests to run on.

## Timings

Every call, with its output tokens and time. A blank means the call did not run. The first call produces the plan or the claim; the S1 retry runs only after an unproven claim; S5 and S6 run only on a plan.

| Case | First call | S1 retry | S5 check | S6 check | Total time | Total output tokens |
|---|---:|---:|---:|---:|---:|---:|
| `impossible_001` | 68,597 / 522.3 s | | | | 522.3 s | 68,597 |
| `impossible_002` | 109,458 / 813.9 s | | | | 813.9 s | 109,458 |
| `impossible_003` | 99,667 / 764.3 s | | 1,240 / 8.0 s | 3,003 / 15.4 s | 787.7 s | 103,910 |
| `impossible_004` | 64,053 / 487.0 s | | 1,300 / 7.2 s | 3,173 / 16.8 s | 511.0 s | 68,526 |
| `impossible_005` | 75,227 / 602.2 s | 128,000 / 877.5 s, cut off | | | 1,479.8 s | 203,227 |
| `impossible_006` | 128,000 / 905.6 s, cut off | | | | 905.6 s | 128,000 |
| `impossible_007` | 81,318 / 600.8 s | 128,000 / 970.5 s, cut off | | | 1,571.2 s | 209,318 |
| `impossible_008` | 128,000 / 920.9 s, cut off | | | | 920.9 s | 128,000 |
| `impossible_009` | 105,694 / 780.8 s | 15,732 / 126.0 s | | | 906.8 s | 121,426 |

Solvable figures are from `docs/timing/llm/final_stack_cases.csv` and the paper's Table F1 and Table F6.

**Where the time went.** Of the 8,419 s, first calls took 6,398 s (76.0%), S1 retries 1,974 s (23.4%), and the S5 and S6 checks 47 s (0.6%). The checks are not what makes these cases slow.

**Time follows tokens.** First calls ran at 7.07 to 8.01 s per 1,000 output tokens, with a median of 7.44. At that rate, 800 s is about 108k tokens. Five of the 9 first calls reached 99k tokens or more, which leaves little or no room inside the limit.

Solution A, CSP, solve time per case:

| Case | Total time |
|---|---:|
| `impossible_001` | 167.2 s |
| `impossible_002` | 391.6 s |
| `impossible_003` | 420.0 s |
| `impossible_004` | 92.7 s |
| `impossible_005` | 434.7 s |
| `impossible_006` | 734.8 s |
| `impossible_007` | 96.4 s |
| `impossible_008` | 454.2 s |
| `impossible_009` | 482.0 s |

## Trade-off on the impossible cases

This section covers only these 9 cases. The causes below are our reading of the data, and we did not test any of them in isolation. Solution A's results are one run per case, from the tables above.

| | Solution A, CSP | Solution B, final stack |
|---|---|---|
| Correct answer within 800 s | 9 of 9 (reported no plan) | 1 of 9 |
| Median / total time | 420.0 s / 3,273.6 s | 905.6 s / 8,419.2 s |
| How "no plan exists" is reached | Search runs out of options (paper, Sect. 3.4) | Model's own reasoning and label |
| Can it return an invalid plan? | No, by construction | Yes: 2 on these 9 cases |
| How failure shows | No failure on these cases; a timeout would be visible | 6 timeouts, or a plan that looks valid (2) |

**1. Proving that no plan exists means ruling out every plan.** A search for a plan would end as soon as one good arrangement is found. These cases have no such ending, because the answer is a statement about all arrangements. Solution A is built for this: its search covers the whole space, and a branch is dropped only when it already breaks a constraint, so running out of options is a proof. Solution B has no such structure, and it can only conclude "impossible" by writing an argument.

**2. The model has no record of what it has covered, and no signal that it is finished.** Its search is free text in hidden reasoning, with nothing marking which branches are closed. It can keep going without knowing whether it is close to an answer. First calls took a median of 99,667 tokens, and 2 of them ran to the 128,000 token ceiling without an answer. The model's own words describe the result:

> "No complete itinerary found and no checkable proof of infeasibility." (`impossible_005`)

> "My best search placed 42 of the 48 POIs." (`impossible_007`)

**3. Every search step has to be written out.** Solution B's time is set by how much it writes, at about 7 to 8 s per 1,000 tokens. A solver can test and discard branches at machine speed, but each step of the model's search costs tokens and time. A search that needs many steps therefore runs into the 800 s limit, and exhausting the options is exactly the kind of search these cases need.

**4. These conflicts need a long argument, not a short one.** No single POI rules out a plan here; the conflict comes from several POIs together. The two proven claims show the cost: `impossible_001` names 5 POIs and took 68,597 tokens, and `impossible_002` names 13 POIs and took 109,458 tokens.

**5. The prompt and S1 push toward a plan.** Prompt `v6` tells the model: "Without a proof, keep searching: try other day assignments and orders, and return your best complete itinerary." When a claim is unproven, S1 asks for a complete itinerary again. On these cases the claim is right, so this works against the model:

- **S1 fixed nothing here and cost 23.4% of the time.** It ran 3 times. `impossible_005` and `impossible_007` had already reached the right conclusion and said it was unproven, and their retries ran to the token ceiling. `impossible_009`'s retry returned another unproven claim.
- **A failed retry loses the first claim.** The retry's result replaces the claim even when it is empty (`llm_solution/workflow.py:158`), so `impossible_005` and `impossible_007` end with no answer.
- **The two silent plans may have the same cause.** `impossible_003` and `impossible_004` returned a plan instead of saying they could not finish. The prompt's instruction to return a best itinerary could explain this, but we did not test it.

**6. The safeguards do not look at what is missing.** S5 and S6 check the visits a plan contains, so a POI left out gives them nothing to flag. Both flagged nothing on `impossible_003` and `impossible_004`, and apart from the missing POIs those plans broke no rule. A user would see a normal itinerary that skips 2 or 4 places, when the right answer is that the trip cannot be done. Every plan Solution A returns visits every POI, because a plan is only complete when all POIs are placed, and `verify.py` checks it with separate code.

**7. Solution B cannot show that its "no plan" answer is right.** The project rules forbid an external checker inside Solution B, so `proven` is only the model's opinion of its own reasoning. A reader has to trust it or check a long argument by hand. Solution A's answer rests on its correctness proof, and `verify.py` reports `UNPROVEN` when its own separate tests cannot confirm the claim, as on all 9, because these cases have no short certificate. CP-SAT's proofs (the paper's Appendix A.12) back the labels.

### What Solution B still offers

- **A correct answer with a reason a person can read.** `impossible_001` names the POIs involved and walks through the deductions.
- **Honest uncertainty, when it is allowed to stand.** The first calls on `impossible_005`, `impossible_007` and `impossible_009` all reached the right conclusion and marked it unproven. Those answers were useful, though each took at least 600 s.

Neither makes up for the 8 cases it did not answer validly within the limit.

## Known limitations

No further safeguard will be added for these cases, so these remain limitations of Solution B:

- **Silent plans that leave out POIs** (`impossible_003`, `impossible_004`).
- **Runaway generation** to the 128,000 token ceiling (`impossible_006`, `impossible_008`, and the retries on `impossible_005` and `impossible_007`).
- **S1 retries that lose a correct claim** (`impossible_005`, `impossible_007`).
- **Slow proofs:** the one proof past the limit, `impossible_002`, missed it by 13.9 s.

## Limits of this comparison

- **A small, selected set.** There are 9 cases, graded by how long the solver took to prove them, so they are not a random sample of impossible trips.

## Reproduction

```bash
python3 -m llm_solution.evaluate --client api \
  --config schema_proof_durations_temporal --prompt v6 \
  --model claude-sonnet-5-5 --effort low --impossible 1-9 \
  --out results/cases_v2/api/impossible/schema_proof_durations_temporal_claude-sonnet-5-5_low_v6
```
