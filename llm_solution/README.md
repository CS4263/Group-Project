# LLM Solution

The LLM planner (Solution B in `Project-Proposal.md`) and the independent checker.

The LLM writes the full itinerary itself: visiting order, day assignment, every time, and rest placement. Application code only checks and scores what it returns. No code here builds, searches for, or repairs an itinerary.

## Layout

| File | Responsibility |
|---|---|
| `schemas.py` | Loads instances and answer keys, defines the itinerary format and the JSON Schemas for structured output |
| `checker.py` | Validates a supplied itinerary against `docs/SCHEMA.md` and reports each violation precisely |
| `prompts.py` | Planning, feedback and self-verification prompts, in versions `v1`, `v2`, `v3` |
| `timing.py` | For the code times option, fills in visit times from the LLM's order, departure and rest length |
| `parser.py` | Pulls the JSON itinerary out of a response and rejects responses that contain code |
| `llm_client.py` | Model calls; `AnthropicClient` calls the Claude API, `ClaudeCLIClient` runs the local `claude -p` command, `DeepSeekClient` calls the DeepSeek API |
| `workflow.py` | Applies the selected safeguards with bounded retries and decides return or withhold |
| `evaluate.py` | Runs a configuration over cases and scores every result against the answer keys |

## Itinerary format

The LLM must return explicit times, so the checker never has to choose a departure time or rest position itself.

```json
{
  "status": "plan",
  "days": [
    {"depart": 505,
     "stops": [{"poi": "P2", "start": 540, "end": 600}, {"poi": "P1", "start": 675, "end": 735}],
     "rest": {"after": "P2", "start": 600, "end": 660},
     "return": 755},
    {"depart": 935, "stops": [{"poi": "P3", "start": 960, "end": 1020}], "rest": null, "return": 1045}
  ],
  "reason": null,
  "conflict_pois": null
}
```

To claim no plan exists, the LLM returns `"status": "infeasible"` with a `reason` and `conflict_pois`.

## Configurations

| Name | Structured output | Checker | Self verification | Samples |
|---|---|---|---|---|
| `baseline` | no | off | no | 1 |
| `schema` | yes | off | no | 1 |
| `checker_reject` | no | withhold invalid | no | 1 |
| `checker_retry` | no | feedback, up to 5 retries, then withhold | no | 1 |
| `self_verify` | no | off | up to 5 rounds | 1 |
| `self_consistency` | no | off | no | 5 |
| `schema_retry` | yes | feedback | no | 1 |
| `schema_retry_consistency` | yes | feedback | no | 5 |
| `all` | yes | feedback | up to 5 rounds | 5 |
| `schema_retry_improve` | yes | feedback, then one improvement round | no | 1 |
| `schema_proof` | yes | off | no | 1, plus one more call after an unproven infeasibility claim |
| `schema_proof_durations` | yes | off | focused duration check and one fix when flagged; no whole-plan review or recheck | 1, plus the `schema_proof` retry |
| `schema_proof_durations_temporal` | yes | off | S9, then S10 backward duration and opening-hours check, with one fix per check when flagged; no S4/S7 | 1, plus the `schema_proof` retry |
| `schema_proof_verify` | yes | off | 1 round, plans only | 1, plus the `schema_proof` retry |
| `schema_proof_verify_durations` | yes | off | 1 whole-plan review, then a duration check and one fix when flagged; no recheck | 1, plus the `schema_proof` retry |
| `schema_proof_verify_recheck` | yes | off | 1 round, plus a second review when the first says incorrect | 1, plus the `schema_proof` retry |
| `schema_proof_verify_recheck_durations` | yes | off | as `schema_proof_verify_recheck`, plus a check of every visit's length and one fix call when it flags | 1, plus the `schema_proof` retry |

The checker exists to score results. The constraint satisfaction results in `docs/STATUS_v0.md` use `schema`, so the checker plays no part in producing them. The configurations that put the checker in the loop (`checker_reject`, `checker_retry`, `schema_retry`, `schema_retry_consistency`, `all`, `schema_retry_improve`) remain in the code from the earlier optimisation work.

Safeguard semantics:

- **Checker feedback** sends the checker's violation messages back to the LLM. The checker never suggests a fix.
- **Self consistency** needs at least 3 of 5 samples to agree on the per-day visiting order of every day. From the agreeing group, it returns the first sample the checker accepts if the checker is on, otherwise the first sample. Without a majority it abstains.
- **Improvement round** sends a valid itinerary back with its own travel total, travel per day and five longest legs, all worked out from that itinerary, and asks for a different valid one with less travel. The shorter one is kept only if the checker accepts it, and the optimum from the answer key is never shown. Improvement attempts are tagged `+improve_v2`. The first wording (`improve_v1`) let the model return the same itinerary, and it always did.
- **Proof retry** (`schema_proof`, needs `--prompt v6` to `v11`) reads only the LLM's own `proof_kind` and `proven` fields. When the LLM claims infeasibility without marking it proven, one more call shows it its reason and asks for a complete itinerary; whatever that call returns is the answer. The checker plays no part.
- **Self verification** sends the LLM its own itinerary and asks it to recompute every time and check every rule, returning a verdict and a revised itinerary, which replaces the original. In `schema_proof_verify` it runs once, only on plans, after the proof retry.
- **Recheck of flagged plans** (`schema_proof_verify_recheck`, S7) acts only when the review's own verdict is "incorrect". A second review checks the revised itinerary; if that review also says "incorrect", or the first review gave no revision, the run returns no answer (`flagged_by_review`) instead of a plan the LLM itself rejected. Only the LLM's verdicts decide; the checker plays no part.
- **Duration check** (`schema_proof_durations`, `schema_proof_verify_durations` or `schema_proof_verify_recheck_durations`, S9) asks one narrow question per visit: the LLM copies each POI's duration from a durations list, then writes the visit's end minus start, and says whether they match. The visits are listed in the order of the POI list, not the day's sequence. If the LLM marks any visit as not matching, one more call gets the plan with the LLM's own mismatch lines and returns a corrected itinerary. Code never compares a duration itself. `schema_proof_durations` applies S9 directly after generation and any proof retry, with S4/S7 disabled. `schema_proof_verify_durations` keeps one S4 review before S9 but disables S7, allowing S9 to check the revision without a recheck or review-based abstention. Use prompt `v6` for these comparisons. `scripts/replay_duration_check.py` runs only these calls on a plan saved by an earlier run.
- **Temporal consistency check** (`schema_proof_durations_temporal`, S10) runs after S9 on the plan it returns. The model copies the required duration and scheduled-day opening hours, computes `end - listed_duration`, compares that implied start with the scheduled start, and checks opening/closing boundaries. Closed days are represented by null windows. Code passes source values and routes only the model's `duration_matches` and `window_matches` flags; it never computes or validates these comparisons. A flag triggers one full-itinerary repair. A missing/unparseable check leaves the plan unchanged; an unparseable repair or infeasibility claim also keeps the previous plan. This does not certify validity. The normal path uses three calls; the maximum is six including one proof retry and one repair each for S9 and S10. S4/S7 remain disabled. Check and repair attempts carry `temporal_check_v1` while generation stays on prompt `v6`.
- **Infeasibility claims** cannot be verified by the checker, so they are returned as claims and scored against the answer key.
- A withheld itinerary is an abstention, not a solved case.

Replay S10 alone on saved returned plans with `scripts/replay_temporal_check.py --client api --out <new-folder> <record.json> ...`. It preserves the original plans, records source hashes and settings, scores before/after offline and saves each completed replay for resuming. Existing outputs with different inputs/settings are rejected. This replay does not generate a fresh plan or run S1/S9. API execution requires sending the selected instance data and itineraries to the provider.

## Planner isolation

- The generator `id` is removed before prompting, since it reveals tier and constraint level.
- The model calls offer no tools, so the planner sees only the prompt and cannot read `output/` or run code. `ClaudeCLIClient` also disables MCP servers, settings, hooks and session history, and runs in an empty temporary directory.
- Only `evaluate.py` reads `output/`.

## Prompt versions and code times

| Option | What the LLM sees or writes |
|---|---|
| `--prompt v1` (default) | Rules, output format, and the instance as JSON |
| `--prompt v2` | The instance laid out for reading (labelled travel rows, each POI's latest start per day) and one solved example |
| `--prompt v3` | `v2` plus a planning approach described in words |
| `--prompt v4` | `v2` with the infeasibility rule rewritten: claim infeasible only with a specific contradiction, otherwise return the best complete itinerary |
| `--prompt v5` | `v4` for the constraint satisfaction cases: any itinerary that meets the rules is correct, with a hint to prefer short legs when days are full |
| `--prompt v6` | `v5` with a proof rule for infeasibility: a claim names one of six proof kinds in `proof_kind` and sets `proven`, and an estimate or a failed search does not count |
| `--prompt v7` | `v6` plus an audit rule: before answering with a plan, the model checks coverage, every leg including hotel legs, recomputed times and rest, and fixes what fails |
| `--prompt v8` | `v6` with each travel row cut to the legs within `max_leg_travel`, nearest first; unlisted legs may not be used. Without a leg limit it is the same as `v6` |
| `--prompt v9` | `v8` with the allowed legs in the fixed `v6` order instead of nearest first. Without a leg limit it is the same as `v6` |
| `--prompt v10` | `v6` with a `duration` field in every stop: the LLM copies the POI's duration next to `start` and `end`, and `end` must equal `start` + `duration` |
| `--prompt v11` | `v6` with the times worked out in the answer (S8): every stop gives `travel` (the leg into it), `arrive`, `start`, `duration` and `end`, and every day gives `return_travel`, so each time sits next to the numbers it is added from |
| `--code-times` | The LLM writes only each day's order, hotel departure and rest length. `timing.py` adds up the times, which follow by addition because waiting and lingering are not allowed; the checker then judges the result |

The text of an existing prompt version never changes. A change means a new version, so every result stays tied to the prompt that produced it. Each attempt records its `prompt_version`.

## Running

Tests (no model calls):

```bash
python3 -m pytest llm_solution/tests
```

A run (Claude models use `CLAUDE_API_TOKEN` from the environment or `.env`):

```bash
python3 -m llm_solution.evaluate --config baseline --cases 1-3 --repeats 3
python3 -m llm_solution.evaluate --config checker_retry --cases 41-72
python3 -m llm_solution.evaluate --config schema --cases 16 --model claude-haiku-5-5 --effort low
python3 -m llm_solution.evaluate --config schema --prompt v5 --model claude-sonnet-5-5 --effort low --cases 1-59
python3 -m llm_solution.evaluate --config schema --prompt v5 --model claude-sonnet-5-5 --effort low --impossible 1-16
python3 -m llm_solution.evaluate --config schema_proof --prompt v6 --model claude-sonnet-5-5 --effort low --cases 40-59
python3 -m llm_solution.evaluate --config schema_proof_verify --prompt v6 --model claude-sonnet-5-5 --effort low --cases 1-59  # the S4 stack, Base + S1 + S2 + S4
python3 -m llm_solution.evaluate --config schema_proof_verify_recheck --prompt v6 --model claude-sonnet-5-5 --effort low --cases 1-72  # the kept stack, Base + S1 + S2 + S4 + S7
python3 -m llm_solution.evaluate --config schema_proof_verify_recheck_durations --prompt v6 --model claude-sonnet-5-5 --effort low --cases 1-24  # the kept stack plus S9
```

`--impossible` runs the 16 `impossible_NNN` cases in place of `case_NNN`. Their ids name them as impossible, but `id` is never shown to the planner. A correct claim scores `correct_infeasible`; any returned plan is invalid by construction.

`--model` picks the model and `--effort` (`low` to `max`) sets the reasoning effort. A model name starting with `deepseek` (for example `deepseek-flash`) calls the DeepSeek API with `DEEPSEEK_API_TOKEN` from the environment or `.env`; DeepSeek accepts the efforts `low`, `high` and `max`. Its JSON mode guarantees valid JSON but does not enforce the schema, so `schema` configurations on DeepSeek are JSON mode, not full schema enforcement. Any other model name calls the Claude API with `CLAUDE_API_TOKEN`; effort and the JSON Schema go in `output_config`, and responses are streamed with a 30 minute cap per call. With `--client cli`, Claude models run through the local `claude -p` command instead, which needs no API key; those results are saved under `results/cli/` because their latency includes CLI startup. Latency grows with output tokens, so effort is the main speed control.

All model calls run one at a time, including self consistency samples, because concurrent calls slow each other down and distort latency. Do not run several evaluations at once. Each record keeps `wall_s` (what the user waits, end to end) and `latency_s` (summed over model calls).

Each case and repeat is saved to `results/<config>_<model>[_<effort>]/case_NNN_rN.json`, holding every attempt with its prompt version, response text, token counts and latency, plus the offline score. Reruns skip saved results, so an interrupted run can be resumed. `summary.json` holds the aggregate.

Outcomes are reported separately: `valid`, `invalid`, `abstained`, `correct_infeasible`, `false_infeasible`. `gap` is `(travel - best_travel) / best_travel` for valid itineraries, and is empty for the constraint satisfaction cases, whose answer keys have no `best_travel`.

A returned itinerary is never compared with `planted_plan` in the answer key, because a case can have more than one optimal route. It counts as valid when the checker finds every constraint met, and only its total travel is compared with `best_travel`. A negative gap would mean the plan beats `best_travel`.

A call that produces no model output (a spend limit, a network or API error) is not a planner result. The run stops with `call_failed` and saves nothing for that case, so rerunning the same command resumes from it. Timeouts and outputs cut off at the token limit are model outcomes and are recorded.

## Notes for API runs

- Results made before the switch to the Claude API ran through the `claude -p` command, whose latency includes a few seconds of CLI startup per call. They are kept under `results/cli/` and are not mixed with API results.
- To add a provider, write a class with the same `call(system, user, json_schema)` method returning an `LLMResponse`, and pass it to `Planner`.
