# Classical vs. Contemporary AI for Multi-Day Itinerary Scheduling

Aw Ming Xuan, Jonathan Zheng, Lee Zhao Rui, Tan Ming Zhe, Wong Yu Zhen (Group 3)

National University of Singapore, Singapore

Markdown copy of the group paper (`docs/splnproc2510.docm.docx`, LNCS format). Only the Reproduction section at the end is not in the paper. Every number comes from the saved runs: `scripts/paper_tables.py` rebuilds the tables in `docs/timing/llm/` from `results/`, and `scripts/plot_paper_figures.py` draws the figures in `docs/figures/paper/`. Solution A's results on the 72 cases are in `docs/timing/csp_v2.csv`, built by `scripts/csp_logs_to_csv.py`, and both solutions' results on the 9 no-plan cases are in `docs/IMPOSSIBLE.md`.

---

**Abstract.** We compare a classical constraint satisfaction solver with a large language model (LLM) planner for multi-day itinerary scheduling under opening hours, travel times and optional ordering, leg-length or rest constraints. On 72 solvable synthetic instances with an 800 s limit, the solver returns 69 valid plans and three timeouts; the safeguarded LLM returns 65 valid plans, three silently invalid plans and four timeouts. Median runtimes are 2.66 s and 190.4 s, and the LLM finds a valid answer first on only seven cases, including the solver's three timeouts. On nine impossible instances, the solver reports infeasibility on all nine within the limit, the LLM on one. Targeted safeguards recover some plans, while broad self-review damages valid ones.

**Keywords:** Itinerary scheduling, Constraint satisfaction, Large language models.

---

## 1 Problem Review and Formulation

### 1.1 Background and Motivation

Travellers increasingly plan trips with AI (54% have; 43% of these use it to build itineraries [8]), yet only 8% rely on it alone and 51% verify its answers [10]. The caution is justified: a planner can return a plausible but invalid itinerary, such as a visit to a point of interest (POI) after it closes, and GPT-4 passed only 0.6% of TravelPlanner tasks [14]. Multi-day scheduling therefore makes a good test for comparing a classical constraint solver with a large language model (LLM): validity can be checked exactly, and POIs must be assigned to days as well as ordered.

### 1.2 Problem Definition, Scope and Success Criteria

We seek any valid itinerary over N days. The hotel is node 0, POIs are P = {1,…,n}, and days are D = {1,…,N}. Each POI i has duration dᵢ ∈ {30, 60} minutes and opening window [eᵢₖ, lᵢₖ] on day k, or is closed. Our instances use symmetric travel times tᵢⱼ. Daily routes πᵏ = (0, πᵏ₁, …, πᵏₘₖ, 0) visit every POI exactly once. Each day starts at τ₀ and returns by τ₀ + H. Waiting and lingering are prohibited, so service starts on arrival:

s(πᵏⱼ) = s(πᵏⱼ₋₁) + d(πᵏⱼ₋₁) + ρᵏⱼ + t(πᵏⱼ₋₁, πᵏⱼ)

Here s(πᵏ₀) = τ₀, d(0) = 0, and ρᵏⱼ = 0 unless rest is enabled. Each instance includes C1 and at most one additional rule:

- **C1 Base:** Visits satisfy eᵢₖ ≤ s(i) and s(i) + dᵢ ≤ lᵢₖ, and hotel returns meet the deadline.
- **C2 Ordering:** Five specified POI pairs occur in order, across or within days.
- **C3 Leg limit:** Every leg satisfies tᵢⱼ ≤ Δ, where Δ is the planted plan's longest leg plus eight minutes.
- **C4 Rest:** Each day with at least two POIs includes one rest block between consecutive visits, lasting at least ρ_min, set to 0.6 times the longest rest permitted by the planted plan.

The problem is NP-hard because it includes the travelling salesman problem: the planner must find an order for visiting every POI and returning to the hotel within a time limit. For 45 POIs, there are 45! ≈ 1.2 × 10⁵⁶ possible visiting orders. Multi-day planning adds the choice of which day to visit each POI, while opening hours and other rules further restrict valid routes.

**Success criteria.** Under an 800 s limit, we compare the CSP and plain and safeguarded LLM on valid answers, failures returned without warning, runtime and safeguard cost. An independent checker assesses plans from both solutions against the same rules.

### 1.3 Literature Review

**Optimisation.** Itinerary planning is studied as the Tourist Trip Design Problem [3], usually as orienteering with time windows, where places may be skipped. Requiring every place to be visited gives the TSP with time windows.

**LLM planners.** GPT-4 passed 0.6% of TravelPlanner [14], and NATURAL PLAN accuracy fell as trips lengthened [15]. Reasoning models do better but give no guarantees [1].

**Safeguards.** Checker feedback raised TravelPlanner results from 4.4% to 20.6% [5], but self-critique cut graph-colouring accuracy from 16% to 2% [12]. Whole-plan self-review can miss errors and damage correct plans [6,12]. Checks can instead be narrowed: Chain-of-Verification answers short verification questions separately from the draft and reduces hallucination [16]. Models can partly judge whether their own answers are correct [17], and abstention lets them withhold answers they cannot support [18]. Self-refinement [19] and written intermediate steps [20] are common alternatives.

**Gap.** Prior work mostly measures validity on single-trip benchmarks. It rarely compares an LLM with an exact solver on runtime or reports safeguard cost. We ask whether an LLM, with and without safeguards that never use the checker, finds valid N-day itineraries faster than an exact CSP solver, and how this depends on slack, map type and constraint class.

---

## 2 Methodology and Implementation

Solutions A (CSP) and B (LLM) receive the same instance and rules but exchange no outputs. The LLM cannot execute code or access a solver or checker (Appendix H).

**Test Instances.** We use 72 solvable instances: three layouts (uniform, clustered, corner hotel), six sizes (45 to 56 POIs, 5 to 7 days) and four constraint classes; hidden planted plans ensure feasibility [7]. Slack was tuned using an earlier CSP, introducing selection bias and confounding between size and slack. 9 unsolvable instances, one per layout of 3 difficulty levels, shorten opening windows until CP-SAT [4] proves no plan exists; CP-SAT supported only dataset construction and validation (Appendix A).

**Checking and Evaluation.** Independent offline checkers validate CSP visiting orders and LLM timetables against the same rules without feedback. Each configuration runs once per case. Outcomes are valid, invalid, abstained, false infeasible, false plan or timeout; answers exceeding 800 seconds are timeouts, including retrospectively classified LLM overruns. Withheld answers never count as solved. We measure validity, runtime and safeguard overhead; single runs and dataset selection limit generalisation (Appendix A.11).

---

## 3 Solution A: A CSP Solver using Backtracking Algorithm

### 3.1 Design Principle

Solution A uses backtracking search with variable ordering, value ordering and inference to find a feasible itinerary. This formulation will always be correct, and will return "no solution" after exhausting the whole search space (Appendix B.1).

### 3.2 Problem Formulation

A trip of n POIs over N days is one sequence of n + N - 1 positions (Appendix B.2).

- **Variables:** X = {x<sub>1</sub>, x<sub>2</sub>, …, x<sub>n+D-1</sub>}
- **Domains:** dom(X<sub>i</sub>) = {POI<sub>1</sub>, POI<sub>2</sub>, …, POI<sub>n</sub>, END token}, where the END token marks the end of a day.
- **Constraints:** 2 global constraints only, each has the whole sequence as its scope (Appendix B.3).

**Objective.** Order all n POIs with N - 1 END tokens so each daily route satisfies the active constraints, without waiting for POIs to open (Appendix B.4).

### 3.3 Search

We use the course's backtracking algorithm with node consistency, plus four heuristics: (1) static left-to-right variable order, since visit times depend on preceding visits; (2) earliest-start-first value order, to preserve time for later visits (Appendix B.5); (3) forward checking, which removes assigned POIs from later domains; and (4) a POI feasibility check, which prunes branches where an unvisited POI cannot fit on any remaining day (Appendix B.6).

---

## 4 Solution B: An LLM Planner with Self-Contained Safeguards

### 4.1 Design Principle

The LLM generates complete itineraries. Safeguards inspect only the instance and model outputs, without external verification.

### 4.2 Model, Input and Output

Claude Sonnet 5.5 runs at low reasoning effort through sequential API calls. At maximum effort a single call was still reasoning after 10 minutes, where low effort answered in 25 s, and DeepSeek Flash wrote 4 to 7 times more tokens and falsely declared a case infeasible (Appendix I). Prompt `v6` supplies scheduling rules, labelled travel rows, opening windows, latest starts and a worked example. Category-encoding identifiers are removed. API-enforced JSON contains a timetable or infeasibility claim (Appendix D).

### 4.3 Workflow

Generation is followed by three safeguards, each allowed one corrective call:

- **S1 Evidence-gated infeasibility:** Claims without both a proven flag and a permitted proof type trigger one retry requesting an itinerary, so a "no plan" answer stands only on the model's own evidence [17,18].
- **S5 Factored duration check:** The model compares required durations with scheduled end minus start; mismatches trigger one repair.
- **S6 Temporal consistency check:** The model derives starts from scheduled ends and required durations, then checks scheduled starts and opening windows; flags trigger one full-plan repair.

S5 and S6 follow Chain-of-Verification [16]: they split checking into short questions per visit rather than reviewing the whole plan. The normal path uses three calls, with at most six. Code assembles prompts and routes model flags without comparing times or durations. Unparseable checks and non-plan repairs retain the previous plan. Alternatives S2 to S4 were evaluated and rejected (Section 6; Appendix G).

### 4.4 Evaluation Protocol

The plain LLM and safeguarded configurations follow Section 2's evaluation protocol. Saved plans are scored before and after each safeguard to distinguish corrections and regressions from generation variability. This within-run analysis covers 334 safeguard steps across 12 runs. For the S6 development replay, case selection and source-plan hashes were recorded before API calls to prevent outcome-based selection.

---

## 5 Trade-off Analysis

The expected trade-off, a fast LLM against a slow but correct solver, appeared in only 7 of 72 solvable cases and none of the 9 impossible cases. On the other 65, Solution A answered validly and first, leading at every limit up to 800 s (Table F10).

**Correctness and Visibility of Failure.** On 72 solvable cases, the CSP returned 69 valid plans and three visible timeouts; the LLM returned 65 valid plans, three invalid plans without warning, and four timeouts. Each solved the cases the other missed (Table F8). On nine impossible cases, the CSP reported infeasibility within 800 seconds, while the LLM returned one infeasibility claim it marked proven, six timeouts, and two incomplete plans that silently omitted POIs. S5 and S6 missed those omissions, and S1 retries discarded two correct but unproven claims (Table F9).

**Speed.** Median runtimes were 2.66 seconds for the CSP solution and 190.4 seconds for the LLM Solution, which took a median of 111 times longer on 62 jointly solved cases. The LLM was first only where search passed 200 s or timed out (Table F8b). The CSP pays for its guarantee on no-plan cases: its median rose 158-fold to 420 s against the LLM's 4.8-fold to 906 s, though it stayed first on all 9.

**What Drives Each Solution's Time.** LLM latency closely followed output tokens (Pearson r = 0.997; Fig. E6). CSP search improvements reduced the clustered median from 211 s under parallel load to 0.83 s (A.7). Size and slack showed weaker associations, but dataset selection and their confounding prevent causal conclusions.

**Predictability.** Both methods exhibited long runtime tails. The LLM Solution validity also varied: the same prompt produced 21 and 20 valid plans on the same 24 cases (Base runs 1 and 2, Fig. E3). The longer generation did not ensure correctness.

**Cost of Correctness Inside the LLM Solution.** Safeguards consumed 11.5% of model-call time. The LLM Solution used 5.5 million tokens, about $33 at list prices. Spending did not track validity: S1 alone matched the final stack's 23 valid plans on clustered cases, while the most expensive configuration returned 19.

---

## 6 Responsible AI and Safeguards

Plausible but invalid itineraries can cause travellers to miss visits, while false infeasibility claims may lead them to abandon achievable plans. These risks relate to confabulation and human-AI configuration in NIST AI 600-1 [9]. Across the wider experiments, 33 of 288 initial answers were invalid or otherwise unsuccessful, demonstrating that structured output alone does not establish reliability.

In the final 72-case run, 61 initial answers were valid. S1 recovered one unproven infeasibility claim, while S5 and S6 each repaired two plans, producing 66 valid answers before applying the runtime limit. No initially valid plan was damaged. Across the wider safeguard experiments, S5 detected three of four duration errors within its scope, and S6 detected all three window errors within its scope. Each also raised one false alarm, although the affected plans remained valid.

Rejected safeguards illustrate the risks of self-review. Whole-plan review (S2), in the style of Self-Refine [19], repaired five invalid plans but changed nine valid plans into invalid ones. Rechecking with abstention (S3) [18] withheld six invalid answers and one valid answer. Explicit calculations (S4), a scratchpad [20], increased output tokens without reducing arithmetic errors (Appendix G).

The no-plan cases reveal a safeguard trade-off. S1 reduced false infeasibility claims from 12 of 20 to zero on earlier solvable cases (Appendix I), but on nine impossible cases its retries fixed nothing, discarded two correct but unproven claims, and consumed 23.4% of run time. S5 and S6 missed two plans that omitted POIs because they checked only visits included in the plans.

Targeted checks therefore reduced specific failures but did not certify correctness. One S6 repair corrected an opening-time violation while introducing two closing-time violations. The silent errors reported in Section 5 show that model-generated checks and proof labels remain fallible. These safeguards support risk reduction; they do not justify presenting an itinerary as independently verified.

---

## 7 Conclusions and Limitations

On this benchmark the CSP solver was faster and more reliable: it answered validly and first on 65 of 72 solvable cases, reported all 9 impossible cases as infeasible, and its only failures were visible timeouts. The LLM led only where the search stalled, and five of its answers were wrong without warning. Its real advantage is convenience: it takes a request in plain language, whereas a solver must be built for each problem by someone who can encode the constraints. Targeted safeguards caught some errors, broad self-review introduced new ones, and none could certify a plan. LLM itineraries should therefore be presented as drafts to be verified, as half of travellers already do [10]. Results are limited by single runs, instances selected on an earlier solver, and synthetic maps; future work should test real POI data and a controlled sweep of window slack W on fixed instances.

---

## References

1. Corrêa, A.B., Pereira, A.G., Seipp, J.: The 2025 planning performance of frontier large language models. arXiv:2511.09378 (2025). https://doi.org/10.48550/arXiv.2511.09378
2. Croes, G.A.: A method for solving traveling-salesman problems. Operations Research 6(6), 791-812 (1958). https://doi.org/10.1287/opre.6.6.791
3. Gavalas, D., Konstantopoulos, C., Mastakas, K., Pantziou, G.: A survey on algorithmic approaches for solving tourist trip design problems. Journal of Heuristics 20, 291-328 (2014). https://doi.org/10.1007/s10732-014-9242-5
4. Google: OR-Tools, release v9.15 (2026). https://github.com/google/or-tools/releases/tag/v9.15. Accessed 5 Nov 2026
5. Gundawar, A., Verma, M., Guan, L., Valmeekam, K., Bhambri, S., Kambhampati, S.: Robust planning with LLM-Modulo framework: case study in travel planning. arXiv:2405.20625 (2024). https://doi.org/10.48550/arXiv.2405.20625
6. Huang, J., Chen, X., Mishra, S., et al.: Large language models cannot self-correct reasoning yet. In: International Conference on Learning Representations (2024). https://openreview.net/forum?id=IkmD3fKBPQ
7. Krzakala, F., Zdeborová, L.: Hiding quiet solutions in random constraint satisfaction problems. Physical Review Letters 102, 238701 (2009). https://doi.org/10.1103/PhysRevLett.102.238701
8. Mindtrip, Sabre, Sojern, MMGY Travel Intelligence: AI readiness report: closing the gap between traveler and industry adoption of AI (2026). https://go.mindtrip.ai/ai-readiness-report. Accessed 5 Nov 2026
9. National Institute of Standards and Technology: Artificial intelligence risk management framework: generative artificial intelligence profile. NIST AI 600-1 (2024). https://doi.org/10.6028/NIST.AI.600-1
10. Phocuswright: The AI surge: travel's fastest behavioral shift in a decade (March 2026). https://www.phocuswright.com/Travel-Research/Consumer-Trends/The-AI-Surge-Travels-Fastest-Behavioral-Shift-in-a-Decade. Accessed 5 Nov 2026
11. Solomon, M.M.: Algorithms for the vehicle routing and scheduling problems with time window constraints. Operations Research 35(2), 254-265 (1987). https://doi.org/10.1287/opre.35.2.254
12. Stechly, K., Valmeekam, K., Kambhampati, S.: On the self-verification limitations of large language models on reasoning and planning tasks. In: International Conference on Learning Representations (2025). https://arxiv.org/abs/2402.08115
13. Uchoa, E., Pecin, D., Pessoa, A., Poggi, M., Vidal, T., Subramanian, A.: New benchmark instances for the Capacitated Vehicle Routing Problem. European Journal of Operational Research 257(3), 845-858 (2017). https://doi.org/10.1016/j.ejor.2016.08.012
14. Xie, J., Zhang, K., Chen, J., et al.: TravelPlanner: a benchmark for real-world planning with language agents. In: Proceedings of the 41st International Conference on Machine Learning. Proceedings of Machine Learning Research, vol. 235, pp. 54590-54613. PMLR (2024). https://proceedings.mlr.press/v235/xie24j.html
15. Zheng, H.S., Mishra, S., Zhang, H., et al.: NATURAL PLAN: benchmarking LLMs on natural language planning. arXiv:2406.04520 (2024). https://doi.org/10.48550/arXiv.2406.04520
16. Dhuliawala, S., Komeili, M., Xu, J., et al.: Chain-of-Verification reduces hallucination in large language models. In: Findings of the Association for Computational Linguistics: ACL 2024, pp. 3563-3578. Association for Computational Linguistics (2024). https://doi.org/10.18653/v1/2024.findings-acl.212
17. Kadavath, S., Conerly, T., Askell, A., et al.: Language models (mostly) know what they know. arXiv:2207.05221 (2022). https://doi.org/10.48550/arXiv.2207.05221
18. Wen, B., Yao, J., Feng, S., et al.: Know your limits: a survey of abstention in large language models. Transactions of the Association for Computational Linguistics 13, 529-556 (2025). https://doi.org/10.1162/tacl_a_00754
19. Madaan, A., Tandon, N., Gupta, P., et al.: Self-Refine: iterative refinement with self-feedback. In: Advances in Neural Information Processing Systems, vol. 36 (2023). https://arxiv.org/abs/2303.17651
20. Nye, M., Andreassen, A.J., Gur-Ari, G., et al.: Show your work: scratchpads for intermediate computation with language models. arXiv:2112.00114 (2021). https://doi.org/10.48550/arXiv.2112.00114

---

## Appendix A. Instance Generation

### A.1 Design Goals

The test set has to do three things: make every solvable case provably solvable without trusting either solution, make the constraints restrictive enough that most candidate plans violate them (if almost any plan is valid, a case cannot tell a good solver from a poor one), and make the cases hard enough for Solution A that run time differences can be measured. The first is met by construction: every case is built around a planted plan, and every constraint value is derived from that plan, so solvability never depends on a solver [7]. The second and third come from per-POI opening windows whose width was tuned against Solution A's run time (A.5), which is also the set's main limitation (A.10).

### A.2 Maps

Each map places the hotel and n POIs on a 40 × 40 grid. Each visit lasts 30 or 60 minutes, drawn at random (49.9% are 60 minutes across the 72 cases). POI ids are shuffled and names are neutral (POI 17), so neither solution can read the neighbourhood or the window from a label.

| Map Type | Hotel | POIs | Based on |
|---|---|---|---|
| Uniform | Centre (20,20) | uniform at random | Control |
| Clustered | Centre (20,20) | 5 neighbourhoods, Gaussian (sd 2.5) around centres at least 12 apart | Solomon C [11] |
| Corner | Corner (0,0) | uniform at random | Uchoa eccentric depot [13] |

Travel t_ij = max(3, round(dist(i, j))) minutes, so it is symmetric. Sizes 48, 54 and 56 do not divide by 5, so clustered neighbourhoods differ by at most 1 POI.

### A.3 Planted Plan and Opening Hours

1. Sort the POIs by angle around the hotel (on clustered maps, by neighbourhood angle first, cutting at a neighbourhood boundary) and cut the circle into one arc per day.
2. Order each day with 2-opt [2].
3. Repeat from 4 starting angles (POOL = 4) to get 4 candidate plans. Plant the one whose emptiest day is fullest; it must fill at least 85% of the day span (BALANCE = 0.85), or the map is redrawn. So no day is nearly empty.
4. Each POI is open on every day a candidate plan visits it, and on each other day with probability 0.25 (P_OPEN); otherwise closed. Across the 72 cases, 43.8% of POI-days are open.
5. Each open window is duration + W minutes. On the planted day it is placed at a random offset around the planted visit (days start at 09:00, no waiting), so that visit stays valid. On other open days it is placed at a random position inside the day span. The two random numbers per POI-day are drawn once per map, so windows nest as W grows and the planted plan stays valid for every W.
6. The checker must accept the planted plan for every class, or the case is not saved.

### A.4 Constraint Classes

Each class adds at most one constraint to the base rules, with its value taken from the planted plan. Classes are not cumulative. The +8 min margin and the 0.6 factor leave the planted plan valid with slack, so a class tests the rule without making the planted plan the only answer.

| Class | JSON field | Range | Rules |
|---|---|---|---|
| a | - | - | Base rules only |
| b | `ordering` | - | 5 pairs kept by the planted plan; 1 is broken by another candidate plan, so it rules plans out |
| c | `max_leg_travel` | 20-51 mins | planted plan's longest leg + 8 |
| d | `min_rest` | 16-61 mins | 0.6 × the longest rest the planted plan can take on every day |

### A.5 Opening Windows and Selection of W

With one window shared by all POIs, Solution A solved these sizes in 0.3 to 2 s, too fast to compare anything. Each POI therefore gets its own window (A.3, step 5).

Run time does not change smoothly with W (one 6x8 map took over 1,200 s at W = 62, 6 s at 65 and 64 s at 82), so W was chosen by search. For each map type and size, up to 4 maps were generated and W was binary searched on class a's run time with the selection solver (1 core per solve, about 10 solves at once, limit 1,200 s) toward a target rising with size, with a 60 s floor. The kept map and W were those whose time fit a rising curve; picks came from every probe, not only where each search stopped, because time is not monotone in W. Classes b, c and d were then searched again on the same map, and a smoothing pass re-picked cells so each step was 1.1 to 2 × the last. The final W ranges from 56 to 223 min (Table A3).

Cases were selected using the run time of an earlier version of Solution A on a single machine, which has three consequences. First, the increase in solve time across sizes is a product of this selection; it does not show that the problem becomes harder with size or with any particular constraint. Second, because W was tuned separately for each class, classes at the same size differ in window width as well as in their added constraint; each class should therefore be compared across sizes rather than against other classes at the same size. Third, W was tuned per size and increases with it (Spearman ρ = +0.70 against total POIs on clustered maps), so the effects of slack and size cannot be fully separated.

### A.6 Case List and Window Slack

**Table A1. Case numbers.** Within each size, the four cases are classes a, b, c, d.

| Cases | Map Type |
|---|---|
| `case_001` to `case_024` | clustered |
| `case_025` to `case_048` | corner |
| `case_049` to `case_072` | uniform |

**Table A1 (cont.). Size and case offset.**

| Size (days x POIs per day) | 5x9 | 6x8 | 5x10 | 6x9 | 5x11 | 7x8 |
|---|---:|---:|---:|---:|---:|---:|
| POIs | 45 | 48 | 50 | 54 | 55 | 56 |
| Cases (offset within map type) | 1-4 | 5-8 | 9-12 | 13-16 | 17-20 | 21-24 |

**Table A2. Instance statistics, all 72 cases.**

| | Value |
|---|---|
| Days / POIs | 5 to 7 / 45 to 56 |
| Visits of 60 min | 49.9% (rest 30 min) |
| POI-days open | 43.8% |
| Ordering pairs (class b) | 5 |
| `max_leg_travel` (class c) | 20-51 min |
| `min_rest` (class d) | 16-61 min |
| Window slack W | 56-223 min |

**Table A3. W (minutes)**, given as classes a / b / c / d (`docs/timing/median3/<type>/widths.json`).

| Size | Clustered | Corner | Uniform |
|---|---|---|---|
| 5x9 | 56 / 61 / 61 / 59 | 121 / 92 / 75 / 175 | 128 / 132 / 130 / 130 |
| 6x8 | 82 / 102 / 106 / 109 | 108 / 107 / 101 / 121 | 135 / 135 / 131 / 160 |
| 5x10 | 108 / 88 / 108 / 132 | 135 / 118 / 135 / 161 | 114 / 122 / 111 / 177 |
| 6x9 | 78 / 105 / 72 / 112 | 95 / 69 / 67 / 102 | 121 / 130 / 187 / 163 |
| 5x11 | 187 / 187 / 184 / 162 | 161 / 162 / 156 / 164 | 183 / 183 / 223 / 212 |
| 7x8 | 108 / 108 / 124 / 120 | 82 / 78 / 69 / 141 | 108 / 108 / 138 / 141 |

### A.7 Selection Timings and the Improved Solver

**Table A4. Selection solver, median of 3 runs (s)**, classes a / b / c / d (`docs/timing/median3/<type>/medians.csv`).

| Size | Clustered | Corner | Uniform |
|---|---|---|---|
| 5x9 | 110.8 / 65.9 / 50.6 / 73.9 | 64.2 / 74.4 / 97.9 / 57.0 | 73.1 / 97.5 / 120.8 / 61.9 |
| 6x8 | 176.7 / 138.7 / 160.9 / 107.9 | 126.8 / 121.3 / 107.7 / 132.1 | 114.0 / 130.3 / 107.3 / 76.8 |
| 5x10 | 187.8 / 186.4 / 177.7 / 171.6 | 171.5 / 145.1 / 170.6 / 256.0 | 147.5 / 67.0 / 187.4 / 177.4 |
| 6x9 | 234.5 / 257.5 / 242.1 / 237.4 | 224.6 / 283.3 / 206.1 / 377.2 | 191.6 / 45.5 / 200.7 / 129.1 |
| 5x11 | 294.4 / 519.6 / 241.7 / 670.4 | 424.5 / 173.0 / 155.1 / 470.4 | 431.6 / 268.4 / 190.5 / 189.6 |
| 7x8 | 632.1 / 650.1 / 456.0 / 872.8 | 519.5 / 572.8 / 468.4 / 591.1 | 409.9 / 312.6 / 578.5 / 277.1 |

The improved Solution A that the paper evaluates is much faster on the same cases (median 2.66 s; on clustered 0.83 s against 211.1 s for the selection solver; Sect. 5) and its time follows size only weakly (Spearman +0.27). So the set is not tuned to the solver being reported: it was tuned to its predecessor, and is now a mixed set in which 31 cases solve in under 1 s and 3 do not finish in 800 s.

### A.8 Earlier Case Sets

The final set is the third. The two before it are archived and are context only:

| Set | Cases | Size | Construction | Reason replaced |
|---|---|---|---|---|
| v0 | 69 solvable | 5 days, 40 POIs | Mostly one shared window per case; on the 20 hard cases CP-SAT (1 worker) found no plan within 600 s | Constraints were combined within each case, and the task was posed as optimisation rather than feasibility, so it did not match the question studied here |
| v1 | 112 solvable | 4 types x 7 sizes, 10-11 days 80-130 POIs | Shared windows, classes as now, map rule m1 then m2, no hand tuning | Plans of 10 to 11 days made LLM generation too costly for repeated runs of each safeguard configuration |

### A.9 Instance Checks

Every solvable case is checked by the project checker to accept its planted plan before it is saved. To build and check the test set we also used an independent off-the-shelf solver, OR-Tools CP-SAT [4]; it is never called by Solution A or Solution B. CP-SAT (8 workers, 1,200 s, seed 0) found a valid plan for 71 of the 72 cases and timed out on `case_068`, whose planted plan proves it solvable. It proved all 9 no-plan cases infeasible (A.12).

### A.10 Limitations

- **Selection bias:** The set was chosen for being slow for one solver on one machine. It is a stress test of the regime where that solver struggles, not a random sample of trip-planning problems, and it should not be used to claim how either solution scales.
- **Synthetic structure:** Maps are random points with Euclidean travel, windows are random intervals of one width per case, and every visit is 30 or 60 minutes. Real POIs have correlated hours (museums close together), traffic-dependent and asymmetric travel, and varied durations.
- **Load-dependent timing:** Selection times depend on how many solves ran at once: the same instance took up to 2.4 × longer at 15 parallel solves than at 10. The 3-run medians were all taken at about 10.

### A.11 Evaluation Protocol

- **Time limit:** 800 s per case for both solutions. Solution A was run once per case through `verify.py`; its results come from three `verify.py` logs and a rerun of the four cases that hit the script's 180 s limit.
- **Outcomes:** Valid: the checker accepts the plan. Invalid: a plan the checker rejects. Abstained: the solution withholds an answer. False infeasible: a "no plan" claim on a solvable case. False plan: a plan returned on a no-plan case. Timeout: no answer within 800 s. A withheld answer is never counted as solved.
- **Single runs:** Each case was run once per configuration, because the budget went to the breadth of safeguards rather than repeats.

### A.12 No-plan Cases

All 72 main cases are solvable, so on them any infeasibility claim is wrong. To test the opposite error, a plan returned when none exists, we built 9 cases with no valid plan: one per map type and difficulty level (Table A5).

Each case starts from a solvable class a case of the same generator and moves every window's close s minutes earlier (0 ≤ s ≤ W, so no window becomes shorter than its visit). This only removes plans, so s can be searched: CP-SAT [4], used only to build and check the test set (A.9), found the smallest s it could prove infeasible, then Solution A was timed on s and a few values above it.

Difficulty is how long Solution A takes to finish its search and report that no plan exists: easy 60 to 120 s, medium 200 to 300 s, hard 300 to 800 s (median of 3 runs; a run that hits the time limit never counts). Every case met its band, every run ended with no plan, and CP-SAT proved all 9 infeasible. Answer keys are `{"solvable": false, "infeasibility_type": "tight_windows"}`.

The archived first set had 16 impossible cases. Each was 1 to 3 days long and planted one named conflict, such as an ordering cycle. The new cases have no such conflict, and the project's infeasibility prover (`verify.py`) finds no reason on any of the 9. A solver can only show them impossible by searching, so they test false feasibility as well as speed.

Two caveats. First, the bands measure Solution A's search effort on these instances, not an intrinsic hardness of the problem; CP-SAT only checks the labels and is not a competitor. Second, the bands were set with an interim version of Solution A, neither the selection solver nor the reported solver (A.5): the solver of the time, patched in memory to add the day count to its dead-end key, which fixed false "no plan" answers on 7 of 467 small solvable cases. The reported solver has the day in its key by design, but the bands were not re-measured on it.

**Table A5. No-plan cases: Solution A (interim version) time to prove infeasibility, 3 runs.**

| Impossible Case | Layout | Level | Instance (size, W, s) | Runs (s) | Median (s) |
|---|---|---|---|---|---:|
| 001 | clustered | easy | 5x10, W60, s17 | 76.3, 77.5, 77.1 | 77.1 |
| 002 | clustered | medium | 6x8, W60, s22 | 259.9, 250.4, 256.4 | 256.4 |
| 003 | clustered | hard | 5x9, W100, s51 | 485.6, 442.4, 457.7 | 457.7 |
| 004 | corner | easy | 5x9, W100, s29 | 114.3, 116.6, 113.9 | 114.3 |
| 005 | corner | medium | 5x10, W120, s53 | 242.2, 242.0, 238.1 | 242.0 |
| 006 | corner | hard | 6x8, W80, s29 | 516.1, 521.0, 509.3 | 516.1 |
| 007 | uniform | easy | 6x8, W80, s30 | 96.1, 96.6, 97.3 | 96.6 |
| 008 | uniform | medium | 5x9, W100, s46 | 282.7, 279.9, 283.7 | 282.7 |
| 009 | uniform | hard | 5x9, W80, s34 | 538.6, 506.2, 586.6 | 538.6 |

---

## Appendix B. CSP Details and Backtracking Algorithm

### B.1 Proof of Correctness for Implemented Backtracking Algorithm

The proof rests on two invariants that hold at every step of the search.

**Invariant 1: Every partial plan breaks no constraint.** A value is added only if it passes the consistency check. The full plan is generated as the output when all variables are assigned and hence must fulfil every constraint, meaning every returned plan must be valid.

**Invariant 2: Every discarded partial plan has no valid completion.** A broken constraint stays broken as the plan grows; branches are only skipped if one assigned value breaks at least one constraint.

Based on the above 2 invariants, since the domains are finite, the search will eventually terminate. Therefore, the CSP solver will either return a valid solution when all variables are assigned, or return "No Solution" when it exhausts the whole search space.

### B.2 Sequence Encoding Example

Suppose we have five POIs over three days. We need two END tokens (one between each pair of days), so the sequence has 5 + 2 = 7 positions.

Example possible solution:

| Position | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|
| Value | P1 | P2 | END | P3 | END | P4 | P5 |

Day 1: hotel → P1 → P2 → hotel, Day 2: hotel → P3 → hotel, Day 3: hotel → P4 → P5 → hotel

Note: hotel at the start and end is implied.

### B.3 Base Constraints

Base constraints are coded into Solution A and applied to all test cases.

| Constraint | Rule |
|---|---|
| all_different | Each POI should be visited exactly once |
| timing | User can only visit POI when the POI's window is open |

### B.4 Additional Constraints

Additional constraints will be turned on in each class of 18 cases, as specified in Appendix A.4.

### B.5 Value Order

Suppose Day 1 is in progress, and the last visit P2 can end at 10:00 earliest. Then the candidates for the next position and their corresponding status are:

| Value | Travel from P2 | Opens | Earliest start |
|---|---|---|---|
| P4 | 10 min | 09:00 | 10:10 |
| P7 | 5 min | 10:30 | 10:30 |
| P9 | 20 min | 09:30 | 10:20 |
| P11 | | closed today | last |
| END | | | last |

Values are tried in the order P4, P9, P7, P11, END. P7 is nearest but cannot start until it opens. P11 is closed today, so it fails at once, and ending the day now would waste the time left, so both go last. The order only decides what is tried first; each value is still checked against the constraints.

### B.6 Inference

| Step | What it does | Why it speeds up search |
|---|---|---|
| Forward Checking | Removes assigned POI from every later position, tests each value of the next position against the constraints. | Each assignment removes one value from later domains. If the next domain becomes empty, the search backtracks before descending into it. |
| POI Feasibility Check | Each unvisited POI must fit today or be open on a later day | A POI with no valid placement is detected immediately, without first trying every arrangement of the POIs in between. |
| POI Feasibility Check | For every set of remaining days, POIs that can only go on those days must fit in the time those days offer | Detects when POIs collectively exceed a day's capacity, even if each fits individually, and prunes the branch before reaching that day. |
| POI Feasibility Check | POIs that can never share a day are grouped before search, a group with more unvisited members than days left fails (by pigeonhole principle) | Detects pairwise conflicts between POIs that time checks miss. The groups are computed once, making each check efficient. |

### B.7 Other Optimisations

**Failure Caching.** When every continuation of a partial plan fails, the search records its state: the day, the visited POIs, the current place, whether today has one visit, and whether rest was taken, plus the range of times its last visit can end. A later partial plan with the same state and an end range inside a recorded one is skipped. The rest of the search depends only on this state, not on the order of earlier visits, so no valid plan is lost. This speeds up the search since partial plans that visit the same POIs in a different order reach the same state. Each remaining sub-problem is therefore searched once, not once per visiting order.

---

## Appendix C. Safeguard Labels

The paper numbers safeguards in pipeline order. The code, configs, saved results and `STATUS_v2.md` keep the labels from development:

| Paper | Development label | Safeguard | Config that adds it in the repo | Status |
|---|---|---|---|---|
| S1 | S1 + S2 | Proof rule and unproven-claim retry | `schema_proof`, prompt `v6` | Kept |
| S2 | S4 | Whole-plan self review | `schema_proof_verify` | Rejected |
| S3 | S7 | Recheck of flagged plans, abstain if still flagged | `schema_proof_verify_recheck` | Rejected |
| S4 | S8 | Worked times written in the answer | prompt `v11` | Rejected |
| S5 | S9 | Factored duration check and one fix | `schema_proof_durations` | Kept |
| S6 | S10 | Temporal consistency check and one repair | `schema_proof_durations_temporal` | Kept |

Development labels S3, S5 and S6 (a pre-answer audit, a pruned travel table and a duration field) were tested only on earlier case sets and are not part of this paper; they are recorded in `docs/STATUS_v0.md`.

**Final stack:** Base + S1 + S5 + S6, config `schema_proof_durations_temporal`, prompt `v6`, `claude-sonnet-5-5`, low effort, Claude API.

---

## Appendix D. Prompt Excerpts

The rules as the model sees them (prompt `v6`, abridged):

> 3. No waiting: arrival time = departure time of the previous stop + travel minutes. The visit starts exactly on arrival, and arrival must be at or after the POI's open time.
> 4. A visit lasts exactly the POI's duration and must end at or before its close time.
> 5. No lingering: leave each POI as soon as the visit ends. The only flexible pauses on a day are the hotel departure time and, when min_rest is set, one rest block.

The S1 proof rule (excerpt):

> Answer "infeasible" only with a proof, and name its kind in proof_kind: always_closed, window_too_short, window_clash, ordering_cycle, ordering_vs_hours, capacity_bound [...] Words like "about", "roughly" or "looks too tight" mean it is an estimate, not a proof. Set proven to be true only if every step of the reason can be checked against the instance. An estimate or a failed search is not proof.

The S5 check asks, for each visit listed in POI order: copy the listed duration, write end minus start, then mark whether they match. The S6 check asks, for each visit: copy the duration and that day's open and close, compute `implied_start = end - listed_duration`, then judge `duration_matches` and `window_matches`. The full prompt text is in `llm_solution/prompts.py` (`duration_check_prompt`, `temporal_check_prompt`).

---

## Appendix E. Figures

All figures are in `docs/figures/paper/` as PNG and PDF.

![Fig. E1](figures/paper/fig_pipeline.png)

**Fig. E1.** Solution B's final workflow. The checker scores saved answers offline and is never called inside the workflow.

![Fig. E2](figures/paper/fig_safeguard_ledger.png)

**Fig. E2.** Within-run effect of each safeguard, pooled over all v2 runs. Each step scores the same plan before and after the safeguard.

![Fig. E3](figures/paper/fig_configs.png)

**Fig. E3.** Valid answers against total model-call time for every configuration run on the 24 clustered cases, one run each.

![Fig. E4](figures/paper/fig_final_times.png)

**Fig. E4.** Final stack: workflow time for each of the 72 cases, by graph type. Hollow markers are invalid answers; crosses are generations cut off at the token ceiling.

![Fig. E5](figures/paper/fig_tokens_slack_size.png)

**Fig. E5.** Planning output tokens against window slack W and against total POIs, final stack, truncated calls excluded.

![Fig. E6](figures/paper/fig_latency_tokens.png)

**Fig. E6.** Planning call time against planning output tokens: 7.33 s per 1k tokens, r = 0.997.

![Fig. E7](figures/paper/fig_llm_vs_csp.png)

**Fig. E7.** Per-case time of Solution B (final stack) against Solution A, log scales. Below the diagonal Solution B answered first; arrows mark Solution A's timeouts at 800 s; hollow markers are invalid LLM answers.

---

## Appendix F. Results Tables

**Table F1. Solution A by graph type.**

| Metric | Clustered | Corner | Uniform | All 72 |
|---|---:|---:|---:|---:|
| Valid within the 800 s limit | 24 | 24 | 21 | 69 |
| Timeouts at 800 s | 0 | 0 | 3 | 3 |
| Invalid plans | 0 | 0 | 0 | 0 |
| Median time per case | 0.83 s | 9.99 s | 1.52 s | 2.66 s |
| Fastest / slowest valid answer | 0.28 / 334.3 s | 0.23 / 443.5 s | 0.18 / 268.5 s | 0.18 / 443.5 s |
| Cases under 1 s / 10 s / over 60 s | 13 / 14 / 4 | 7 / 12 / 9 | 11 / 17 / 6 | 31 / 43 / 19 |
| Total time, timeouts at 800 s | 878 s | 2,548 s | 2,915 s | 6,342 s |
| Time per valid answer | 37 s | 106 s | 139 s | 92 s |

**Table F2. Solution A time per case (s)**, classes a / b / c / d (`docs/timing/csp_v2.csv`).

| Size | Clustered | Corner | Uniform |
|---|---|---|---|
| 5x9 | 32.0 / 0.78 / 12.0 / 12.9 | 0.23 / 2.80 / 0.37 / 0.24 | 0.18 / 0.23 / 114.9 / 2.00 |
| 6x8 | 0.28 / 0.32 / 0.28 / 0.84 | 0.90 / 2.01 / 44.2 / 0.35 | 0.26 / timeout / timeout / 0.21 |
| 5x10 | 73.3 / 2.81 / 334.3 / 0.61 | 93.3 / 4.64 / 91.6 / 0.40 | 0.96 / 0.49 / 268.5 / 80.0 |
| 6x9 | 0.81 / 0.51 / 28.7 / 0.46 | 336.6 / 443.5 / 275.0 / 335.8 | 0.20 / 0.31 / 0.23 / 0.29 |
| 5x11 | 0.36 / 0.41 / 0.48 / 0.61 | 12.4 / 0.88 / 7.62 / 42.0 | 3.13 / 4.19 / timeout / 0.26 |
| 7x8 | 30.7 / 20.1 / 112.1 / 212.5 | 321.3 / 210.6 / 318.8 / 2.51 | 9.38 / 2.35 / 1.03 / 26.2 |

**Table F3. Every v2 run** (one run per case; from `docs/timing/llm/runs_v2.csv`), with paper labels, presented in two tables: the first reports validity outcomes, and the second reports timing and token usage.

| Run | Cases | Valid | Invalid | Withheld | False infeasible |
|---|---|---:|---:|---:|---:|
| Base | clustered | 20 | 4 | 0 | 0 |
| S1 | clustered | 23 | 1 | 0 | 0 |
| S1 + S2 | clustered | 22 | 2 | 0 | 0 |
| S1 + S2 + S3 | clustered | 22 | 1 | 1 | 0 |
| S1 + S2 + S3 + S4 | clustered | 23 | 1 | 0 | 0 |
| S1 + S2 + S3 + S5 | clustered | 18 | 0 | 6 | 0 |
| S1 + S2 + S5 | clustered | 19 | 4 | 0 | 1 |
| S1 + S5 | clustered | 21 | 3 | 0 | 0 |
| **Final (S1 + S5 + S6)** | clustered | 23 | 1 | 0 | 0 |
| **Final (S1 + S5 + S6)** | corner | 20 | 4 | 0 | 0 |
| **Final (S1 + S5 + S6)** | uniform | 23 | 1 | 0 | 0 |
| **Final, all 72** | all | **66** | **6** | 0 | 0 |

| Run | Cases | Median s | Max s | Model-call s | Input / output tokens |
|---|---|---:|---:|---:|---:|
| Base | clustered | 124.0 | 897.6 | 4,799.9 | 501k / 656k |
| S1 | clustered | 196.1 | 636.4 | 5,146.9 | 512k / 712k |
| S1 + S2 | clustered | 136.8 | 658.5 | 5,162.8 | 1,063k / 741k |
| S1 + S2 + S3 | clustered | 154.6 | 410.1 | 4,454.9 | 1,113k / 629k |
| S1 + S2 + S3 + S4 | clustered | 164.9 | 658.8 | 4,992.1 | 1,240k / 747k |
| S1 + S2 + S3 + S5 | clustered | 181.7 | 514.7 | 5,152.0 | 1,276k / 733k |
| S1 + S2 + S5 | clustered | 184.6 | 812.9 | 6,129.7 | 1,116k / 849k |
| S1 + S5 | clustered | 140.1 | 979.5 | 6,035.8 | 605k / 827k |
| **Final (S1 + S5 + S6)** | clustered | 157.6 | 606.6 | 5,189.8 | 856k / 761k |
| **Final (S1 + S5 + S6)** | corner | 231.3 | 1,012.8 | 8,840.3 | 885k / 1,264k |
| **Final (S1 + S5 + S6)** | uniform | 145.7 | 807.1 | 5,028.8 | 967k / 751k |
| **Final, all 72** | all | 190.4 | 1,012.8 | 19,058.8 | 2,708k / 2,776k |

**Table F4. Final stack by graph type.**

| Metric | Clustered | Corner | Uniform | All 72 |
|---|---:|---:|---:|---:|
| First plans valid | 23 | 17 | 21 | 61 |
| Final answers valid | 23 | 20 | 23 | 66 |
| Valid within the 800 s limit | 23 | 20 | 22 | 65 |
| Timeouts at 800 s | 0 | 3 | 1 | 4 |
| S1 retries / S5 repairs / S6 repairs | 0 / 0 / 0 | 1 / 1 / 1 | 0 / 2 / 3 | 1 / 3 / 4 |
| Generations cut off at 128k tokens | 0 | 2 | 0 | 2 |
| Median / max workflow time | 157.6 / 606.6 s | 231.3 / 1,012.8 s | 145.7 / 807.1 s | 190.4 / 1,012.8 s |
| Safeguard share of model-call time | 12.0% | 11.3% (corner and uniform together) | | 11.5% |

Per-case data for all 72 cases: Table F12.

**Table F5. Safeguard ledger, every non-trivial step** (from `docs/timing/llm/safeguard_ledger.csv`; steps that passed a valid plan unchanged are omitted).

| Run | Case | Safeguard | Before | After | Result |
|---|---|---|---|---|---|
| S1 + S2 | 003 | S2 | missing POI | missing POI | flagged, not fixed |
| S1 + S2 | 007 | S2 | time mismatch | valid | fixed |
| S1 + S2 | 015 | S2 | window close | window close | missed |
| S1 + S2 | 020 | S2 | early arrival | valid | fixed |
| S1 + S2 + S3 | 007 | S2 | duration | duration | missed |
| S1 + S2 + S3 | 021 | S2, then S3 | valid | time mismatch, then withheld | damaged, withheld |
| S1 + S2 + S3 + S4 | 010 | S2 | duration | duration | missed |
| S1 + S2 + S3 + S5 | 005, 006, 007, 013, 015 | S2, then S3 | valid | wrong day count, then withheld | damaged, withheld |
| S1 + S2 + S3 + S5 | 008 | S2, then S3 | valid | valid, then withheld | withheld valid |
| S1 + S2 + S3 + S5 | 019 | S2 | early arrival | valid | fixed |
| S1 + S2 + S3 + S5 | 024 | S2 | window close | valid | fixed |
| S1 + S2 + S5 | 001 | S2 | missing POI | valid | fixed |
| S1 + S2 + S5 | 003 | S2, then S5 | duration, missing POI | unchanged | S2 not fixed; S5 missed |
| S1 + S2 + S5 | 005, 006, 023 | S2 | valid | wrong day count | damaged |
| S1 + S2 + S5 | 015 | S2 | missing POI, window close | infeasibility claim | turned into a false claim |
| S1 + S2 + S5 | 013, 014, 019, 021 | S2 | valid | valid | harmless false alarm |
| S1 + S5 | 017 | S5 | duration, window close | window close | duration fixed, other error left |
| S1 + S5 | 019 | S5 | early arrival | early arrival | out of scope |
| Final | 016 | S5, S6 | waiting | waiting | out of scope |
| Final | 028 | S6 | early arrival | valid | fixed |
| Final | 032 | S5 | duration | valid | fixed |
| Final | 035 | S5, S6 | time mismatch | time mismatch | out of scope |
| Final | 039 | S1 | unproven claim | valid | retried into valid |
| Final | 046 | S5, S6 | missing POI | missing POI | out of scope |
| Final | 051 | S5 | duration | valid | fixed |
| Final | 053 | S6 | early arrival | two window close | repair introduced errors |
| Final | 054 | S6 | early arrival | valid | fixed |
| Final | 063 | S5 | valid | valid | harmless false alarm |
| Final | 069 | S6 | valid | valid | harmless false alarm |

**Table F6. Targeted replays on saved plans** (no new generation, so the exact failure is retested).

| Replay | Plan | Result |
|---|---|---|
| S5 | `case_010`, P16 visit 30 min, required 60 | flagged P16; fix made the plan valid |
| S5 | `case_007`, P45 visit 30 min, required 60 | flagged P45; fix made the plan valid |
| S5 | `case_010`, valid control | no flag |
| S6 | `case_011`, P10 ends 772, closes 752 | missed: copied both values, judged the window valid |
| S6 | `case_016`, P54 starts 696, opens 698 | flagged; repair fixed the opening error, a separate travel error remained |
| S6 | `case_003`, `case_004`, `case_017`, `case_018`, valid controls | no flags |

The S6 replay sample was fixed by a written rule, with source hashes recorded, before any API call (`results/cases_v2/replay_temporal_check_six/selection.json`).

**Table F7. Violations in first plans**, all 12 runs on the v2 cases (288 first plans, 33 not valid; a plan can have several).

| Violation | First plans |
|---|---:|
| Arrival before opening | 9 |
| Visit starts before opening | 8 |
| Wrong visit duration | 7 |
| Time does not add up from travel | 6 |
| POI never visited | 6 |
| Visit ends after closing | 5 |
| Generation cut off, no plan | 3 |
| Waiting before a visit | 2 |
| Infeasibility claim on a solvable case | 1 |

**Table F8. Solution A against Solution B on all 72 cases**, 800 s limit per case, 1 run each (`docs/timing/csp_v2.csv`, `docs/timing/llm/final_stack_cases.csv`).

| Metric | Solution A, CSP | Solution B, final stack |
|---|---:|---:|
| Valid within 800 s | 69 | 65 |
| Timeouts (visible) | 3 (`case_054`, `055`, `067`) | 4 (`case_031`, `046`, `047`, `072`) |
| Invalid plans (silent) | 0 | 3 (`case_016`, `035`, `053`) |
| Median time per case | 2.66 s | 190.4 s |
| Fastest / slowest valid answer | 0.18 s / 443.5 s | 76.0 s / 795.5 s |
| Cases under 1 s / 10 s / over 60 s | 31 / 43 / 19 | 0 / 0 / 72 |
| Total time, timeouts at 800 s | 6,342 s | 18,629 s |
| Time per valid answer | 92 s | 287 s |
| Cases failed by both | 0 | 0 |

By graph type, Solution A's median is 0.83 s (clustered), 9.99 s (corner) and 1.52 s (uniform); Solution B's is 157.6 s, 231.3 s and 145.7 s.

**Table F8b. The 7 cases where Solution B returned a valid answer first.**

| Case | Type, size, class | W | Solution A | Solution B |
|---|---|---:|---:|---:|
| `case_011` | clustered 5×10 c | 108 | 334.3 s | 118.4 s |
| `case_024` | clustered 7×8 d | 120 | 212.5 s | 141.1 s |
| `case_038` | corner 6×9 b | 69 | 443.5 s | 195.3 s |
| `case_039` | corner 6×9 c | 67 | 275.0 s | 172.1 s |
| `case_054` | uniform 6×8 b | 135 | timeout | 230.0 s |
| `case_055` | uniform 6×8 c | 131 | timeout | 96.0 s |
| `case_067` | uniform 5×11 c | 223 | timeout | 320.2 s |

**Table F8c. Solution A and Solution B by window slack W**, all 72 solvable cases, 800 s limit per case.

| W | Cases | Solution A median | Solution B median | A valid | B valid | B first and valid |
|---|---:|---:|---:|---:|---:|---:|
| Under 80 | 11 | 28.7 s | 278.2 s | 11 | 9 | 2 |
| 80 to under 130 | 30 | 2.6 s | 216.4 s | 30 | 28 | 2 |
| 130 and over | 31 | 1.0 s | 139.0 s | 28 | 28 | 3 |

Solution A's results come from three `verify.py` logs and a rerun of the four cases that hit verify.py's 180 s limit: with 800 s, `case_059` solved in 268.5 s and the other three ran past the limit. Solution A ran on a teammate's machine; Solution B's time is almost all generation on the API side.

**Table F9. Solution A against Solution B on the 9 no-plan cases**, 800 s limit per case, 1 run each.

| Case | Map, size | A time | B answer | B time | B at 800 s |
|---|---|---:|---|---:|---|
| `impossible_001` | Clustered, 5x10 | 167.2 s | Correct | 522.3 s | Correct |
| `impossible_002` | Clustered, 6x8 | 391.6 s | Correct | 813.9 s | Timeout |
| `impossible_003` | Clustered, 5x9 | 420.0 s | False plan, 4 POIs missing | 787.7 s | False plan |
| `impossible_004` | Corner, 5x9 | 92.7 s | False plan, 2 POIs missing | 511.0 s | False plan |
| `impossible_005` | Corner, 5x10 | 434.7 s | No answer | 1,479.8 s | Timeout |
| `impossible_006` | Corner, 6x8 | 734.8 s | No answer | 905.6 s | Timeout |
| `impossible_007` | Uniform, 6x8 | 96.4 s | No answer | 1,571.2 s | Timeout |
| `impossible_008` | Uniform, 5x9 | 454.2 s | No answer | 920.9 s | Timeout |
| `impossible_009` | Uniform, 5x9 | 482.0 s | Marked unproven | 906.8 s | Timeout |

Solution A exhausted its search and reported no plan on all 9, within the limit (median 420.0 s, total 3,273.6 s), so all 9 agree with the CP-SAT labels (A.12). `verify.py` reports them as `UNPROVEN` because its separate tests find no short certificate. Solution B's median is 905.6 s and its total 8,419.2 s. Its two proven claims are the model's own label: their conclusions match the labels, but no one has checked their reasoning. Solution A's machine for these runs is not recorded here.

**Table F10. Valid answers within each time limit**, all 72 solvable cases.

| Limit (s) | 1 | 10 | 60 | 120 | 180 | 300 | 450 | 800 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Solution A valid | 31 | 43 | 53 | 59 | 59 | 63 | 69 | 69 |
| Solution B valid | 0 | 0 | 0 | 15 | 30 | 51 | 59 | 65 |

**Table F11. Solution A and Solution B by constraint class and size**, timeouts counted at 800 s. W differs between classes (A.5), so these are not controlled comparisons.

| Class | A valid (no timeout too) | A median | B valid (no timeout too) | B median | B first and valid |
|---|---:|---:|---:|---:|---:|
| a | 18 of 18 | 2.05 s | 17 of 18 | 177.8 s | 0 |
| b | 17 of 18 | 2.18 s | 17 of 18 | 213.1 s | 2 |
| c | 16 of 18 | 67.91 s | 15 of 18 | 203.2 s | 4 |
| d | 18 of 18 | 0.73 s | 16 of 18 | 145.6 s | 1 |

| Size | A valid (no timeout too) | A median | B valid (no timeout too) | B median | B first and valid |
|---|---:|---:|---:|---:|---:|
| 5x9 | 12 of 12 | 1.39 s | 12 of 12 | 213.7 s | 0 |
| 6x8 | 10 of 12 | 0.59 s | 10 of 12 | 164.6 s | 2 |
| 5x10 | 12 of 12 | 38.99 s | 11 of 12 | 145.6 s | 1 |
| 6x9 | 12 of 12 | 0.66 s | 11 of 12 | 194.1 s | 2 |
| 5x11 | 11 of 12 | 2.00 s | 12 of 12 | 126.1 s | 1 |
| 7x8 | 12 of 12 | 28.44 s | 9 of 12 | 361.4 s | 1 |

**Table F12. Time and result of both solutions on all 81 cases**, 800 s limit per case, 1 run each (`docs/timing/csp_v2.csv`, `docs/timing/llm/final_stack_cases.csv`, `docs/IMPOSSIBLE.md`).

| Case | Map, size, class | W | Solution A time | Solution A result | Solution B time | Solution B result |
|---|---|---:|---:|---|---:|---|
| `case_001` | clustered 5x9 a | 56 | 32.0 s | Valid | 562.0 s | Valid |
| `case_002` | clustered 5x9 b | 61 | 0.78 s | Valid | 299.7 s | Valid |
| `case_003` | clustered 5x9 c | 61 | 12.0 s | Valid | 259.3 s | Valid |
| `case_004` | clustered 5x9 d | 59 | 12.9 s | Valid | 278.2 s | Valid |
| `case_005` | clustered 6x8 a | 82 | 0.28 s | Valid | 133.3 s | Valid |
| `case_006` | clustered 6x8 b | 102 | 0.32 s | Valid | 87.4 s | Valid |
| `case_007` | clustered 6x8 c | 106 | 0.28 s | Valid | 174.2 s | Valid |
| `case_008` | clustered 6x8 d | 109 | 0.84 s | Valid | 101.7 s | Valid |
| `case_009` | clustered 5x10 a | 108 | 73.3 s | Valid | 102.3 s | Valid |
| `case_010` | clustered 5x10 b | 88 | 2.81 s | Valid | 283.9 s | Valid |
| `case_011` | clustered 5x10 c | 108 | 334.3 s | Valid | 118.4 s | Valid |
| `case_012` | clustered 5x10 d | 132 | 0.61 s | Valid | 125.6 s | Valid |
| `case_013` | clustered 6x9 a | 78 | 0.81 s | Valid | 354.7 s | Valid |
| `case_014` | clustered 6x9 b | 105 | 0.51 s | Valid | 192.8 s | Valid |
| `case_015` | clustered 6x9 c | 72 | 28.7 s | Valid | 266.0 s | Valid |
| `case_016` | clustered 6x9 d | 112 | 0.46 s | Valid | 124.2 s | Invalid |
| `case_017` | clustered 5x11 a | 187 | 0.36 s | Valid | 78.8 s | Valid |
| `case_018` | clustered 5x11 b | 187 | 0.41 s | Valid | 114.5 s | Valid |
| `case_019` | clustered 5x11 c | 184 | 0.48 s | Valid | 76.0 s | Valid |
| `case_020` | clustered 5x11 d | 162 | 0.61 s | Valid | 87.1 s | Valid |
| `case_021` | clustered 7x8 a | 108 | 30.7 s | Valid | 390.0 s | Valid |
| `case_022` | clustered 7x8 b | 108 | 20.1 s | Valid | 606.6 s | Valid |
| `case_023` | clustered 7x8 c | 124 | 112.1 s | Valid | 232.3 s | Valid |
| `case_024` | clustered 7x8 d | 120 | 212.5 s | Valid | 141.1 s | Valid |
| `case_025` | corner 5x9 a | 121 | 0.23 s | Valid | 186.6 s | Valid |
| `case_026` | corner 5x9 b | 92 | 2.80 s | Valid | 230.1 s | Valid |
| `case_027` | corner 5x9 c | 75 | 0.37 s | Valid | 123.2 s | Valid |
| `case_028` | corner 5x9 d | 175 | 0.24 s | Valid | 156.9 s | Valid |
| `case_029` | corner 6x8 a | 108 | 0.90 s | Valid | 232.5 s | Valid |
| `case_030` | corner 6x8 b | 107 | 2.01 s | Valid | 188.0 s | Valid |
| `case_031` | corner 6x8 c | 101 | 44.2 s | Valid | 928.6 s | Timeout |
| `case_032` | corner 6x8 d | 121 | 0.35 s | Valid | 530.2 s | Valid |
| `case_033` | corner 5x10 a | 135 | 93.3 s | Valid | 112.9 s | Valid |
| `case_034` | corner 5x10 b | 118 | 4.64 s | Valid | 255.0 s | Valid |
| `case_035` | corner 5x10 c | 135 | 91.6 s | Valid | 100.5 s | Invalid |
| `case_036` | corner 5x10 d | 161 | 0.40 s | Valid | 410.9 s | Valid |
| `case_037` | corner 6x9 a | 95 | 336.6 s | Valid | 795.5 s | Valid |
| `case_038` | corner 6x9 b | 69 | 443.5 s | Valid | 195.3 s | Valid |
| `case_039` | corner 6x9 c | 67 | 275.0 s | Valid | 172.1 s | Valid |
| `case_040` | corner 6x9 d | 102 | 335.8 s | Valid | 631.4 s | Valid |
| `case_041` | corner 5x11 a | 161 | 12.4 s | Valid | 169.0 s | Valid |
| `case_042` | corner 5x11 b | 162 | 0.88 s | Valid | 228.8 s | Valid |
| `case_043` | corner 5x11 c | 156 | 7.62 s | Valid | 237.8 s | Valid |
| `case_044` | corner 5x11 d | 164 | 42.0 s | Valid | 398.9 s | Valid |
| `case_045` | corner 7x8 a | 82 | 321.3 s | Valid | 442.5 s | Valid |
| `case_046` | corner 7x8 b | 78 | 210.6 s | Valid | 1,012.8 s | Timeout |
| `case_047` | corner 7x8 c | 69 | 318.8 s | Valid | 882.2 s | Timeout |
| `case_048` | corner 7x8 d | 141 | 2.51 s | Valid | 218.6 s | Valid |
| `case_049` | uniform 5x9 a | 128 | 0.18 s | Valid | 115.8 s | Valid |
| `case_050` | uniform 5x9 b | 132 | 0.23 s | Valid | 197.3 s | Valid |
| `case_051` | uniform 5x9 c | 130 | 114.9 s | Valid | 237.3 s | Valid |
| `case_052` | uniform 5x9 d | 130 | 2.00 s | Valid | 84.5 s | Valid |
| `case_053` | uniform 6x8 a | 135 | 0.26 s | Valid | 154.9 s | Invalid |
| `case_054` | uniform 6x8 b | 135 | Over 800 s | Timeout | 230.0 s | Valid |
| `case_055` | uniform 6x8 c | 131 | Over 800 s | Timeout | 96.0 s | Valid |
| `case_056` | uniform 6x8 d | 160 | 0.21 s | Valid | 139.0 s | Valid |
| `case_057` | uniform 5x10 a | 114 | 0.96 s | Valid | 142.6 s | Valid |
| `case_058` | uniform 5x10 b | 122 | 0.49 s | Valid | 188.1 s | Valid |
| `case_059` | uniform 5x10 c | 111 | 268.5 s | Valid | 488.4 s | Valid |
| `case_060` | uniform 5x10 d | 177 | 80.0 s | Valid | 148.7 s | Valid |
| `case_061` | uniform 6x9 a | 121 | 0.20 s | Valid | 202.7 s | Valid |
| `case_062` | uniform 6x9 b | 130 | 0.31 s | Valid | 93.1 s | Valid |
| `case_063` | uniform 6x9 c | 187 | 0.23 s | Valid | 94.0 s | Valid |
| `case_064` | uniform 6x9 d | 163 | 0.29 s | Valid | 142.5 s | Valid |
| `case_065` | uniform 5x11 a | 183 | 3.13 s | Valid | 126.9 s | Valid |
| `case_066` | uniform 5x11 b | 183 | 4.19 s | Valid | 125.3 s | Valid |
| `case_067` | uniform 5x11 c | 223 | Over 800 s | Timeout | 320.2 s | Valid |
| `case_068` | uniform 5x11 d | 212 | 0.26 s | Valid | 118.8 s | Valid |
| `case_069` | uniform 7x8 a | 108 | 9.38 s | Valid | 332.9 s | Valid |
| `case_070` | uniform 7x8 b | 108 | 2.35 s | Valid | 305.6 s | Valid |
| `case_071` | uniform 7x8 c | 138 | 1.03 s | Valid | 137.3 s | Valid |
| `case_072` | uniform 7x8 d | 141 | 26.2 s | Valid | 807.1 s | Timeout |
| `impossible_001` | clustered 5x10, no plan | 60 | 167.2 s | Correct, no plan | 522.3 s | Correct, proven |
| `impossible_002` | clustered 6x8, no plan | 60 | 391.6 s | Correct, no plan | 813.9 s | Timeout |
| `impossible_003` | clustered 5x9, no plan | 100 | 420.0 s | Correct, no plan | 787.7 s | False plan |
| `impossible_004` | corner 5x9, no plan | 100 | 92.7 s | Correct, no plan | 511.0 s | False plan |
| `impossible_005` | corner 5x10, no plan | 120 | 434.7 s | Correct, no plan | 1,479.8 s | Timeout |
| `impossible_006` | corner 6x8, no plan | 80 | 734.8 s | Correct, no plan | 905.6 s | Timeout |
| `impossible_007` | uniform 6x8, no plan | 80 | 96.4 s | Correct, no plan | 1,571.2 s | Timeout |
| `impossible_008` | uniform 5x9, no plan | 100 | 454.2 s | Correct, no plan | 920.9 s | Timeout |
| `impossible_009` | uniform 5x9, no plan | 80 | 482.0 s | Correct, no plan | 906.8 s | Timeout |

Results apply the 800 s limit. Solution B ran without a limit, so its time is the actual time and a Timeout can exceed 800 s: `case_072` finished a valid plan at 807.1 s, `case_046` an invalid plan at 1,012.8 s, and `case_031` and `case_047` were cut off at the token ceiling with no plan. In the impossible cases, Correct, no plan means Solution A exhausted its search and reported no plan, which agrees with the CP-SAT labels (A.12). Correct, proven means the model marked its claim proven; no one has checked its reasoning.

---

## Appendix G. Rejected Safeguard Details

**S2 whole-plan review.** Over 120 reviews: 11 invalid plans received, 8 flagged, 5 fixed and 1 turned into a false infeasibility claim; 109 valid plans received, 14 flagged, 9 turned invalid. In two of the five runs that used it (S1 + S2 + S3 + S5 and S1 + S2 + S5), the review repeatedly reported an extra day that was not there (for example "the itinerary has 7 day entries, but the trip lasts exactly 6 days") and returned revisions with a single day. The other three runs, with the same model and prompt, did not show this; the cause was not isolated.

**S3 recheck and abstain.** All 6 invalid answers it withheld were created by S2 in the same run (`case_021` in S1 + S2 + S3; `case_005`, `006`, `007`, `013`, `015` in S1 + S2 + S3 + S5). It also withheld the valid revision of `case_008`.

**S4 worked times.** On the clustered cases, 1,231 of 1,232 stops had every written field correct; the only error was `case_010`, where P16's duration was copied as 30 instead of 60 and its end correctly added from the wrong 30. The review passed it. Output tokens rose 19%, cost 17% and total time 12%, with no reduction in first plans invalid from time arithmetic.

---

## Appendix H. Evaluation Hygiene

The planner never sees the answer keys or the generator id; the model calls offer no tools. The checker only scores saved answers; no safeguard reads its verdict. An existing prompt version never changes; each attempt records its prompt and check version, so every result is tied to the text that produced it. Calls run one at a time; interrupted runs resume from the first unsaved case without rerunning saved ones. A call that returns no model output (spend limit, network error) saves nothing and is rerun; a timeout or a cut-off at the token ceiling is a model outcome and is recorded.

---

## Appendix I. Evidence from Earlier Case Sets

These results come from an earlier case set (`archive/cases_v0/`, `docs/STATUS_v0.md`) and an earlier CSP solver. They support S1 and the model choice, and are context for the trade-off; they are not results on the 72 v2 cases.

| Metric | Base | + S1 | + S1 retry, run 1 | + S1 retry, run 2 |
|---|---:|---:|---:|---:|
| Valid (20 hard solvable cases) | 6 | 17 | 18 | 19 |
| False infeasible | 12 | 1 | 0 | 0 |
| Median wall time | 15 s | 107 s | 122 s | 109 s |
| Impossible cases correctly declared impossible (16 cases) | 16 | 16 | 16 | 16 |

The base model's false claims took 9 to 15 s and about 1k to 2k output tokens, against 57 to 202 s for a valid plan, and its reasons were capacity estimates the model itself called unproven ("Capacity looks too tight, but I did not prove a contradiction or search for a plan"). On the same 20 cases the CSP solver of that time found a plan for 1 and timed out at 600 s on 19. DeepSeek Flash wrote 4 to 7 times more tokens than the Claude models and falsely declared a large case infeasible after about 12 minutes; at maximum effort a single Claude call was still reasoning after 10 minutes where low effort answered in 25 s.

---

## Reproduction

Not part of the paper. The final stack on the clustered cases:

```bash
python3 -m llm_solution.evaluate --client api \
  --config schema_proof_durations_temporal --prompt v6 \
  --model claude-sonnet-5-5 --effort low --cases 1-24 \
  --out results/cases_v2/api/schema_proof_durations_temporal_claude-sonnet-5-5_low_v6
python3 scripts/paper_tables.py         # rebuild docs/timing/llm tables from results/
python3 scripts/plot_paper_figures.py   # redraw docs/figures/paper
```

Corner and uniform use `--cases 25-48` and `--cases 49-72` with their own output folders (`STATUS_v2.md`). The test suite runs without model calls: `python3 -m pytest llm_solution/tests`.
