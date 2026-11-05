# Classical vs. Contemporary AI for Multi-Day Itinerary Scheduling

Aw Ming Xuan, Jonathan Zheng, Lee Zhao Rui, Tan Ming Zhe, Wong Yu Zhen

National University of Singapore, Singapore

Markdown copy of the group paper (`docs/splnproc2510.docm.docx`, LNCS format). Every number comes from the saved runs: `scripts/paper_tables.py` rebuilds the tables in `docs/timing/llm/` from `results/`, and `scripts/plot_paper_figures.py` draws the figures in `docs/figures/paper/`. Solution A's results on the 72 cases are in `docs/timing/csp_v2.csv`, built by `scripts/csp_logs_to_csv.py`.

---

**Abstract.** We compare a classical constraint satisfaction solver with a large language model planner for multi-day itinerary scheduling. Both methods seek feasible itineraries under opening hours, visit durations, travel times and optional ordering, leg-length or rest constraints. We evaluate 72 solvable synthetic instances spanning three map layouts, six sizes and four constraint classes, with an 800 s limit per case. The constraint solver returns valid answers for 69 cases and times out on three, with no invalid plans. The final LLM workflow, using evidence-gated infeasibility handling and targeted duration and temporal checks, returns 65 valid answers within the limit, three invalid plans and four timeouts. Median time per case is 2.66 s for the constraint solver and 190.4 s for the LLM workflow, although the LLM returns a valid answer first on seven cases. Targeted safeguards improve some plans, while broad self-review can damage valid ones. These single-run results show complementary failure patterns, but favour the classical solver in reliability and speed on this selected benchmark.

**Keywords:** Itinerary scheduling, Constraint satisfaction, Large language models.

---

## 1 Problem Review and Formulation

### 1.1 Background and Motivation

Travellers increasingly plan trips with AI: 54% have done so, and 43% of these users have it build itineraries [8]. Yet only 8% rely on AI answers alone, and 51% click through to verify them [10]. The caution is justified. A planner can return a plausible but invalid itinerary, such as a visit to a point of interest (POI) after it closes, and GPT-4 passed only 0.6% of TravelPlanner tasks [14]. Multi-day scheduling is a good test problem for comparing a classical constraint solver with a large language model (LLM). Validity can be checked exactly, and POIs must be assigned to days as well as ordered.

### 1.2 Problem Statement and Formal Definition

We treat multi-day itinerary scheduling as a feasibility problem: find any itinerary that satisfies every active rule. Travel time is not minimised.

**Inputs.** The hotel is node 0, the POIs are P = {1,…,n}, and the days are D = {1,…,N}. Each POI i has a duration dᵢ ∈ {30, 60} minutes. On each day k it is either closed or open in a window [eᵢₖ, lᵢₖ]. Travel from i to j takes tᵢⱼ minutes. The model allows asymmetric travel, but our instances are symmetric. Times are in minutes since midnight. Each day starts at τ₀ and must end back at the hotel by τ₀ + H.

**Solution.** A solution is one route per day, πᵏ = (0, πᵏ₁, …, πᵏₘₖ, 0), and the POI sets of the N routes partition P, so every POI is visited exactly once. Days may hold different numbers of POIs. There is no waiting and no lingering. A visit starts exactly on arrival, which must be at or after opening:

s(πᵏⱼ) = s(πᵏⱼ₋₁) + d(πᵏⱼ₋₁) + ρᵏⱼ + t(πᵏⱼ₋₁, πᵏⱼ) ≥ e(πᵏⱼ), for j = 1,…,mₖ+1

Here s(πᵏ₀) = τ₀, d(0) = 0, and πᵏₘₖ₊₁ = 0 is the return to the hotel. The rest ρᵏⱼ ≥ 0 taken before stop j is 0 unless C4 is active.

**Goal.** There is no objective. A solver must return one valid N-day itinerary. All instances are solvable, so any claim of infeasibility is wrong.

**Constraints.** Every instance has the base rules (C1). Each class adds at most one further constraint, so constraints are not cumulative.

- **C1 Base.** Every visit fits its window, s + d ≤ l, and each day returns to the hotel by τ₀ + H.
- **C2 Ordering.** For each of five given pairs (A_q, B_q), A_q is visited on an earlier day or earlier on the same day than B_q.
- **C3 Leg limit.** Every leg takes at most Δ minutes, where Δ is the longest leg of the planted plan plus 8.
- **C4 Rest.** On every day with mₖ ≥ 2, one rest block of at least ρ_min minutes is taken between two consecutive visits. ρ_min is 0.6 times the longest rest the planted plan allows.

**Instances.** Each instance is built around a planted valid plan, so it is solvable by construction. The window of POI i is dᵢ + W minutes wide, set around its planted visit. A larger slack W gives the solver more freedom.

**Comparison.** The CSP solver reads the instance as data and the LLM reads it as text. Both are scored offline against the same rules (C1 to C4) by independent checkers that neither solution sees: `verify.py` for the CSP, which outputs visiting orders, and `checker.py` for the LLM, which outputs full timetables (Sect. 2.3).

### 1.3 Success Criteria

We compare an exact CSP solver with an LLM (Claude Sonnet 5.5, low effort), both as a plain LLM and as the final safeguarded stack (S1, S5, S6; Sect. 4). We report:

- **Validity:** the share of cases with a valid answer within the limit, and how often an invalid plan is returned.
- **Abstention:** the share where the safeguarded LLM withholds a plan its own review flagged. This is preferable to a silent invalid plan.
- **Time:** wall-clock time to the final answer, by map type, size, constraint class and slack W.
- **Safeguard cost:** extra calls, tokens, time and money over the plain LLM.

The CSP is the correctness reference because its plans are valid by construction. We report these measures rather than a pass/fail threshold.

### 1.4 Complexity and Scope

The problem is a TSP with time windows (NP-hard), and the multi-day version adds an assignment of POIs to days. Visiting orders alone number n!, about 1.2 × 10⁵⁶ for n = 45. One-day itineraries were always solved faster by the CSP, so we use N-day plans, where the LLM sometimes finishes first.

W was tuned per case so that an earlier CSP version's solve times rose with size (45 s to 873 s). W and size are therefore correlated (Spearman +0.70 on clustered), so we report W as a separate axis. The scope is any valid plan on synthetic maps, with no cost or preference modelling.

### 1.5 Literature Review

**Optimisation.** Itinerary planning is studied as the Tourist Trip Design Problem [3], usually as orienteering with time windows, where places may be skipped. Requiring every place to be visited gives the TSP with time windows.

**LLM planners.** GPT-4 passed 0.6% of TravelPlanner [14], and NATURAL PLAN accuracy fell as trips lengthened [15]. Reasoning models do better but give no guarantees [1].

**Safeguards.** Checker feedback raised TravelPlanner results from 4.4% to 20.6% [5], but self-critique cut graph-colouring accuracy from 16% to 2% [12]. Whole-plan self-review can miss errors and damage correct plans [6,12].

**Gap.** Prior work mostly measures validity on single-trip benchmarks. It rarely compares an LLM with an exact solver on runtime or reports safeguard cost. We ask whether an LLM, with and without safeguards that never use the checker, finds valid N-day itineraries faster than an exact CSP solver, and how this depends on slack, map type and constraint class.

---

## 2 Methodology and Implementation

### 2.1 Separation of the 2 Solutions

Solutions A and B share only the case's input JSON (`input/case_NN.json`) and the rules it must satisfy (`docs/SCHEMA.md`). Solution B is given no tools: it never writes or runs code, never calls a solver or checker. No output of one solution is passed to the other (Appendix H).

### 2.2 Test Instances

We built 72 solvable cases: 3 map layouts (uniform, clustered, hotel in a corner) x 6 sizes x 4 constraint classes (Appendix A.2, A.4, A.6). Each case is built around a hidden planted plan so it is solvable by construction [7]. Each POI's opening window was tuned until an earlier Solution A needed at least 60 s. This selection, not intrinsic hardness, drives solve time, and the evaluated Solution A is much faster on the same cases (Appendix A.5, A.7, A.11).

All results in this paper are on these 72 cases. OR-Tools CP-SAT [4] was used only to build and check the test set, never by either solution (Appendix A.10).

### 2.3 Validity Checking

Every answer is scored offline against every rule by checker code written separately from both solvers: `verify.py` for Solution A, which returns per-day visiting order, and `checker.py` for Solution B, which returns full timetables. The checkers only score saved answers and never suggest a fix (Appendix H).

### 2.4 Evaluation Protocol

Each solution runs once per case (Solution B once per configuration) with 800 s per case. A case past the limit is a timeout. Each answer is classified as valid, invalid, abstained, false infeasible or timeout. A withheld answer never counts as solved (Appendix A.11).

---

## 3 Solution A: A CSP Solver using Backtracking Algorithm

### 3.1 Design Principle

Solution A formulates the trip as a CSP and solves it with backtracking search, using 3 optimisations: (A) which variable to assign, (B) which value to try and (C) inference after each assignment. This formulation will always be correct, and will return "no possible solution" after exhausting the whole search space.

### 3.2 Problem Formulation

A trip of n POIs over D days is one sequence of n + D - 1 positions (Appendix B.1).

- **Variables:** X = {x<sub>1</sub>, x<sub>2</sub>, …, x<sub>n+D-1</sub>}
- **Domains:** dom(X<sub>i</sub>) = {POI<sub>1</sub>, POI<sub>2</sub>, …, POI<sub>n</sub>, END token}, where the END token marks the end of a day.
- **Constraints:** We use 2 global constraints only, each has the whole sequence as its scope (Appendix B.2).

**Objective.** Find an order of all n POIs, split into D days by exactly D - 1 END tokens, such that every day's route satisfies every base constraint and specified additional constraints (Appendix B.3), with no waiting for POIs to open.

### 3.3 Search

We use the course's backtracking algorithm with node consistency to solve the CSP. In addition, we used various heuristics to optimise the solver, such as:

- **Variable order: static left to right.** There is no heuristic that can represent this since the ordering matters, since a visit v1's starting time depends on the duration of v0 and the time taken to travel from v0 to v1.
- **Value order: earliest possible start first.** The most likely visit to succeed first is a visit that starts earliest, which leaves more time for the rest of the day to be visited (Appendix B.4).
- **Inference: forward checking.** After each assignment, forward checking removes the assigned POI from every later position's domain.
- **Inference: POI feasibility check.** A day can close while a POI still has no day left to go on, hence we check for all unvisited POIs that each POI can still fit on some remaining day (Appendix B.5).

### 3.4 Proof of Correctness

The proof rests on two invariants that hold at every step of the search.

**Invariant 1: Every partial plan breaks no constraint.** A value is added only if it passes the consistency check. The full plan is generated as the output when all variables are assigned and hence must fulfil every constraint, meaning every returned plan must be valid.

**Invariant 2: Every discarded partial plan has no valid completion.** A broken constraint stays broken as the plan grows; branches are only skipped if one assigned value breaks at least one constraint.

Based on the above 2 invariants, since the domains are finite, the search will eventually terminate. Therefore, the CSP solver will either return a valid solution when all variables are assigned, or return "Not Possible" when it exhausts the whole search space.

---

## 4 Solution B: An LLM Planner with Self-Contained Safeguards

### 4.1 Design Principle

Solution B gives the full instance to a large language model and asks it for the complete itinerary: which POIs go on which day, in what order, and every departure, arrival, start, end, rest and return time and satisfies the restriction against using the LLM as a wrapper for a classical algorithm. Every safeguard obeys one rule: it may read only the instance and the LLM's own output. The project does not require Solution B to be always correct, so a safeguard is judged by the risks it measurably reduces, not by whether it certifies validity.

### 4.2 Model, Input and Output

All results use `claude-sonnet-5-5` at low reasoning effort through the Claude API, one call at a time (concurrent calls distort latency). Low effort was chosen after earlier tests: at maximum effort a single call was still reasoning after 10 minutes where low effort answered in 25 s, and an alternative model (DeepSeek Flash) wrote 4 to 7 times more tokens and falsely claimed infeasibility; it was dropped (Appendix I).

The prompt (version `v6`) states the ten rules in plain language, including the two that make this problem unforgiving: *no waiting* (a visit starts exactly on arrival, which must be at or after opening) and *no lingering* (leave as soon as the visit ends). The instance is rendered for reading rather than as raw JSON: labelled travel rows, and for each POI and day its window and *latest start* (close minus duration), plus one worked example (Appendix C). The generator's instance id is removed because it encodes the tier and constraint class.

Output is constrained by a JSON schema enforced by the API, so every answer parses into the itinerary format or into an infeasibility claim with `reason`, `conflict_pois`, `proof_kind` and `proven`. Structured output is part of the base solution, not a safeguard: it removes format failures but says nothing about whether the content is right.

### 4.3 Workflow

The final workflow (Fig. E1) is generation followed by three safeguards, each with at most one corrective call:

1. **Generation**: one call returns a plan or an infeasibility claim.
2. **S1 evidence-gated infeasibility**: a claim without `proven = true` and one of six named proof kinds triggers one retry that shows the model its own reason and asks for a complete itinerary.
3. **S5 factored duration check**: the model copies each POI's listed duration, writes the visit's end minus start, and marks whether they match. Any mismatch triggers one fix call carrying the model's own mismatch lines.
4. **S6 temporal consistency check**: the model copies each visit's required duration and that day's opening hours, computes the implied start (end minus duration), and judges whether it equals the scheduled start and whether the visit fits its window. Any flag triggers one full-plan repair.

The normal path is three calls (generation, S5 check, S6 check); the maximum is six. Code only assembles source values into the check prompts and routes the model's Boolean flags: it never compares a time or a duration itself. A check that fails to parse leaves the plan unchanged, and a repair that is not a plan keeps the previous plan. Three further safeguards were built, evaluated and rejected (S2 whole-plan review, S3 recheck and abstain, S4 worked times; Appendix G).

### 4.4 Evaluation Protocol

Outcomes are reported separately as valid, invalid, abstained or false infeasible; a withheld answer is never counted as solved. Each case was run once per configuration, because the budget was spent on breadth of safeguards rather than repeats; this is the main statistical limitation (Sect. 6).

Two kinds of measurement are kept apart. A safeguard that changes the first call (a prompt change) can only be compared *across runs*, where generation variability is large: the identical `v6` first call produced 20 valid plans of 24 in one run and 23 in another. A safeguard that acts after the first call is measured *within a run*: every call is saved, so the plan it received and the plan it passed on are both scored on the same case. This within-run ledger (334 safeguard steps over 12 runs, Table F3) isolates each safeguard's effect from generation noise, and is the main evidence in Sect. 6.

For the S6 development replay, the case selection rule and SHA256 hashes of the six source plans were recorded before any API call, so the replay could not be tuned to its outcome.

---

## 5 Trade-off Analysis

Solution A is the CSP solver, run once per case through `verify.py`, which checks every plan with its own rule code. Solution B is the final stack, run once per case through the API; it runs without a limit, so its 4 cases over 800 s are counted as timeouts afterwards. The axes are correctness and how failure shows itself, speed, what drives the time, predictability, and cost (Table F6, Fig. E7).

### 5.1 Correctness, and the Visibility of Failure

Solution A was valid on **69 of 72** cases and timed out on 3; it returned no invalid plan. Solution B was valid on **65 of 72** (90.3%): 3 invalid plans and 4 timeouts, with no abstentions and no false infeasibility claims. The gap is not only a rate: it is a difference in how failure presents itself.

All 3 of Solution A's failures are visible: no answer within the limit. Of Solution B's 7 failures, 4 are visible too (two generations ran to the 128,000 output token ceiling, two other cases ran past 800 s), but 3 are **silent**: well-formed itineraries that look exactly like the valid ones (a visit starting before the traveller arrives, a one-minute wait, and two closing-time violations introduced by a repair). A user receiving one of the 68 plans Solution B returned within the limit faces a 3 in 68 (4.4%) chance that it is invalid, with no signal telling which, because the project forbids an external checker inside Solution B. This asymmetry, silent wrong answers against visible non-answers, is the central correctness trade-off, and it is why Sect. 6 judges safeguards by what they make visible as well as what they fix.

The two fail on different cases. Solution A solved every one of Solution B's 7 failures (in 0.26 s to 319 s), and Solution B returned valid plans for all 3 of Solution A's timeouts (in 96 s, 230 s and 320 s). **No case failed under both.** Per-case times are only loosely related (Spearman +0.41), so a case that is slow for search is not reliably slow for the LLM: the two paradigms find different instances hard.

Solution B's remaining errors are concentrated in arithmetic the model does in its hidden reasoning. Across all 288 first plans on the v2 cases, 33 were not valid; the most common violations were arriving or starting before opening (9 and 8, usually together), wrong visit durations (7), times that do not add up from travel (6), missing POIs (6) and visits ending after closing (5) (Table F5). None is a hard combinatorial failure: the model finds a feasible structure and then miscopies or misadds a number in it.

### 5.2 Speed

Solution A is faster in almost every case. Its median is **2.66 s** against Solution B's **190.4 s**; 31 cases solved in under 1 s and 43 in under 10 s, while Solution B never answered in under 76 s. Of the 62 cases both solved, Solution B took a median of 111 times as long. Over all 72 cases, counting timeouts at 800 s, Solution A used 6,342 s and Solution B 18,629 s.

Solution B was first with a valid answer on **7 of 72** cases (Table F6): four where the search ran long (`case_011` 334 s against 118 s, `case_024` 212 s against 141 s, `case_038` 444 s against 195 s, `case_039` 275 s against 172 s) and the three Solution A timeouts. Its value is therefore not speed in general but a bounded time on the cases where search blows up: Solution A's time is bimodal, with 19 cases over 60 s, while half of Solution B's valid answers took between 125 s and 278 s, whatever the case, and its slowest took 796 s.

Window slack does not favour the LLM. Against the earlier, slower solver, wide windows (W of 130 and over) were Solution B's strongest band. Against the improved solver both get faster as windows widen, Solution A far more (median 28.7 s under W = 80, 1.0 s at 130 and over; Solution B 278 s and 139 s), and the 3 wide-window wins are all Solution A timeouts rather than cases where the LLM was simply quicker.

### 5.3 What Drives Each Solution's Time

Solution B's planning time is almost exactly a linear function of how many tokens it generates: **7.33 s per 1,000 output tokens, Pearson r = 0.997** over the 70 completed planning calls (Fig. E6). Latency is therefore not a property of a state space, as it is for search, but of how long the model chooses to deliberate. Planning calls ranged from 0.8k to 122k output tokens (median 22.6k). The floor matters: writing a full itinerary for 45 to 56 POIs costs tens of thousands of tokens, which is why Solution B cannot compete on the many cases Solution A solves in under a second.

What drives that length is unclear. On the 24 clustered cases, tokens fell with window slack W (Spearman -0.66) and barely followed size (-0.10), which pointed to slack as the driver. But in that set W was chosen per size and rose with it (W against total POIs +0.70), so the two were confounded. In corner and uniform, where W and size are close to independent (+0.06 and +0.19), the slack effect almost vanishes (-0.06 corner, -0.30 uniform) and size shows a weak positive effect (+0.39, +0.24) (Fig. E5). Pooled, tokens correlate -0.36 with W and +0.16 with size. We do not claim slack as the cause of LLM speed; a controlled sweep varying only W on fixed instances remains future work.

Solution A's time also follows size and slack only weakly over the whole set (Spearman +0.27 with total POIs, -0.27 with W), with the clearest pattern on corner (+0.58 and -0.52). The cases were chosen so that the *earlier* solver's time rose with size; the improved solver is faster on 23 of the 24 clustered cases (median 0.83 s against 211 s) and no longer shows that rise, so the set is not a random sample for either solution.

### 5.4 Predictability

Both solutions have heavy tails, in different places. Solution B's time per case has a median of 190 s, a 90th percentile of 562 s and 4 cases past 800 s; the corner set was markedly slower (median 231 s against 146 s uniform and 158 s clustered), driven by long generations including the two that hit the token ceiling. The slowest case, `case_046` (1,013 s), was also invalid: long deliberation is not a sign of a correct answer, and `case_072` would have been valid with 8 more seconds. Solution A's tail is the search itself: 3 cases did not finish in 800 s. Solution B's answers also vary across repetitions, while Solution A has no random element and returns the same plan each time: the same prompt on the same 24 cases gave 20 and 23 valid first plans in two runs, and any single configuration's valid count moved by 1 to 3 cases from noise alone. Solution A was run once per case, so its timing spread is not measured here.

### 5.5 Cost of Correctness Inside Solution B

The safeguards do not come free. Over the 72 cases, the three safeguards took 2,197 s of 19,059 s of model-call time (**11.5%**) and turned 5 invalid or unanswered first plans into valid answers, without breaking any valid plan; that is about 440 s of checking per recovered plan. The cost is paid on every case, while the benefit falls on 5. Under the 800 s limit the final stack spent 287 s per valid answer, against Solution A's 92 s (6,342 s over 69). In tokens, Solution B used 2.71M input and 2.78M output tokens; Solution A has no per-call cost beyond local compute.

Across the configurations tried on the clustered cases, valid answers did not rise with spend (Fig. E3). The simplest safeguarded configuration (S1 only) matched the final stack's 23 of 24 at almost the same total time (1.43 h against 1.44 h), and the most expensive one (S1 + S2 + S5, 1.70 h) returned only 19. On clustered the final stack's checks fired zero times; its value only appeared on the corner and uniform sets, which is a warning against selecting safeguards on one case family.

Historical evidence on an earlier, harder case set (Appendix I) shows the same complementarity at its sharpest: on 20 tightly constrained cases the then-current CSP solver timed out on 19 at 600 s, while the LLM with S1 and later safeguards returned 17 to 20 valid plans, with median times of 107 to 122 s. That solver has since been improved, so this result is context, not a claim about the current Solution A.

---

## 6 Responsible AI and Safeguards

We evaluated responsible AI through failures observed in the LLM planner. A plausible itinerary can contain an incorrect visit duration, a visit outside opening hours, or a start time that does not match travel time. The model can also declare a feasible trip impossible. Travellers who trust these answers may miss a visit or abandon a trip they could have taken. These concerns relate to confabulation and human-AI configuration in NIST AI 600-1 [9]. Across the v2 experiments, 33 of 288 initial answers were not valid, showing why a well-formed response alone is insufficient.

Our final LLM configuration uses three safeguards. S1 requires a named reason for an infeasibility claim and retries once when the model marks its reason unproven. S5 checks each scheduled visit length against the POI's required duration. S6 checks visit duration and opening hours by deriving the implied start time from the scheduled end. S5 and S6 ask the model to repair an error they flag.

We measured each safeguard on the plan it actually received. Of the current 72 solvable cases, 61 initial answers were valid. S1 recovered one plan from an unproven infeasibility claim, S5 repaired two plans, and S6 repaired two plans. The final stack therefore returned 66 valid answers, without damaging an initially valid plan in that run. Across the wider v2 safeguard experiments, S5 detected 3 of 4 duration errors within its scope and S6 detected 3 of 3 window errors within its scope. Each also raised one false alarm on a valid plan, but those plans remained valid. Earlier experiments on a different hard case set support S1 too: false infeasibility claims fell from 12 of 20 with Base to zero in two runs with the proof rule and retry. The model's proof label remains its own judgment, not an independently certified proof.

We also tested safeguards that we rejected. Broad whole-plan review (S2) fixed five invalid plans across its runs, but changed nine valid plans into invalid ones. Rechecking and withholding flagged plans (S3) withheld six invalid answers but also one valid answer. Writing every calculation into the itinerary (S4) did not reduce arithmetic errors and increased output tokens. These findings show why a fluent critique or a visible calculation should not automatically be trusted as verification.

The selected safeguards reduce particular risks but do not certify an itinerary. One S6 repair removed an opening-hours error while introducing two closing-hours errors; other failures involved travel timing, a missing POI, and generations cut off at the token limit. Under the report's 800-second limit, the LLM produced 65 valid plans, three invalid plans and four timeouts across 72 cases. The three invalid plans are the most concerning because they were returned without a warning; the independent checker detected them only during offline evaluation. Safeguard calls accounted for 11.5% of model-call time, so their targeted corrections also came at a measurable cost. Because each configuration was run once per case, these figures describe observed performance rather than a guaranteed error rate.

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

The cases were selected on Solution A's run time, on one machine, with an earlier version of the solver. Three consequences follow, and the paper must state them:

- The rise in solve time across sizes comes from selection; it does not show that the problem grows harder with size or with any constraint.
- W differs between classes at one size, so classes differ in windows as well as in their constraint: compare a class along sizes, not classes with each other at one size.
- W was tuned per size and rises with it (Spearman +0.70 against total POIs on clustered), so slack and size cannot be fully separated (this confound is discussed for Solution B in Sect. 5.3).

### A.6 Case List and Window Slack

**Table A1. Case numbers.** Within each size, the four cases are classes a, b, c, d.

| Cases | Map Type |
|---|---|
| `case_001` to `case_024` | clustered |
| `case_025` to `case_048` | corner |
| `case_049` to `case_072` | uniform |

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
| 6x9 | 108 / 88 / 108 / 132 | 95 / 69 / 67 / 102 | 121 / 130 / 187 / 163 |
| 5x11 | 108 / 88 / 108 / 132 | 161 / 162 / 156 / 164 | 183 / 183 / 223 / 212 |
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

The improved Solution A that the paper evaluates is much faster on the same cases (median 2.66 s; on clustered 0.83 s against 211.1 s for the selection solver; Sect. 5.2) and its time follows size only weakly (Spearman +0.27). So the set is not tuned to the solver being reported: it was tuned to its predecessor, and is now a mixed set in which 31 cases solve in under 1 s and 3 do not finish in 800 s.

### A.8 Earlier Case Sets

The final set is the third. The two before it are archived and are context only:

| Set | Cases | Size | How it is built | Why replace |
|---|---|---|---|---|
| v0 | 69 solvable | 5 days, 40 POIs | Mostly one shared window per case; on the 20 hard cases CP-SAT (1 worker) found no plan within 600 s | The constraints are stacked together, and it is an optimisation problem |
| v1 | 112 solvable | 4 types x 7 sizes / 10-11 days / 80-130 POIs | Shared windows, classes as now, map rule m1 then m2, no hand tuning | The cost to run the Claude model for 10 days is expensive |

### A.9 Instance Checks

Every solvable case is checked by the project checker to accept its planted plan before it is saved. To build and check the test set we also used an independent off-the-shelf solver, OR-Tools CP-SAT [4]; it is never called by Solution A or Solution B. CP-SAT (8 workers, 1,200 s, seed 0) found a valid plan for 71 of the 72 cases and timed out on `case_068`, whose planted plan proves it solvable.

Solution B drops the id before the model reads a case, because it encodes the map type and class.

### A.10 Limitations

- **Selection bias:** The set was chosen for being slow for one solver on one machine. It is a stress test of the regime where that solver struggles, not a random sample of trip-planning problems, and it should not be used to claim how either solution scales.
- **Synthetic structure:** Maps are random points with Euclidean travel, windows are random intervals of one width per case, and every visit is 30 or 60 minutes. Real POIs have correlated hours (museums close together), traffic-dependent and asymmetric travel, and varied durations.
- **Load-dependent timing:** Selection times depend on how many solves ran at once: the same instance took up to 2.4 × longer at 15 parallel solves than at 10. The 3-run medians were all taken at about 10.
- **No unsolvable case evaluated:** Every evaluated case has a plan, so a false claim of a plan on an unsolvable input is never tested, and Solution A's "no plan" answer rests on its correctness proof, not on a measured result.

### A.11 Evaluation Protocol

- **Time limit:** 800 s per case for both solutions. Solution A was run once per case through `verify.py`; its results come from three `verify.py` logs and a rerun of the four cases that hit the script's 180 s limit.
- **Outcomes:** Valid: the checker accepts the plan. Invalid: a plan the checker rejects. Abstained: the solution withholds an answer. False infeasible: a "no plan" claim on a solvable case. Timeout: no answer within 800 s. A withheld answer is never counted as solved.
- **Single runs:** Each case was run once per configuration, because the budget went to the breadth of safeguards rather than repeats.

---

## Appendix B. CSP Details and Backtracking Algorithm

### B.1 Sequence Encoding Example

Suppose we have five POIs over three days. We need two END tokens (one between each pair of days), so the sequence has 5 + 2 = 7 positions.

Example possible solution:

| Position | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|
| Value | P1 | P2 | END | P3 | END | P4 | P5 |

Day 1: hotel -> P1 -> P2 -> hotel, Day 2: hotel -> P3 -> hotel, Day 3: hotel -> P4 -> P5 -> hotel

Note: the hotel at the start and end is implied.

### B.2 Base Constraints

Base constraints are coded into the CSP solution, and apply to all test cases.

| Constraint | Rule |
|---|---|
| all_different | Each POI should be visited exactly once |
| timing | User can only visit POI when the POI's window is open |

### B.3 Additional Constraints

Additional constraints are turned on in each class of 18 cases, as specified in Appendix A.4.

### B.4 Value Order

Suppose Day 1 is in progress, and the last visit P2 can end at 10:00 earliest. Then the candidates for the next position and their corresponding status are:

| Value | Travel from P2 | Opens | Earliest start |
|---|---|---|---|
| P4 | 10 min | 09:00 | 10:10 |
| P7 | 5 min | 10:30 | 10:30 |
| P9 | 20 min | 09:30 | 10:20 |
| P11 | | closed today | last |
| END | | | last |

Values are tried in the order P4, P9, P7, P11, END. P7 is nearest but cannot start until it opens. P11 is closed today, so it fails at once, and ending the day now would waste the time left, so both go last. The order only decides what is tried first; each value is still checked against the constraints.

### B.5 Inference

| Step | What it does |
|---|---|
| Forward Checking | Removes assigned POI from every later position, tests each value of the next position against the constraints. |
| POI Feasibility Check | Each unvisited POI must fit today or be open on a later day |
| | For every set of remaining days, POIs that can only go on those days must fit in the time those days offer |
| | POIs that can never share a day are grouped before search, a group with more unvisited members than days left fails (by pigeonhole principle) |

AC-3 is not useful here since it needs binary constraints, but in this case we only have global constraints, hence for AC-3 to be applied, we will need many iterations. For instance, if we have number of slots n = 45, number of days D = 5 and number of POIs = 46, the variables size |X| = n + D - 1 = 45 + 5 - 1 = 49 and domain size |dom| = 46. The total number of arcs is 49 x 48 = 2352, so the number of iterations per pass is 2352 x 46 = 108,192, and therefore the number of iterations along one path to a full plan is 49 x 108,192 = 5.3 × 10⁶, which is infeasible.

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

> Answer "infeasible" only with a proof, and name its kind in proof_kind: always_closed, window_too_short, window_clash, ordering_cycle, ordering_vs_hours, capacity_bound [...] Words like "about", "roughly" or "looks too tight" mean it is an estimate, not a proof. Set proven to true only if every step of the reason can be checked against the instance. An estimate or a failed search is not a proof.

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

**Table F1. Every v2 run** (one run per case; from `docs/timing/llm/runs_v2.csv`), with paper labels.

| Run | Cases | Valid | Invalid | Withheld | False infeasible | Median s | Max s | Model-call s | Input / output tokens |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Base | clustered | 20 | 4 | 0 | 0 | 124.0 | 897.6 | 4,799.9 | 501k / 656k |
| S1 | clustered | 23 | 1 | 0 | 0 | 196.1 | 636.4 | 5,146.9 | 512k / 712k |
| S1 + S2 | clustered | 22 | 2 | 0 | 0 | 136.8 | 658.5 | 5,162.8 | 1,063k / 741k |
| S1 + S2 + S3 | clustered | 22 | 1 | 1 | 0 | 154.6 | 410.1 | 4,454.9 | 1,113k / 629k |
| S1 + S2 + S3 + S4 | clustered | 23 | 1 | 0 | 0 | 164.9 | 658.8 | 4,992.1 | 1,240k / 747k |
| S1 + S2 + S3 + S5 | clustered | 18 | 0 | 6 | 0 | 181.7 | 514.7 | 5,152.0 | 1,276k / 733k |
| S1 + S2 + S5 | clustered | 19 | 4 | 0 | 1 | 184.6 | 812.9 | 6,129.7 | 1,116k / 849k |
| S1 + S5 | clustered | 21 | 3 | 0 | 0 | 140.1 | 979.5 | 6,035.8 | 605k / 827k |
| **Final (S1 + S5 + S6)** | clustered | 23 | 1 | 0 | 0 | 157.6 | 606.6 | 5,189.8 | 856k / 761k |
| **Final (S1 + S5 + S6)** | corner | 20 | 4 | 0 | 0 | 231.3 | 1,012.8 | 8,840.3 | 885k / 1,264k |
| **Final (S1 + S5 + S6)** | uniform | 23 | 1 | 0 | 0 | 145.7 | 807.1 | 5,028.8 | 967k / 751k |
| **Final, all 72** | all | **66** | **6** | 0 | 0 | 190.4 | 1,012.8 | 19,058.8 | 2,708k / 2,776k |

**Table F2. Final stack by graph type.**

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

Per-case data for all 72 cases: `docs/timing/llm/final_stack_cases.csv`.

**Table F3. Safeguard ledger, every non-trivial step** (from `docs/timing/llm/safeguard_ledger.csv`; steps that passed a valid plan unchanged are omitted).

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

**Table F4. Targeted replays on saved plans** (no new generation, so the exact failure is retested).

| Replay | Plan | Result |
|---|---|---|
| S5 | `case_010`, P16 visit 30 min, required 60 | flagged P16; fix made the plan valid |
| S5 | `case_007`, P45 visit 30 min, required 60 | flagged P45; fix made the plan valid |
| S5 | `case_010`, valid control | no flag |
| S6 | `case_011`, P10 ends 772, closes 752 | missed: copied both values, judged the window valid |
| S6 | `case_016`, P54 starts 696, opens 698 | flagged; repair fixed the opening error, a separate travel error remained |
| S6 | `case_003`, `case_004`, `case_017`, `case_018`, valid controls | no flags |

The S6 replay sample was fixed by a written rule, with source hashes recorded, before any API call (`results/cases_v2/replay_temporal_check_six/selection.json`).

**Table F5. Violations in first plans**, all 12 runs on the v2 cases (288 first plans, 33 not valid; a plan can have several).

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

**Table F6. Solution A against Solution B on all 72 cases**, 800 s limit per case, 1 run each (`docs/timing/csp_v2.csv`, `docs/timing/llm/final_stack_cases.csv`).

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

| Case | Type, size, class | W | Solution A | Solution B |
|---|---|---:|---:|---:|
| `case_011` | clustered 5×10 c | 108 | 334.3 s | 118.4 s |
| `case_024` | clustered 7×8 d | 120 | 212.5 s | 141.1 s |
| `case_038` | corner 6×9 b | 69 | 443.5 s | 195.3 s |
| `case_039` | corner 6×9 c | 67 | 275.0 s | 172.1 s |
| `case_054` | uniform 6×8 b | 135 | timeout | 230.0 s |
| `case_055` | uniform 6×8 c | 131 | timeout | 96.0 s |
| `case_067` | uniform 5×11 c | 223 | timeout | 320.2 s |

The 7 cases where Solution B returned a valid answer first.

| W | Cases | Solution A median | Solution B median | A valid | B valid | B first and valid |
|---|---:|---:|---:|---:|---:|---:|
| Under 80 | 11 | 28.7 s | 278.2 s | 11 | 9 | 2 |
| 80 to under 130 | 30 | 2.6 s | 216.4 s | 30 | 28 | 2 |
| 130 and over | 31 | 1.0 s | 139.0 s | 28 | 28 | 3 |

Solution A's results come from three `verify.py` logs and a rerun of the four cases that hit verify.py's 180 s limit: with 800 s, `case_059` solved in 268.5 s and the other three ran past the limit. Solution A ran on a teammate's machine; Solution B's time is almost all generation on the API side.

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
