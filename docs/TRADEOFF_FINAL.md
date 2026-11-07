# Updated trade-off section

Proposed replacement for Section 5 of [SUMMARY.md](SUMMARY.md), written to take no more space than the current one. It is not yet in `SUMMARY.md` or the paper. Section numbers, table labels and figure labels follow `SUMMARY.md`. [Future plans](#future-plans) at the end is not part of the paper.

---

## 5 Trade-off Analysis

The expected trade-off, a fast LLM against a slow but correct solver, appears on only **7 of 72** cases. On the other 65, Solution A returned a valid answer, and returned it first.

We compare the two under one rule: each has 800 s per case, and a case past that is a timeout. Solution A is the CSP solver, run once per case through `verify.py` on a teammate's machine. Solution B is the final stack, run once per case through the API, so the two sets of times come from different hardware. It runs without a limit, so its 4 cases over 800 s are counted as timeouts afterwards (Table F6, Fig. E7).

### 5.1 Correctness, and the Visibility of Failure

Solution A's guarantee covers what it returns: every plan is valid (Sect. 3.4), but it finds one only given enough time. It was valid on **69 of 72** cases and timed out on 3, with no invalid plan, so its failures concern time, not correctness. Solution B has neither guarantee. It was valid on **65 of 72** (90.3%), with 3 invalid plans, 4 timeouts, no abstentions and no false infeasibility claims.

All 3 of Solution A's failures are visible: no answer within the limit. Of Solution B's 7 failures, 4 are visible too (two generations ran to the 128,000 output token ceiling, two other cases ran past 800 s), but 3 are **silent**: well-formed itineraries that look exactly like the valid ones (a visit starting before the traveller arrives, a one-minute wait, and two closing-time violations introduced by a repair). Of the 68 plans Solution B returned within the limit, 3 (4.4%) are invalid, with no signal telling which, because our design keeps any external checker out of Solution B. This asymmetry, silent wrong answers against visible non-answers, is the central correctness trade-off (Sect. 6).

The two fail on different cases. Solution A solved every one of Solution B's 7 failures, and Solution B returned valid plans for all 3 of Solution A's timeouts. **No case failed under both.** Per-case times are only loosely related (Spearman +0.41), so a case that is slow for search is not reliably slow for the LLM.

**Impossible cases.** The 72 cases all have a plan, so they test only half of correctness, and the 4.4% above assumes a trip already known to be possible. We also ran the final stack on 9 impossible cases, where any plan is wrong. Only 1 received a valid answer within 800 s; 6 timed out, and 2 returned plans that left out POIs, which S5 and S6 did not flag. Median time rose to 906 s, and the median first call to 99.7k output tokens against 23.2k. Finding a plan ends when one arrangement works, while ruling out every plan has no such ending, and the model keeps no record of what it has covered. Solution A's "no plan" answer rests on exhausting its search, but its times on these cases are not recorded, so this is not yet a side-by-side comparison.

### 5.2 Speed

Solution A is faster on almost every case. Its median is **2.66 s** against Solution B's **190.4 s**, and Solution B never answered in under 76 s. Of the 62 cases both solved, Solution B took a median of 111 times as long. The result does not depend on the choice of 800 s: Solution A has more valid answers at every limit, although the gap narrows.

| Limit (s) | 1 | 10 | 60 | 120 | 180 | 300 | 450 | 800 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Solution A valid | 31 | 43 | 53 | 59 | 59 | 63 | 69 | 69 |
| Solution B valid | 0 | 0 | 0 | 15 | 30 | 51 | 59 | 65 |

Solution B was first with a valid answer on 7 cases (Table F6): four where the search ran long and the three Solution A timeouts. Its value is therefore not speed in general but a narrower spread where search runs long. Solution A's time is bimodal, with 19 cases over 60 s, while half of Solution B's valid answers took between 125 s and 278 s. That spread has no firm upper limit: 4 cases passed 800 s. Window slack does not favour the LLM, since both get faster as windows widen and Solution A far more so (Table F6).

Constraint class and size show where each is weakest. The leg limit (class c) is Solution A's hardest class, with a median of 67.9 s against 0.73 to 2.18 s for the others, 2 of its 3 timeouts and 4 of the LLM's 7 wins. The largest size (7x8) is Solution B's weakest: 9 of 12 valid at a median of 361 s, against 12 of 12 for Solution A. W differs between classes (Appendix A.5), so these are not controlled comparisons.

### 5.3 What Drives Each Solution's Time

Solution B's planning time is almost exactly a linear function of how many tokens it generates: **7.33 s per 1,000 output tokens, Pearson r = 0.997** over the 70 completed planning calls (Fig. E6). Latency is therefore not a property of a state space, as it is for search, but of how long the model deliberates. Writing a full itinerary for 45 to 56 POIs costs tens of thousands of tokens (median 22.6k), which is why Solution B cannot compete on the many cases Solution A solves in under a second.

What drives that length is unclear. Tokens appeared to fall with slack on clustered cases (Spearman -0.66), but W rose with size there (+0.70), and on corner and uniform, where the two are close to independent, the effect almost vanishes (Fig. E5). We do not claim slack as the cause of LLM speed.

Solution A's time also follows size and slack only weakly (Spearman +0.27 and -0.27). The cases were chosen so that the *earlier* solver's time rose with size; the improved solver no longer shows that rise, so the set is not a random sample for either solution.

### 5.4 Predictability

Both solutions have heavy tails. Solution A's is the search itself, with 3 cases past 800 s. Solution B's time per case has a median of 190 s, a 90th percentile of 562 s and 4 cases past 800 s. The slowest case, `case_046` (1,013 s), was also invalid: long deliberation is not a sign of a correct answer. Solution B's answers also vary across repetitions: the same prompt on the same 24 cases gave 20 and 23 valid first plans in two runs. Solution A has no random element, but it was run once per case, so its timing spread is not measured here.

### 5.5 Cost

The safeguards do not come free. Over the 72 cases, they took 2,197 s of 19,059 s of model-call time (**11.5%**) and turned 5 invalid or unanswered first plans into valid answers, without breaking any valid plan. Under the 800 s limit the final stack spent 287 s per valid answer, against Solution A's 92 s. Solution B used 2.71M input and 2.78M output tokens, about $33 at list prices ignoring prompt caching ($0.46 per case); Solution A has no per-call cost beyond local compute.

Across the configurations tried on the clustered cases, valid answers did not rise with spend (Fig. E3). The simplest safeguarded configuration (S1 only) matched the final stack's 23 of 24 at almost the same total time, and the most expensive one (S1 + S2 + S5) returned only 19. On clustered the final stack's checks fired zero times; their value appeared only on corner and uniform, which is a warning against selecting safeguards on one case family.

Solution A's speed also came from engineering. On the clustered cases, the solver used to select the cases had a median of 211 s, against the LLM's 158 s; the improved solver's is 0.83 s, and it is faster on 23 of the 24. The earlier times were taken with about 10 solves running at once, so this overstates the gap, and we did not measure development effort. Even so, the LLM's standing against search depends on how much work went into the search.

### 5.6 When Each Solution Fits

Solution A is the better choice whenever a returned plan must be trusted, and whenever the trip may be impossible, since its failures are visible and its plans are valid. Solution B fits a narrower role: cases where search may run long, a wait of minutes is acceptable, and the plan can be checked before it is used. The two remain separate solutions, so their complementary failures are an observation, not a design we propose.

---

## Future plans

Not part of the paper.

### Once Solution A's results on the 9 impossible cases are in the repo

The repo has no Solution A results on `impossible_001` to `impossible_009`. Each result should give the time, the outcome (`VALID`, `UNPROVEN` or `TIMEOUT`), the 800 s limit used and the machine. With those results, we plan to:

1. **Compare the two side by side:** valid answers within 800 s, median and total time, and which solution answered first on each case, in the same form as Table F6.
2. **Add the valid-by-limit table** for these cases, as in Sect. 5.2.
3. **Compare how failure shows:** Solution A's timeouts against Solution B's 6 timeouts and 2 silent plans.
4. **Check whether the same cases are hard for both,** comparing Solution A's proof time with Solution B's output tokens. With 9 cases, this can only be descriptive.
5. **Confirm the answer keys.** A proven "no plan" from Solution A supports the key. If it finds a valid plan on any case, that key is wrong and that case's Solution B result must be scored again.
6. **Replace the last sentence of the impossible cases paragraph** in Sect. 5.1 with the measured result, and remove the matching limits in [IMPOSSIBLE.md](IMPOSSIBLE.md).
7. **Update what still assumes every evaluated case is solvable:** the abstract, Sect. 1.2, Sect. 2.2 and Appendix A.10 of `SUMMARY.md`, "Not yet covered" in [TRADEOFF.md](TRADEOFF.md), and the impossible case description in [SCHEMA.md](SCHEMA.md).

### Other analysis

- **Check whether the improved solver was tuned on these 72 cases.** If it was not, the selection bias runs against Solution A, and Sect. 5.3 can say that Solution A wins despite it. Until then, this section does not make that claim.
- **Time both solutions on one machine,** or state the machine for each in the paper's tables.
- **Repeat the runs** for both solutions, to give confidence intervals and to measure Solution A's timing spread.
- **Sweep W on fixed instances,** to test whether slack itself drives Solution B's time.
- **Check the page limit** before this section replaces Section 5, then update `SUMMARY.md` and the paper together.
