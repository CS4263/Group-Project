# Project Proposal

## 1. Problem Outline

This project studies one-day itinerary scheduling as a travelling salesman problem with time windows (TSPTW). Given user-selected points of interest (POIs), each with a visit duration and opening window, the solution returns a visiting order that begins and ends at the hotel. Every POI is visited once, except the hotel, with travel time between stops and total travel time minimized. Constraints include maximum travel time between POIs, visit-order preferences, and minimum rest time (which must be in one block). Waiting for a POI to open is allowed. Difficulty varies with the number of POIs, the tightness of each time window, and the number of constraints imposed.

Our thesis is that operational efficiency should be favored over absolute correctness only when a search no longer finishes within the time a user is willing to wait, and a safeguarded LLM still passes the adequacy bar set by a hill-climbing baseline.

## 2. Background Review Summary

Itinerary planning is studied as the Tourist Trip Design Problem (Gavalas et al., 2014), typically as orienteering with time windows, where places may be skipped; requiring every chosen place gives the TSPTW. GPT-4 reached a 0.6% final pass rate on TravelPlanner (Xie et al., 2024), and NATURAL PLAN accuracy fell as trip length increased (Zheng et al., 2024). Reasoning models find valid plans more often, but without guarantees (Corrêa et al., 2025). Among safeguards, checker feedback raised TravelPlanner results from 4.4% to 20.6% (Gundawar et al., 2024), while self-critique reduced graph-colouring accuracy from 16% to 2% (Stechly et al., 2025). Prior work mostly measures validity; we add optimality, infeasibility, and safeguard cost.

## 3. Proposed Methodology

### 3.1 Experimental Setup

Both solutions will run on the same 160 generated instances, and an independent checker will score every plan.

- 144 instances are solvable.
- They are generated across six combinations of:
  - 5, 10, or 15 POIs
  - each POI visit lasting either 30 minutes or 1 hour
  - cumulative constraint sets including:
    1. visiting each POI only within its time window
    2. ordering rules such as “visit A before B”
    3. maximum transport time for each leg
    4. minimum rest time
- The remaining 16 instances are designed to be unsolvable by introducing:
  - contradictory ordering rules
  - overlapping tight windows for multiple POIs
  - minimum travel time greater than 24 hours

### 3.2 Evaluation Tasks

We will:

1. Time the CSP solver as the instance size grows.
2. Run the plain LLM call three times per instance to measure solve rate, gap, latency, and failure types.
3. Add each of the five safeguards individually and then in combination, measuring gains in solve rate against extra LLM calls and latency.
4. Test both solutions on impossible requests to determine whether they report infeasibility or return an invalid plan.
5. Compare latency per valid plan to identify when the safeguarded LLM overtakes exact search and record what each solution had to change.

### 3.3 Success Metrics

For both solutions, we record:

- solve rate: the proportion of plans passing every constraint
- optimality gap: extra travel over the proven optimum
- latency: runtime to produce a valid plan

We resolve the trade-off in two stages:

- an approach must first reach adequate correctness
- only then is absolute correctness weighed against efficiency

The LLM passes at a setting if its solve rate and median gap match or exceed a hill-climbing baseline on the same instances. We will report, for each instance size, where that switch occurs and what each safeguard adds in calls and latency.

## 4. Benchmark

A hill-climbing baseline serves two roles:

- On large instances where the CSP solver has not finished, its best plan acts as the evaluation baseline for measuring gaps.
- Its solve rate and gap also set the adequacy bar for the LLM.

The baseline starts from a nearest-neighbour order and repeatedly swaps or relocates POIs, keeping any change that lowers travel time while adding a penalty for each violated window, ordering rule, or budget. It stops at a local optimum and restarts from random orders within the time limit. It can miss the optimum and cannot prove infeasibility.

## 5. Solution A: Exact CSP Solver

A backtracking CSP solver is used.

- Variables represent positions in the order and the position of the rest block.
- Domains are the POIs.
- Start times follow from the order.
- Constraints reflect the requirements specified above.

Forward checking prunes orders that can no longer meet a time window, and branch-and-bound with a minimum-spanning-tree bound prunes partial solutions that cannot beat the best plan found. Because neither pruning rule removes a better valid order, a completed search proves optimality or infeasibility.

## 6. Solution B: LLM-Based Planner

A single LLM call reads the instance as text and reasons step by step to produce a schedule. We expect failure modes including:

- invented or skipped POIs
- window violations
- arithmetic drift
- confident plans for infeasible requests

Five safeguards are tested singly and then stacked:

1. schema-constrained output
2. an independent rule-checker that withholds invalid plans
3. checker feedback with up to 5 retries
4. LLM self-verification (expected to hurt performance)
5. self-consistency over 5 runs, which returns an answer only if at least 3 of the 5 runs agree on the same visiting order, otherwise it abstains

The checker validates finished plans without searching, so the solutions remain separate; it restores soundness but not completeness or optimality. Risks are mapped to NIST AI 600-1 and IMDA’s generative AI governance framework.

We will benchmark with several models, including:

- Claude Opus 5.5
- ChatGPT Astra
- Gemini 3.1 Pro Extended

## 7. Division of Labour

- Zhao Rui: Classical AI (CSP), trade-off analysis (classical is better), unsolvable test-case generation
- Yu Zhen: Problem formulation, background literature, video planning and editing
- Ming Zhe: Trade-off analysis (LLM is better), responsible AI mapping and considerations
- Ming Xuan: Hill-climbing benchmark, solvable test-case generation
- Jonathan: LLM solution, safeguards, independent checker

## 8. Expected Contribution

This project compares exact optimization and generative AI planning under the same scheduling constraints and evaluation protocol. It quantifies when a safeguarded LLM is sufficiently reliable, when exact search remains necessary, and what safety mechanisms are worth their added runtime and call cost.
