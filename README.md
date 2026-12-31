# Classical vs. Contemporary AI for Multi-Day Itinerary Scheduling

**CS4263 · National University of Singapore · Group 3**

[Results](#results) · [Quick start](#quick-start) · [LLM planner](#run-the-llm-planner) · [Directory guide](#directory-guide) · [Paper](docs/SUMMARY.md)

Can a language model plan a trip as reliably as a constraint solver? We built two planners, generated **81 synthetic trips**, and checked whether each answer satisfied every rule. The constraint solver was faster on most trips, but the language model solved all three cases where the solver ran out of time.

## What makes a trip feasible?

Each day starts and ends at the hotel. The traveller must visit every point of interest exactly once, allowing enough time to travel and finish each visit before closing. Some trips also require visits in a specific order, limit the travel time of any single leg, or require a rest break.

For example, reaching a museum at 16:30 works for a 30-minute visit if it closes at 17:00. A 45-minute visit forces the planner to change the route or move the museum to another day. Sometimes no arrangement works. We included nine such trips to test whether each planner could recognise an impossible request.

## Two approaches

### Solution A · [Constraint satisfaction solver](solution.py)
We represent the trip as a sequence of visits and day breaks. The solver builds the sequence from left to right, ruling out choices that violate constraints as it goes. If it exhausts the search, it can report that no plan exists. A timeout leaves the question open.

### Solution B · [LLM planner](llm_solution/)
We ask a language model for a structured itinerary with explicit times. We tested safeguards including retries for unsupported claims of infeasibility, independent checks of visit durations and checks of the timeline. A separate [checker](llm_solution/checker.py) scores the final answers so we can measure which errors slipped through.

![LLM planning workflow showing the safeguards and decision points](docs/figures/paper/fig_pipeline.png)

## Results

We compared the planners on 72 solvable trips and nine impossible trips using an **800-second cutoff per case** (applied after the LLM runs). The LLM column shows our final configuration.

| Measure | CSP solver | LLM planner |
| --- | ---: | ---: |
| Valid plans | 69/72 | 65/72 |
| Invalid plans returned | 0/72 | 3/72 |
| Timeouts on solvable trips | 3/72 | 4/72 |
| Median runtime on solvable trips | 2.66 s | 190.4 s |
| Impossible trips correctly identified | 9/9 | 1/9 |

The LLM found a valid plan first on seven trips. Its three invalid answers also show why a fast response alone is a poor measure of success. In our experiments, targeted checks recovered some plans while broad self-review sometimes introduced errors into correct ones.

![Per-trip runtimes on logarithmic axes. Points below the diagonal favour the LLM. Arrows mark CSP timeouts.](docs/figures/paper/fig_llm_vs_csp.png)

Explore the [CSP timings](docs/timing/csp_v2.csv), [LLM outcomes](docs/timing/llm/final_stack_cases.csv) and [impossible cases](docs/IMPOSSIBLE.md).

## Quick start

We tested with Python 3.12 on macOS. Use macOS, Linux or WSL because the verifier uses Unix alarms. The CSP solver and verifier use only the Python standard library.

```bash
git clone https://github.com/CS4263/Group-Project.git
cd Group-Project
python3 -m venv .venv
source .venv/bin/activate
python3 verify.py case_002.json
```

Look for `VALID` and `1/1 passed`. The verifier reads [the trip](input/case_002.json), calls `solution.solve`, checks the returned plan against the constraints and [expected solvability](output/case_002.json), and writes a timestamped log under `logs/`.

Run the following commands from the repository root. Pass filenames without the `input/` prefix.

```bash
# Show detailed output for selected cases
python3 verify.py -v case_002.json case_003.json

# Solve and verify every case in input/
python3 verify.py
```

**Benchmark timing.** The checked-in [verifier](verify.py) sets `TIME_LIMIT` to 180 seconds per case. To match the paper's allowance, change that constant locally to `800` before the full run. This can take hours. The verifier exits with a nonzero status if any case fails or times out.

## Run the LLM planner

Install the optional dependencies and run the offline tests first.

```bash
python3 -m pip install anthropic pytest
python3 -m pytest -q llm_solution/tests
python3 -m llm_solution.evaluate --help
```

A live run sends trip data to the provider and can incur API charges. Set `CLAUDE_API_TOKEN` in your environment or in a local `.env` file at the repository root. Keep credentials out of Git.

This example uses the model and safeguards from the paper. If your account lacks access to that model, substitute an available model and record the change when comparing results.

```bash
python3 -m llm_solution.evaluate --client api \
  --config schema_proof_durations_temporal --prompt v6 \
  --model claude-sonnet-5-5 --effort low --cases 2 \
  --out results/example
```

Inspect `results/example/summary.json` and the individual run records. See the [planner guide](llm_solution/README.md) for other configurations and the [paper's reproduction section](docs/SUMMARY.md#reproduction) for the benchmark batches.

<details>
<summary>Visualise trips and reproduce the paper figures</summary>

Generate maps and opening-hour charts for all 81 inputs. Open the generated `docs/CASES.md` to browse them. The maps approximate the travel times in each input matrix.

```bash
python3 scripts/draw_cases.py
```

Redraw the seven paper figures from the committed CSV files without calling an API. This rewrites PNG and PDF files in `docs/figures/paper/`.

```bash
python3 -m pip install matplotlib
python3 scripts/plot_paper_figures.py
```

Rebuilding the underlying LLM tables with `python3 scripts/paper_tables.py` requires the original raw runs under `results/`. Those files are excluded from Git. A fresh clone already includes the [processed tables](docs/timing/llm/).

</details>

## Directory guide

```text
Group-Project/
├── solution.py           CSP representation and search
├── verify.py             Solver runner, plan validation and timing
├── input/                72 solvable and 9 impossible trip definitions
├── output/               Answer keys for the corresponding inputs
├── llm_solution/
│   ├── evaluate.py       Experiment runner and scoring
│   ├── llm_client.py     Model providers and authentication
│   ├── prompts.py        Versioned planning and review prompts
│   ├── workflow.py       Safeguards and retry decisions
│   ├── checker.py        Itinerary validation
│   └── tests/            Offline tests
├── scripts/              Case generation, visualisation and analysis
├── docs/
│   ├── SUMMARY.md        Group paper and reproduction notes
│   ├── figures/paper/    Charts and workflow diagrams
│   └── timing/           Benchmark data and experiment tables
├── archive/              Earlier benchmark versions
├── Project-Proposal.md   Original research proposal
└── LICENSE               MIT licence
```

## Further reading

- [Project proposal](Project-Proposal.md) and [full paper](docs/SUMMARY.md)
- [Trip schema and constraints](docs/SCHEMA.md)
- [Trade-off analysis](docs/TRADEOFF_FINAL.md)
- Benchmark development from [v0](docs/STATUS_v0.md) through [v1](docs/STATUS_v1.md) to [v2](docs/STATUS_v2.md)

## Authors and licence

Aw Ming Xuan, Jonathan Zheng, Lee Zhao Rui, Tan Ming Zhe and Wong Yu Zhen.

Released under the [MIT License](LICENSE).
