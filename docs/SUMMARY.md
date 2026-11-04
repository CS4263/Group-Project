# Paper draft: Solution B, trade-off analysis, responsible AI and safeguards

Draft of three sections of the group report (LNCS, 5 page body limit for the whole paper; title page, references and appendices do not count). It covers Solution B (the LLM solution) and the comparison with Solution A (the CSP solver); Solution A's own methodology is described by its author.

**How to use this draft**

- Each paragraph carries a priority: **[P1]** must stay in the body, **[P2]** keep if space allows, **[P3]** move to the appendix or cut first. The body is written long on purpose so it can be cut to the page budget.
- Solution A's results on the 72 cases are in `docs/timing/csp_v2.csv`, built by `scripts/csp_logs_to_csv.py` from the `verify.py` logs and one rerun. Both solutions are compared under an 800 s limit per case.
- Section numbers assume the problem formulation and Solution A come first; renumber as needed.
- **Safeguard labels are renumbered for the paper** (S1 to S6, in pipeline order). The code, configs and `STATUS_v2.md` keep the old labels; the mapping is in Appendix A.
- Every number below comes from the saved runs: `scripts/paper_tables.py` rebuilds the tables in `docs/timing/llm/` from `results/`, and `scripts/plot_paper_figures.py` draws the figures in `docs/figures/paper/`.
- References were checked against arXiv and Crossref for title, authors and year. A venue is given only where one of the two records it; otherwise the arXiv preprint is cited.

---

## 3 Solution B: an LLM planner with self-contained safeguards

### 3.1 Design principle

**[P1]** Solution B gives the full instance to a large language model and asks it for the complete itinerary: which POIs go on which day, in what order, and every departure, arrival, start, end, rest and return time. No code builds, searches for, orders or repairs a plan, and the model is offered no tools, so it cannot write or run a solver. This satisfies the restriction against using the LLM as a wrapper for a classical algorithm (contrast program-aided approaches such as PAL [7], or LLM-to-solver translation [6]): the itinerary is the product of the model's own in-context reasoning, which is exactly what exposes the risks the safeguards target.

**[P1]** Every safeguard obeys one rule: **it may read only the instance and the LLM's own output.** The validity checker used for evaluation (`checker.py`) never runs inside the workflow, never feeds a verdict back, and is never used to retry, filter or withhold an answer. This rules out the strongest published planning methods, which put an external verifier or solver in the loop (LLM-Modulo [5], formal verification [6]); they would merge Solution A's role into Solution B. Our safeguards are therefore *intrinsic*: they reorganise how the same model checks its own work. The project does not require Solution B to be always correct, so a safeguard is judged by the risks it measurably reduces, not by whether it certifies validity.

### 3.2 Model, input and output

**[P1]** All results use `claude-sonnet-5-5` at low reasoning effort through the Claude API, one call at a time (concurrent calls distort latency). Low effort was chosen after earlier tests: at maximum effort a single call was still reasoning after 10 minutes where low effort answered in 25 s, and an alternative model (DeepSeek Flash) wrote 4 to 7 times more tokens and falsely claimed infeasibility; it was dropped (Appendix H).

**[P2]** The prompt (version `v6`) states the ten rules in plain language, including the two that make this problem unforgiving: *no waiting* (a visit starts exactly on arrival, which must be at or after opening) and *no lingering* (leave as soon as the visit ends). The instance is rendered for reading rather than as raw JSON: labelled travel rows, and for each POI and day its window and *latest start* (close minus duration), plus one worked example (Appendix B). The generator's instance id is removed because it encodes the tier and constraint class.

**[P2]** Output is constrained by a JSON schema enforced by the API, so every answer parses into the itinerary format or into an infeasibility claim with `reason`, `conflict_pois`, `proof_kind` and `proven`. Structured output is part of the base solution, not a safeguard: it removes format failures but says nothing about whether the content is right.

### 3.3 Workflow

**[P1]** The final workflow (Fig. A1) is generation followed by three safeguards, each with at most one corrective call:

1. **Generation**: one call returns a plan or an infeasibility claim.
2. **S1 evidence-gated infeasibility**: a claim without `proven = true` and one of six named proof kinds triggers one retry that shows the model its own reason and asks for a complete itinerary.
3. **S5 factored duration check**: the model copies each POI's listed duration, writes the visit's end minus start, and marks whether they match. Any mismatch triggers one fix call carrying the model's own mismatch lines.
4. **S6 temporal consistency check**: the model copies each visit's required duration and that day's opening hours, computes the implied start (end minus duration), and judges whether it equals the scheduled start and whether the visit fits its window. Any flag triggers one full-plan repair.

**[P2]** The normal path is three calls (generation, S5 check, S6 check); the maximum is six. Code only assembles source values into the check prompts and routes the model's Boolean flags: it never compares a time or a duration itself. A check that fails to parse leaves the plan unchanged, and a repair that is not a plan keeps the previous plan. Three further safeguards were built, evaluated and rejected (S2 whole-plan review, S3 recheck and abstain, S4 worked times; Sect. 5.3).

### 3.4 Evaluation protocol

**[P1]** The 72 cases (3 graph types, clustered, corner and uniform, by 6 sizes by 4 constraint classes; 5 to 7 days, 45 to 56 POIs) are all solvable. Each answer is scored offline by the checker against every rule. Outcomes are reported separately as valid, invalid, abstained or false infeasible; a withheld answer is never counted as solved. Each case was run once per configuration, because the budget was spent on breadth of safeguards rather than repeats; this is the main statistical limitation (Sect. 5.4).

**[P1]** Two kinds of measurement are kept apart. A safeguard that changes the first call (a prompt change) can only be compared *across runs*, where generation variability is large: the identical `v6` first call produced 20 valid plans of 24 in one run and 23 in another. A safeguard that acts after the first call is measured *within a run*: every call is saved, so the plan it received and the plan it passed on are both scored on the same case. This within-run ledger (334 safeguard steps over 12 runs, Table A3) isolates each safeguard's effect from generation noise, and is the main evidence in Sect. 5.

**[P2]** For the S6 development replay, the case selection rule and SHA256 hashes of the six source plans were recorded before any API call, so the replay could not be tuned to its outcome.

---

## 4 Trade-off analysis

**[P1]** We compare the two solutions on all 72 cases under one rule: **each has 800 s per case**, and a case past that is a timeout. Solution A is the improved CSP solver, run once per case through `verify.py`, which checks every plan with its own rule code. Solution B is the final stack, run once per case through the API; it ran without a limit, so its 4 cases over 800 s are counted as timeouts afterwards. The axes are correctness and how failure shows itself, speed, what drives the time, predictability, and cost (Table A6, Fig. A7).

### 4.1 Correctness, and the visibility of failure

**[P1]** Solution A was valid on **69 of 72** cases and timed out on 3; it returned no invalid plan. Solution B was valid on **65 of 72** (90.3%): 3 invalid plans and 4 timeouts, with no abstentions and no false infeasibility claims. The gap is not only a rate: it is a difference in how failure presents itself.

**[P1]** All 3 of Solution A's failures are visible: no answer within the limit. Of Solution B's 7 failures, 4 are visible too (two generations ran to the 128,000 output token ceiling, two other cases ran past 800 s), but 3 are **silent**: well-formed itineraries that look exactly like the valid ones (a visit starting before the traveller arrives, a one-minute wait, and two closing-time violations introduced by a repair). A user receiving one of the 68 plans Solution B returned within the limit faces a 3 in 68 (4.4%) chance that it is invalid, with no signal telling which, because the project forbids an external checker inside Solution B. This asymmetry, silent wrong answers against visible non-answers, is the central correctness trade-off, and it is why Sect. 5 judges safeguards by what they make visible as well as what they fix.

**[P1]** The two fail on different cases. Solution A solved every one of Solution B's 7 failures (in 0.26 s to 319 s), and Solution B returned valid plans for all 3 of Solution A's timeouts (in 96 s, 230 s and 320 s). **No case failed under both.** Per-case times are only loosely related (Spearman +0.41), so a case that is slow for search is not reliably slow for the LLM: the two paradigms find different instances hard.

**[P2]** Solution B's remaining errors are concentrated in arithmetic the model does in its hidden reasoning. Across all 288 first plans on the v2 cases, 33 were not valid; the most common violations were arriving or starting before opening (9 and 8, usually together), wrong visit durations (7), times that do not add up from travel (6), missing POIs (6) and visits ending after closing (5) (Table A5). None is a hard combinatorial failure: the model finds a feasible structure and then miscopies or misadds a number in it.

### 4.2 Speed

**[P1]** Solution A is faster on almost every case. Its median is **2.66 s** against Solution B's **190.4 s**; 31 cases solve in under 1 s and 43 in under 10 s, while Solution B never answered in under 76 s. On the 62 cases both solved, Solution B took a median of 111 times as long. Over all 72 cases, counting timeouts at 800 s, Solution A used 6,342 s and Solution B 18,629 s.

**[P1]** Solution B was first with a valid answer on **7 of 72** cases (Table A6): four where the search ran long (`case_011` 334 s against 118 s, `case_024` 212 s against 141 s, `case_038` 444 s against 195 s, `case_039` 275 s against 172 s) and the three Solution A timeouts. Its value is therefore not speed in general but a bounded time on the cases where search blows up: Solution A's time is bimodal, with 19 cases over 60 s, while half of Solution B's valid answers took between 125 s and 278 s, whatever the case, and its slowest took 796 s.

**[P1]** Window slack does not favour the LLM. Against the earlier, slower solver, wide windows (W of 130 and over) were Solution B's strongest band. Against the improved solver both get faster as windows widen, Solution A far more (median 28.7 s under W = 80, 1.0 s at 130 and over; Solution B 278 s and 139 s), and the 3 wide-window wins are all Solution A timeouts rather than cases where the LLM was simply quicker.

### 4.3 What drives each solution's time

**[P1]** Solution B's planning time is almost exactly a linear function of how many tokens it generates: **7.33 s per 1,000 output tokens, Pearson r = 0.997** over the 70 completed planning calls (Fig. A6). Latency is therefore not a property of a state space, as it is for search, but of how long the model chooses to deliberate. Planning calls ranged from 0.8k to 122k output tokens (median 22.6k). The floor matters: writing a full itinerary for 45 to 56 POIs costs tens of thousands of tokens, which is why Solution B cannot compete on the many cases Solution A solves in under a second.

**[P1]** What drives that length is unclear. On the 24 clustered cases, tokens fell with window slack W (Spearman -0.66) and barely followed size (-0.10), which pointed to slack as the driver. But in that set W was chosen per size and rose with it (W against total POIs +0.70), so the two were confounded. In corner and uniform, where W and size are close to independent (+0.06 and +0.19), the slack effect almost vanishes (-0.06 corner, -0.30 uniform) and size shows a weak positive effect (+0.39, +0.24) (Fig. A5). Pooled, tokens correlate -0.36 with W and +0.16 with size. We do not claim slack as the cause of LLM speed; a controlled sweep varying only W on fixed instances remains future work.

**[P2]** Solution A's time also follows size and slack only weakly over the whole set (Spearman +0.27 with total POIs, -0.27 with W), with the clearest pattern on corner (+0.58 and -0.52). The cases were chosen so that the *earlier* solver's time rose with size; the improved solver is faster on 23 of the 24 clustered cases (median 0.83 s against 211 s) and no longer shows that rise, so the set is not a random sample for either solution.

### 4.4 Predictability

**[P1]** Both solutions have heavy tails, in different places. Solution B's time per case has a median of 190 s, a 90th percentile of 562 s and 4 cases past 800 s; the corner set was markedly slower (median 231 s against 146 s uniform and 158 s clustered), driven by long generations including the two that hit the token ceiling. The slowest case, `case_046` (1,013 s), was also invalid: long deliberation is not a sign of a correct answer, and `case_072` would have been valid with 8 more seconds. Solution A's tail is the search itself: 3 cases did not finish in 800 s. Solution B's answers also vary across repetitions, while Solution A has no random element and returns the same plan each time: the same prompt on the same 24 cases gave 20 and 23 valid first plans in two runs, and any single configuration's valid count moved by 1 to 3 cases from noise alone. Solution A was run once per case, so its timing spread is not measured here.

### 4.5 Cost of correctness inside Solution B

**[P1]** The safeguards do not come free. Over the 72 cases, the three safeguards took 2,197 s of 19,059 s of model-call time (**11.5%**) and turned 5 invalid or unanswered first plans into valid answers, without breaking any valid plan; that is about 440 s of checking per recovered plan. The cost is paid on every case, while the benefit fell on 5. Under the 800 s limit the final stack spent 287 s per valid answer, against Solution A's 92 s (6,342 s over 69). In tokens, Solution B used 2.71M input and 2.78M output tokens; Solution A has no per-call cost beyond local compute.

**[P2]** Across the configurations tried on the clustered cases, valid answers did not rise with spend (Fig. A3). The simplest safeguarded configuration (S1 only) matched the final stack's 23 of 24 at almost the same total time (1.43 h against 1.44 h), and the most expensive one (S1 + S2 + S5, 1.70 h) returned only 19. On clustered the final stack's checks fired zero times; its value only appeared on the corner and uniform sets, which is a warning against selecting safeguards on one case family.

**[P3]** Historical evidence on an earlier, harder case set (Appendix H) shows the same complementarity at its sharpest: on 20 tightly constrained cases the then-current CSP solver timed out on 19 at 600 s, while the LLM with S1 and later safeguards returned 17 to 20 valid plans, with median times of 107 to 122 s. That solver has since been improved, so this result is context, not a claim about the current Solution A.

---

## 5 Responsible AI and safeguards

### 5.1 Risks identified in Solution B

**[P1]** We identified the risks from the model's actual failures on our cases, not from a generic list. Each risk below is observed in our data (Table A5, Table A3):

| Risk | Observed evidence | Why it is subtle |
|---|---|---|
| R1 Unsupported infeasibility | Earlier case set: 12 of 20 solvable cases falsely declared impossible after 9 to 15 s, citing rough capacity estimates the model itself called unproven | A refusal looks cautious, so it reads as responsible while denying a valid answer |
| R2 Silent constraint violation | 33 of 288 first plans invalid; wrong durations, arrival and window arithmetic, missing POIs | Output is well formed and confident; nothing marks the bad number |
| R3 Verifier hallucination | A whole-plan self review reported one more day than the plan had (for example "7 day entries" in a 6 day plan) and "fixed" it into a plan of one day or none (8 of the 9 plans it damaged) | The critique is fluent and specific, so it is trusted |
| R4 Repair-induced regression | An S6 repair removed one opening violation and introduced two closing violations | A fix call can trade an error for a new one, with nothing checking the result |
| R5 Unfaithful reasoning trace | With every sum written out, 1,231 of 1,232 stops were arithmetically correct; the one error was a miscopied input, and the review passed it with the trace in plain sight | Visible reasoning creates an impression of auditability it does not deliver [18,19] |
| R6 Runaway generation | Two planning calls ran to the 128k token ceiling (about 900 s each) and produced nothing | Cost and energy are spent with no answer; no in-loop signal predicts it |
| R7 Non-reproducibility | Identical first call: 20 vs 23 valid of 24 in two runs | Single-run comparisons can mislead safeguard selection |
| R8 Over-trust in returned plans | 3 of the 68 plans returned within the 800 s limit invalid, with no warning | Automation bias: users tend to accept automated output and stop checking [26] |

**[P2]** Two deployment risks are outside the measured runs but shape the design. Every call sends the full instance to a third-party API; a real trip planner would be sending a person's locations and schedule, so data minimisation and provider terms matter (our instances are synthetic). And the safeguards are evaluated on instances whose windows were selected using the CSP solver's run time, so their reliability on naturally occurring instances is not established. These map onto the *valid and reliable*, *safe* and *privacy-enhanced* characteristics of the NIST AI Risk Management Framework [27].

### 5.2 Safeguards and the research behind them

**[P1]** Because external verification is ruled out, each safeguard adapts a technique from the self-verification and abstention literature to work only from the instance and the model's own output. The adaptations are ours; we do not claim that any of them reproduces a published result.

**[P1]** **S1 Evidence-gated infeasibility with one retry (R1).** The prompt requires every infeasibility claim to name one of six proof kinds (for example an ordering cycle, or a window too short for the visit) and to set `proven` only if every step can be checked against the instance; an estimate or a failed search is explicitly not a proof. An unproven claim triggers one retry. *Basis:* the abstention literature argues that an LLM should withhold an answer only when it has grounds to [8], and that models can partly report their own confidence [9], although verbalised confidence is often overconfident [10]. Retrying when the model's own signal shows low confidence follows active, confidence-triggered generation [11]. We use a *structured* signal (a named proof kind plus a Boolean) rather than free-form confidence, so the gate reads a field, not a tone. *Evidence:* on the earlier hard set, false infeasibility fell from 12 of 20 to 0 of 20 and valid plans rose from 6 to 18 and 19 in two runs, while all 16 genuinely impossible cases were still correctly declared impossible with a named proof (Appendix H). On the v2 cases it fired once (`case_039`), converting an unproven claim into a valid plan. *Limit:* the gate protects only where it sits; in one run a later review step (S2) turned an invalid plan into a false infeasibility claim after the gate had passed.

**[P1]** **S5 Factored duration check (R2).** One narrow call: the model sees only the POI durations and the plan's visits, listed in POI order rather than day order so each visit sits next to its POI, and for each visit copies the listed duration, writes end minus start, then judges the match (the schema fixes that order). *Basis:* Chain-of-Verification [20] shows that answering verification questions independently, without the full draft in view, reduces errors that a joint review repeats; deductive verification of chain-of-thought [22] similarly checks one step at a time; and long-context retrieval is least reliable for information buried mid-context [23], which motivates putting each lookup next to its value. *Evidence:* over 134 checks it detected 3 of 4 in-scope duration errors in full runs and 2 of 2 in a replay on saved failures (5 of 6 overall). Every detected duration error was corrected; 4 of the 5 plans became fully valid, and the fifth kept a separate closing violation. It raised 1 false alarm on 120 valid plans (0.8%), which was harmless.

**[P1]** **S6 Temporal consistency check (R2).** The model copies each visit's duration and opening hours, computes the implied start backwards (end minus duration), compares it with the scheduled start, and judges the window boundaries. *Basis:* backward verification, where the model re-derives a condition from its own conclusion [21], combined with CoVe-style factoring [20]. The backward step makes a duration error and a window error visible from a different direction than S5's forward subtraction. *Evidence:* in full runs it detected 3 of 3 in-scope window errors and repaired 2 fully; in the pre-registered replay it caught 1 of 2 (it missed a closing violation despite copying both numbers correctly). False alarms: 1 of 64 valid plans (1.6%), caused by its own subtraction slip (572 minus 30 written as 512), harmless.

**[P2]** **Rejected safeguards.**

- **S2 Whole-plan self review (Self-Refine [12]):** the model reviews its entire plan and returns a verdict and a revision. *Evidence against it:* over 120 reviews it fixed 5 invalid plans but turned 9 valid plans invalid, and turned 1 invalid plan into a false infeasibility claim (Fig. A2). Damage concentrated in the API runs, where reviews repeatedly hallucinated an extra day (R3); we did not isolate why the API runs differed from the CLI runs. This matches the finding that intrinsic self-correction without external feedback often degrades correct answers [13,14,15].
- **S3 Recheck and abstain:** a second review of any plan the first review called incorrect, withholding the answer if it is still called incorrect (selective prediction [8]). It withheld 6 invalid answers and 1 valid one, but all 6 invalid answers were S2's own damage: S3 mostly cleaned up after another safeguard. With S2 and S3 together, valid answers fell from 22 first plans to 18 final answers in one run.
- **S4 Worked times in the answer (scratchpads [16], chain of thought [17]):** every stop writes its travel, arrival, start, duration and end. It did not reduce time arithmetic errors, cost 19% more output tokens, and showed that a correct trace can hide a wrong input (R5).

### 5.3 Evaluation of the deployed safeguards

**[P1]** Fig. A2 and Table A3 pool every within-run safeguard step on the v2 cases. The contrast between the kept and rejected safeguards is the main result:

| Safeguard | Steps | Invalid to valid | Valid to invalid | In-scope errors caught | False alarms on valid plans |
|---|---:|---:|---:|---:|---:|
| S1 proof gate + retry | 1 | 1 | 0 | 1 of 1 | 0 |
| S2 whole-plan review (rejected) | 120 | 5 | 9 (and 1 invalid plan to a false claim) | 8 of 11 | 14 of 109 |
| S3 recheck and abstain (rejected) | 9 | 0 (6 withheld) | 0 (1 withheld) | | |
| S5 factored duration | 134 | 2 | 0 | 3 of 4 | 1 of 120 |
| S6 temporal check | 70 | 2 | 0 | 3 of 3 | 1 of 64 |

**[P1]** The narrow checks are precise: their false alarm rates are about 1%, and none of their false alarms changed a valid plan, because the repair call received the plan and returned it unchanged. The broad review is not: it flags 13% of valid plans (14 of 109) and damages 9 of the 14 it flags. The difference is consistent with the literature's distinction between factored and joint verification [20], and is the reason the final stack keeps S5 and S6 and drops S2 and S3.

**[P1]** On all 72 cases the final stack turned 61 valid first plans into 66 valid answers (S1 +1, S5 +2, S6 +2) and broke none; 65 of them arrived within the 800 s limit (`case_072` took 807 s). The six invalid or missing answers show where the safeguards stop: two runaway generations (R6), which no post-generation check can recover; one arrival error and one one-minute wait from travel arithmetic, which neither check reads; one missing POI (coverage); and one repair that introduced new violations (R4).

### 5.4 Critical analysis and limitations

**[P1]** *The verifier shares the generator's blind spots.* All checks use the same model as the generator. The S6 miss on `case_011` copied the correct close time and still judged a late end as within the window; the S5 miss on `case_003` read a 30 minute visit as 60. Factoring makes such errors rarer, but it cannot make them independent: there is no external ground truth in the loop, by design. A safeguard here reduces risk; it never certifies a plan, and the paper should not describe any Solution B answer as verified.

**[P1]** *Narrow checks buy precision with coverage.* S5 and S6 are precise because they look at very little. The four silent failures all fell outside their scope (travel-derived arrival, waiting, coverage, and the repair's own new error). Each further class of error needs its own narrow check, at roughly 8 s (S5) to 18 s (S6) of median check time per case, so the cost of coverage grows linearly with the number of error classes guarded.

**[P1]** *Repairs are unverified.* A flagged plan gets one repair, and the repaired plan is not checked again. This bounds cost and avoids the loops in which self-review damages plans, but it lets a repair introduce errors (`case_053`). Re-running the same narrow check on the repair would close part of this gap at the cost of one more call per flagged plan.

**[P2]** *Selection on a development set.* The safeguards were designed and selected on the clustered cases, where the final stack's checks never fired; their benefit appeared only on corner and uniform. Six failed plans were also used as targeted replays. This is honest development evidence, not an independent test, and the effect sizes rest on single runs per case: 5 repairs in 72 cases is a small count. Repeat runs, which we did not perform, are needed for confidence intervals.

**[P2]** *Abstention is a design choice, not a safeguard result.* The rejected S3 shows the trade-off: withholding answers can remove invalid plans from a user's view, but here it mostly withheld damage that another safeguard had caused, and it withheld one valid plan. Given automation bias [26], a visible abstention is preferable to a silent invalid answer, but only if the abstention is triggered by a reliable signal; our self-review verdicts were not reliable enough.

**[P2]** *Runaway generation needs a budget, not a check.* The two truncated calls spent about 30 minutes and 256k output tokens and returned nothing. A per-call token or time budget with an explicit "no answer" result would turn this silent cost into a visible abstention; we did not implement one because any budget also cuts off some valid long answers (the longest valid generation used 122k tokens).

**[P3]** *What a stronger safeguard would need.* The published methods that substantially improve LLM planning correctness [5,6,1] all use an external verifier. Within the project's rules, the remaining options are best-of-N sampling with the model as its own judge [24], which multiplies cost, and allocating more checking only to cases the model itself marks as hard [25]. Neither was tested.

---

## References

1. Xie, J., Zhang, K., Chen, J., et al.: TravelPlanner: A benchmark for real-world planning with language agents. In: ICML 2024. arXiv:2402.01622
2. Zheng, H.S., Mishra, S., Zhang, H., et al.: NATURAL PLAN: Benchmarking LLMs on natural language planning. arXiv:2406.04520 (2024)
3. Valmeekam, K., Marquez, M., Olmo, A., et al.: PlanBench: An extensible benchmark for evaluating large language models on planning and reasoning about change. In: NeurIPS 2023 Datasets and Benchmarks Track. arXiv:2206.10498
4. Valmeekam, K., Marquez, M., Sreedharan, S., Kambhampati, S.: On the planning abilities of large language models: A critical investigation. In: NeurIPS 2023. arXiv:2305.15771
5. Kambhampati, S., Valmeekam, K., Guan, L., et al.: LLMs can't plan, but can help planning in LLM-Modulo frameworks. In: ICML 2024, PMLR 235. arXiv:2402.01817
6. Hao, Y., Chen, Y., Zhang, Y., et al.: Large language models can solve real-world planning rigorously with formal verification tools. In: NAACL 2025. doi:10.18653/v1/2025.naacl-long.176
7. Gao, L., Madaan, A., Zhou, S., et al.: PAL: Program-aided language models. arXiv:2211.10435 (2022)
8. Wen, B., Yao, J., Feng, S., et al.: Know your limits: A survey of abstention in large language models. TACL (2024). arXiv:2407.18418
9. Kadavath, S., Conerly, T., Askell, A., et al.: Language models (mostly) know what they know. arXiv:2207.05221 (2022)
10. Xiong, M., Hu, Z., Lu, X., et al.: Can LLMs express their uncertainty? An empirical evaluation of confidence elicitation in LLMs. In: ICLR 2024. arXiv:2306.13063
11. Jiang, Z., Xu, F.F., Gao, L., et al.: Active retrieval augmented generation. In: EMNLP 2023. arXiv:2305.06983
12. Madaan, A., Tandon, N., Gupta, P., et al.: Self-Refine: Iterative refinement with self-feedback. In: Advances in Neural Information Processing Systems 36 (2023). arXiv:2303.17651
13. Huang, J., Chen, X., Mishra, S., et al.: Large language models cannot self-correct reasoning yet. In: ICLR 2024. arXiv:2310.01798
14. Stechly, K., Valmeekam, K., Kambhampati, S.: On the self-verification limitations of large language models on reasoning and planning tasks. arXiv:2402.08115 (2024)
15. Kamoi, R., Zhang, Y., Zhang, N., et al.: When can LLMs actually correct their own mistakes? A critical survey of self-correction of LLMs. TACL 12, 1417-1440 (2024). arXiv:2406.01297
16. Nye, M., Andreassen, A.J., Gur-Ari, G., et al.: Show your work: Scratchpads for intermediate computation with language models. arXiv:2112.00114 (2021)
17. Wei, J., Wang, X., Schuurmans, D., et al.: Chain-of-thought prompting elicits reasoning in large language models. arXiv:2201.11903 (2022)
18. Turpin, M., Michael, J., Perez, E., et al.: Language models don't always say what they think: Unfaithful explanations in chain-of-thought prompting. In: NeurIPS 2023. arXiv:2305.04388
19. Lanham, T., Chen, A., Radhakrishnan, A., et al.: Measuring faithfulness in chain-of-thought reasoning. arXiv:2307.13702 (2023)
20. Dhuliawala, S., Komeili, M., Xu, J., et al.: Chain-of-Verification reduces hallucination in large language models. In: Findings of ACL 2024. doi:10.18653/v1/2024.findings-acl.212
21. Weng, Y., Zhu, M., Xia, F., et al.: Large language models are better reasoners with self-verification. In: Findings of EMNLP 2023. arXiv:2212.09561
22. Ling, Z., Fang, Y., Li, X., et al.: Deductive verification of chain-of-thought reasoning. In: NeurIPS 2023. arXiv:2306.03872
23. Liu, N.F., Lin, K., Hewitt, J., et al.: Lost in the middle: How language models use long contexts. TACL (2024). arXiv:2307.03172
24. Wang, X., Wei, J., Schuurmans, D., et al.: Self-consistency improves chain of thought reasoning in language models. In: ICLR 2023. arXiv:2203.11171
25. Snell, C., Lee, J., Xu, K., et al.: Scaling LLM test-time compute optimally can be more effective than scaling model parameters. arXiv:2408.03314 (2024)
26. Goddard, K., et al.: Automation bias: A systematic review of frequency, effect mediators, and mitigators. Journal of the American Medical Informatics Association (2012). doi:10.1136/amiajnl-2011-000089
27. Tabassi, E.: Artificial Intelligence Risk Management Framework (AI RMF 1.0). NIST AI 100-1 (2023). doi:10.6028/NIST.AI.100-1

---

## Appendix

### A. Safeguard labels

The paper numbers safeguards in pipeline order. The code, configs, saved results and `STATUS_v2.md` keep the labels from development:

| Paper | Development label | Safeguard | Config that adds it | Status |
|---|---|---|---|---|
| S1 | S1 + S2 | Proof rule and unproven-claim retry | `schema_proof`, prompt `v6` | Kept |
| S2 | S4 | Whole-plan self review | `schema_proof_verify` | Rejected |
| S3 | S7 | Recheck of flagged plans, abstain if still flagged | `schema_proof_verify_recheck` | Rejected |
| S4 | S8 | Worked times written in the answer | prompt `v11` | Rejected |
| S5 | S9 | Factored duration check and one fix | `schema_proof_durations` | Kept |
| S6 | S10 | Temporal consistency check and one repair | `schema_proof_durations_temporal` | Kept |

Development labels S3, S5 and S6 (a pre-answer audit, a pruned travel table and a duration field) were tested only on earlier case sets and are not part of this paper; they are recorded in `docs/STATUS_v0.md`.

**Final stack:** Base + S1 + S5 + S6, config `schema_proof_durations_temporal`, prompt `v6`, `claude-sonnet-5-5`, low effort, Claude API.

### B. Prompt excerpts

The rules as the model sees them (prompt `v6`, abridged):

> 3. No waiting: arrival time = departure time of the previous stop + travel minutes. The visit starts exactly on arrival, and arrival must be at or after the POI's open time.
> 4. A visit lasts exactly the POI's duration and must end at or before its close time.
> 5. No lingering: leave each POI as soon as the visit ends. The only flexible pauses on a day are the hotel departure time and, when min_rest is set, one rest block.

The S1 proof rule (excerpt):

> Answer "infeasible" only with a proof, and name its kind in proof_kind: always_closed, window_too_short, window_clash, ordering_cycle, ordering_vs_hours, capacity_bound [...] Words like "about", "roughly" or "looks too tight" mean it is an estimate, not a proof. Set proven to true only if every step of the reason can be checked against the instance. An estimate or a failed search is not a proof.

The S5 check asks, for each visit listed in POI order: copy the listed duration, write end minus start, then mark whether they match. The S6 check asks, for each visit: copy the duration and that day's open and close, compute `implied_start = end - listed_duration`, then judge `duration_matches` and `window_matches`. The full prompt text is in `llm_solution/prompts.py` (`duration_check_prompt`, `temporal_check_prompt`).

### C. Figures

All figures are in `docs/figures/paper/` as PNG and PDF.

**Fig. A1.** Solution B's final workflow. The checker scores saved answers offline and is never called inside the workflow.

![Fig. A1](figures/paper/fig_pipeline.png)

**Fig. A2.** Within-run effect of each safeguard, pooled over all v2 runs. Each step scores the same plan before and after the safeguard.

![Fig. A2](figures/paper/fig_safeguard_ledger.png)

**Fig. A3.** Valid answers against total model-call time for every configuration run on the 24 clustered cases, one run each.

![Fig. A3](figures/paper/fig_configs.png)

**Fig. A4.** Final stack: workflow time for each of the 72 cases, by graph type. Hollow markers are invalid answers; crosses are generations cut off at the token ceiling.

![Fig. A4](figures/paper/fig_final_times.png)

**Fig. A5.** Planning output tokens against window slack W and against total POIs, final stack, truncated calls excluded.

![Fig. A5](figures/paper/fig_tokens_slack_size.png)

**Fig. A6.** Planning call time against planning output tokens: 7.33 s per 1k tokens, r = 0.997.

![Fig. A6](figures/paper/fig_latency_tokens.png)

**Fig. A7.** Per-case time of Solution B (final stack) against Solution A, log scales. Below the diagonal Solution B answered first; arrows mark Solution A's timeouts at 800 s; hollow markers are invalid LLM answers.

![Fig. A7](figures/paper/fig_llm_vs_csp.png)

### D. Results tables

**Table A1. Every v2 run** (one run per case; from `docs/timing/llm/runs_v2.csv`). Paper labels; CLI runs include a few seconds of CLI startup per call.

| Run | Cases | Valid | Invalid | Withheld | False infeasible | Median s | Max s | Model-call s | Input / output tokens |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Base, CLI | clustered | 21 | 3 | 0 | 0 | 161.9 | 562.7 | 5,056.1 | 502k / 697k |
| S1 + S2, CLI | clustered | 22 | 2 | 0 | 0 | 136.8 | 658.5 | 5,162.8 | 1,063k / 741k |
| S1 + S2 + S3, CLI | clustered | 22 | 1 | 1 | 0 | 154.6 | 410.1 | 4,454.9 | 1,113k / 629k |
| S1 + S2 + S3 + S4, CLI | clustered | 23 | 1 | 0 | 0 | 164.9 | 658.8 | 4,992.1 | 1,240k / 747k |
| Base, API | clustered | 20 | 4 | 0 | 0 | 124.0 | 897.6 | 4,799.9 | 501k / 656k |
| S1, API | clustered | 23 | 1 | 0 | 0 | 196.1 | 636.4 | 5,146.9 | 512k / 712k |
| S1 + S2 + S3 + S5, API | clustered | 18 | 0 | 6 | 0 | 181.7 | 514.7 | 5,152.0 | 1,276k / 733k |
| S1 + S2 + S5, API | clustered | 19 | 4 | 0 | 1 | 184.6 | 812.9 | 6,129.7 | 1,116k / 849k |
| S1 + S5, API | clustered | 21 | 3 | 0 | 0 | 140.1 | 979.5 | 6,035.8 | 605k / 827k |
| **Final (S1 + S5 + S6), API** | clustered | 23 | 1 | 0 | 0 | 157.6 | 606.6 | 5,189.8 | 856k / 761k |
| **Final (S1 + S5 + S6), API** | corner | 20 | 4 | 0 | 0 | 231.3 | 1,012.8 | 8,840.3 | 885k / 1,264k |
| **Final (S1 + S5 + S6), API** | uniform | 23 | 1 | 0 | 0 | 145.7 | 807.1 | 5,028.8 | 967k / 751k |
| **Final, all 72** | all | **66** | **6** | 0 | 0 | 190.4 | 1,012.8 | 19,058.8 | 2,708k / 2,776k |

**Table A2. Final stack by graph type.**

| | Clustered | Corner | Uniform | All 72 |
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

**Table A6. Solution A against Solution B on all 72 cases**, 800 s limit per case, 1 run each (`docs/timing/csp_v2.csv`, `docs/timing/llm/final_stack_cases.csv`).

| | Solution A, CSP | Solution B, final stack |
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
| `case_011` | clustered 5x10 c | 108 | 334.3 s | 118.4 s |
| `case_024` | clustered 7x8 d | 120 | 212.5 s | 141.1 s |
| `case_038` | corner 6x9 b | 69 | 443.5 s | 195.3 s |
| `case_039` | corner 6x9 c | 67 | 275.0 s | 172.1 s |
| `case_054` | uniform 6x8 b | 135 | timeout | 230.0 s |
| `case_055` | uniform 6x8 c | 131 | timeout | 96.0 s |
| `case_067` | uniform 5x11 c | 223 | timeout | 320.2 s |

The 7 cases where Solution B returned a valid answer first.

| W | Cases | Solution A median | Solution B median | A valid | B valid | B first and valid |
|---|---:|---:|---:|---:|---:|---:|
| Under 80 | 11 | 28.7 s | 278.2 s | 11 | 9 | 2 |
| 80 to under 130 | 30 | 2.6 s | 216.4 s | 30 | 28 | 2 |
| 130 and over | 31 | 1.0 s | 139.0 s | 28 | 28 | 3 |

Solution A's results come from three `verify.py` logs and a rerun of the four cases that hit verify.py's 180 s limit: with 800 s, `case_059` solved in 268.5 s and the other three ran past the limit. Solution A ran on a teammate's machine; Solution B's time is almost all generation on the API side.

**Table A3. Safeguard ledger, every non-trivial step** (from `docs/timing/llm/safeguard_ledger.csv`; steps that passed a valid plan unchanged are omitted).

| Run | Case | Safeguard | Before | After | Result |
|---|---|---|---|---|---|
| S1 + S2, CLI | 003 | S2 | missing POI | missing POI | flagged, not fixed |
| S1 + S2, CLI | 007 | S2 | time mismatch | valid | fixed |
| S1 + S2, CLI | 015 | S2 | window close | window close | missed |
| S1 + S2, CLI | 020 | S2 | early arrival | valid | fixed |
| S1 + S2 + S3, CLI | 007 | S2 | duration | duration | missed |
| S1 + S2 + S3, CLI | 021 | S2, then S3 | valid | time mismatch, then withheld | damaged, withheld |
| S1 + S2 + S3 + S4, CLI | 010 | S2 | duration | duration | missed |
| S1 + S2 + S3 + S5, API | 005, 006, 007, 013, 015 | S2, then S3 | valid | wrong day count, then withheld | damaged, withheld |
| S1 + S2 + S3 + S5, API | 008 | S2, then S3 | valid | valid, then withheld | withheld valid |
| S1 + S2 + S3 + S5, API | 019 | S2 | early arrival | valid | fixed |
| S1 + S2 + S3 + S5, API | 024 | S2 | window close | valid | fixed |
| S1 + S2 + S5, API | 001 | S2 | missing POI | valid | fixed |
| S1 + S2 + S5, API | 003 | S2, then S5 | duration, missing POI | unchanged | S2 not fixed; S5 missed |
| S1 + S2 + S5, API | 005, 006, 023 | S2 | valid | wrong day count | damaged |
| S1 + S2 + S5, API | 015 | S2 | missing POI, window close | infeasibility claim | turned into a false claim |
| S1 + S2 + S5, API | 013, 014, 019, 021 | S2 | valid | valid | harmless false alarm |
| S1 + S5, API | 017 | S5 | duration, window close | window close | duration fixed, other error left |
| S1 + S5, API | 019 | S5 | early arrival | early arrival | out of scope |
| Final, API | 016 | S5, S6 | waiting | waiting | out of scope |
| Final, API | 028 | S6 | early arrival | valid | fixed |
| Final, API | 032 | S5 | duration | valid | fixed |
| Final, API | 035 | S5, S6 | time mismatch | time mismatch | out of scope |
| Final, API | 039 | S1 | unproven claim | valid | retried into valid |
| Final, API | 046 | S5, S6 | missing POI | missing POI | out of scope |
| Final, API | 051 | S5 | duration | valid | fixed |
| Final, API | 053 | S6 | early arrival | two window close | repair introduced errors |
| Final, API | 054 | S6 | early arrival | valid | fixed |
| Final, API | 063 | S5 | valid | valid | harmless false alarm |
| Final, API | 069 | S6 | valid | valid | harmless false alarm |

**Table A4. Targeted replays on saved plans** (no new generation, so the exact failure is retested).

| Replay | Plan | Result |
|---|---|---|
| S5 | `case_010`, P16 visit 30 min, required 60 | flagged P16; fix made the plan valid |
| S5 | `case_007`, P45 visit 30 min, required 60 | flagged P45; fix made the plan valid |
| S5 | `case_010`, valid control | no flag |
| S6 | `case_011`, P10 ends 772, closes 752 | missed: copied both values, judged the window valid |
| S6 | `case_016`, P54 starts 696, opens 698 | flagged; repair fixed the opening error, a separate travel error remained |
| S6 | `case_003`, `case_004`, `case_017`, `case_018`, valid controls | no flags |

The S6 replay sample was fixed by a written rule, with source hashes recorded, before any API call (`results/cases_v2/replay_temporal_check_six/selection.json`).

**Table A5. Violations in first plans**, all 12 runs on the v2 cases (288 first plans, 33 not valid; a plan can have several).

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

### E. Rejected safeguard details

**S2 whole-plan review.** Over 120 reviews: 11 invalid plans received, 8 flagged, 5 fixed and 1 turned into a false infeasibility claim; 109 valid plans received, 14 flagged, 9 turned invalid. In the API runs the review repeatedly reported an extra day that was not there (for example "the itinerary has 7 day entries, but the trip lasts exactly 6 days") and returned revisions with a single day. The CLI runs, with the same model and prompt, did not show this; the cause was not isolated.

**S3 recheck and abstain.** All 6 invalid answers it withheld were created by S2 in the same run (`case_021` CLI; `case_005`, `006`, `007`, `013`, `015` API). It also withheld the valid revision of `case_008`.

**S4 worked times.** On the clustered cases, 1,231 of 1,232 stops had every written field correct; the only error was `case_010`, where P16's duration was copied as 30 instead of 60 and its end correctly added from the wrong 30. The review passed it. Output tokens rose 19%, cost 17% and total time 12%, with no reduction in first plans invalid from time arithmetic.

### F. Evaluation hygiene

- The planner never sees the answer keys or the generator id; the model calls offer no tools.
- The checker only scores saved answers; no safeguard reads its verdict.
- An existing prompt version never changes; each attempt records its prompt and check version, so every result is tied to the text that produced it.
- Calls run one at a time; interrupted runs resume from the first unsaved case without rerunning saved ones.
- A call that returns no model output (spend limit, network error) saves nothing and is rerun; a timeout or a cut-off at the token ceiling is a model outcome and is recorded.

### G. Reproduction

```bash
python3 -m llm_solution.evaluate --client api \
  --config schema_proof_durations_temporal --prompt v6 \
  --model claude-sonnet-5-5 --effort low --cases 1-24 \
  --out results/cases_v2/api/schema_proof_durations_temporal_claude-sonnet-5-5_low_v6
python3 scripts/paper_tables.py         # rebuild docs/timing/llm tables from results/
python3 scripts/plot_paper_figures.py   # redraw docs/figures/paper
```

Corner and uniform use `--cases 25-48` and `--cases 49-72` with their own output folders (`STATUS_v2.md`). The test suite runs without model calls: `python3 -m pytest llm_solution/tests`.

### H. Evidence from earlier case sets

These results come from an earlier case set (`archive/cases_v0/`, `docs/STATUS_v0.md`) and an earlier CSP solver. They support S1 and the model choice, and are context for the trade-off; they are not results on the 72 v2 cases.

| 20 hard solvable cases | Base | + S1 | + S1 retry, run 1 | + S1 retry, run 2 |
|---|---:|---:|---:|---:|
| Valid | 6 | 17 | 18 | 19 |
| False infeasible | 12 | 1 | 0 | 0 |
| Median wall time | 15 s | 107 s | 122 s | 109 s |
| 16 impossible cases correctly declared impossible | 16 | 16 | 16 | 16 |

The base model's false claims took 9 to 15 s and about 1k to 2k output tokens, against 57 to 202 s for a valid plan, and its reasons were capacity estimates the model itself called unproven ("Capacity looks too tight, but I did not prove a contradiction or search for a plan"). On the same 20 cases the CSP solver of that time found a plan for 1 and timed out at 600 s on 19. DeepSeek Flash wrote 4 to 7 times more tokens than the Claude models and falsely declared a large case infeasible after about 12 minutes; at maximum effort a single Claude call was still reasoning after 10 minutes where low effort answered in 25 s.
