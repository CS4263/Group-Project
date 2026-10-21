# Status

## LLM solution

Code and usage: `llm_solution/README.md`.

### What exists

- **Independent checker** (`llm_solution/checker.py`). Validates an itinerary against every rule in `docs/SCHEMA.md` and reports each violation precisely. It never proposes, repairs or searches. Covered by 22 tests.
- **Planner workflow** (`llm_solution/workflow.py`). All five proposal safeguards, singly and combined: schema output, checker reject, checker feedback with up to 5 retries, self verification, and self consistency over 5 samples. Plus an improvement round that shows the LLM its own plan's travel per day and longest legs and asks for a different valid plan with less travel. The shorter plan is kept only if the checker accepts it, and the optimum is never shown.
- **Prompt versions** (`llm_solution/prompts.py`):

  | Version | Content |
  |---|---|
  | `v1` | Rules, output format, instance as JSON |
  | `v2` | `v1` with a readable instance layout (labelled travel rows, latest start per POI and day) and one solved example |
  | `v3` | `v2` plus a planning approach in words |
  | `v4` | `v2` with the infeasibility rule rewritten: claim infeasible only with a specific contradiction, otherwise return the best complete plan |

- **Code times option.** The LLM picks order, departure and rest length, and `timing.py` adds up the times. It makes no choices.
- **Model clients.** The Claude API with `CLAUDE_API_TOKEN` (the default), the local `claude -p` command for running without an API key (`--client cli`), and the DeepSeek API.
- **Evaluation** (`llm_solution/evaluate.py`). Scores every returned plan offline against the answer keys. Outcomes are `valid`, `invalid`, `abstained`, `correct_infeasible` and `false_infeasible`, plus gap, calls, tokens and wall time. Runs resume after an interruption. A call that produces no model output (for example a spend limit) stops the run without saving it.
- **Tests.** 43 tests, none of which call a model.

### Test conditions

- All model calls run one at a time. Concurrent calls slowed each other down and distorted latency.
- Gap is `(plan travel - best_travel) / best_travel`, using `best_travel` from the answer key. How `best_travel` was obtained (proven optimum or best known) is being checked by rerunning the CSP over all 88 cases; that run is still going.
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

### Next

- Narrow the gap: try the improvement call at a higher effort than the first plan, or more than one improvement round.
- Reduce false infeasibility: for example, ask the model once more for a complete plan whenever it claims infeasibility, and only accept the claim if it repeats it.
- Run the hill-climbing baseline on the same 30 cases for a direct comparison.

### Open questions

- How was `best_travel` obtained for the 24-POI cases: proven optimal, or best known? The CSP rerun will answer this.
- What are the hill-climbing gap and time on case_052? The thesis needs the LLM to match them.
- What wait limit, in seconds, counts as acceptable to a user?
