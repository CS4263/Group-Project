# Paper Review Against the Project Brief

Review of the current paper (first copy in `docs/splnproc2510.docm.docx`, mirrored in `docs/SUMMARY.md`) against the requirements and grading rubric in `CS4263 [2610] Group Project v2.pdf`. Page count is not covered: the main paper already fits within 5 pages.

Note on the docx: it holds three copies of the paper plus the LNCS template's sample text. The current paper is the first copy; two older drafts follow in later sections. They are not hidden, so a whole-document PDF export would include them. Delete them before exporting.

## Status

State of the paper after the latest docx update, item by item.

| Item | Status |
|---|---|
| 1 Group number | Done (Group 3) |
| 2 Safeguard literature | Done: refs 16 to 20, cited in 1.3, 4.3 and 6 |
| 3 Failure caching and proof | Partly: B.7 now describes the cache and why no valid plan is lost; Section 3.3 does not mention it and B.1 is unchanged |
| 4 Complexity | Done |
| 5 Impossible cases in Section 6 | Done |
| 6 Base run 1 in Table F3 | Open: F3 still has one Base row and no note on CLI runs |
| 7 Broken references | Done, but the Table F8c caption has a stray `**` after "W" |
| 8 Expected trade-off defined | Done |
| 9 Impossible-case wording | Done |
| 10 Notation | Partly: 3.2 text uses N, but the Variables line still reads x<sub>n+D-1</sub> |
| 11 Model choice | Done |
| 12 Conclusion | Done (Section 7) |
| 13 Engineering effort | Done |
| 14 Minor wording | Partly: AC-3 paragraph removed, A.11 fixed, Section 3.3 rewritten; Section 5 now mixes "LLM Solution" and "LLM solution" |

## Must Fix

1. **No group number on the title page.** The brief requires the title page to include the group number. It is not in the paper or anywhere in the repo.

2. **The safeguards are not linked to current research** (Responsible AI and Safeguards, 25%). The brief says safeguards should be part of the literature review, and the "Excellent" grade asks for "state-of-the-art" safeguards. The safeguards paragraph in 1.3 only cites work criticising self-review [5, 6, 12], and S1, S5 and S6 have no sources. The third copy in the docx already has suitable references:
   - Chain-of-Verification (Dhuliawala et al.) for the factored checks in S5 and S6.
   - Abstention and confidence work (Wen et al., Kadavath et al.) for S1.
   - Self-Refine (Madaan et al.) for S2 and scratchpads (Nye et al.) for S4.

   One sentence in 1.3 plus a citation on each safeguard in 4.3 would fix this.

3. **Solution A's main speed-up is not described, and the correctness proof does not cover it.**
   - The solver remembers search states that already failed and skips them later (`solution.py`, `search`, the `dead` table). Section 3.3 does not mention this.
   - The proof in B.1 only covers branches cut because a rule broke (Invariant 2). It does not cover this memory or the POI feasibility check.
   - A.12 states that an earlier version of this memory gave wrong "no plan" answers on 7 of 467 small cases. A grader checking "must guarantee absolute correctness" could connect the two.
   - Fix: add a bullet in 3.3 and a third rule in B.1. A state is only remembered after every way of continuing from it has failed, and what it is filed under (the day, the POIs already visited, the current place, whether rest was taken) holds everything the later rules depend on, so skipping a remembered state never loses a valid plan. The feasibility check only rejects a branch when a necessary condition fails.

4. **Complexity is justified in one sentence** ("The problem is NP-hard"). The brief asks the team to "thoroughly justify its complexity". The older draft had material that can be restored: the problem is a TSP with time windows plus an assignment of POIs to days, there are about 1.2 × 10⁵⁶ visiting orders at n = 45, and one-day trips were dropped because the CSP always solved them faster.

5. **Section 6 leaves out the impossible-case findings, which are the paper's best example of a subtle risk** (the rubric's "Excellent" wording: "identifies subtle, complex risks").
   - On the 9 no-plan cases, S1 retried 3 times, fixed nothing and took 23.4% of the time (`docs/IMPOSSIBLE.md`).
   - On `impossible_005` and `impossible_007`, the retry replaced a correct "no plan" answer with no answer at all.
   - S5 and S6 cannot see a POI that was left out, so `impossible_003` and `impossible_004` came back as normal-looking plans that skip places.
   - So S1 reduced wrong "no plan" claims (12 of 20 down to 0 on the earlier hard set) at the cost of the opposite error. Two or three sentences in Section 6 would cover it.

## Should Fix (Accuracy and Consistency)

6. **Table F3 is missing a run.** It is titled "Every v2 run" but leaves out Base run 1 (21 valid, 3 invalid, median 161.9 s; `docs/timing/llm/runs_v2.csv`). Section 5 cites "Base runs 1 and 2", and the "12 runs" and "288 first plans" figures count it. Add the row and label both Base rows.

7. **Broken references.**
   - Section 4.2 says "(Appendix C)" for the prompt and JSON output; the prompt excerpts are in Appendix D.
   - The Speed paragraph in Section 5 cites Table F11 for the cases where the LLM finished first; that is the unnumbered table after Table F8.
   - A.7 cites "Sect. 5.2", which no longer exists.
   - The two tables after Table F8 have no numbers, and one has its caption below the table. LNCS puts table captions above.

8. **"The expected trade-off" is no longer defined** in the Overall paragraph of Section 5. Restore "a fast LLM against a slow but correct solver". It is the brief's hypothesis, and the paper's main finding is that it rarely held.

9. **"One claim it marked" is unclear** in the Impossible cases paragraph. Say "one correct no-plan claim marked proven within the limit" (a second, `impossible_002`, arrived at 813.9 s).

10. **Notation clash.** Section 1.2 uses N for the number of days and D for the set of days, but Section 3.2 uses D for the number of days. Use N in Section 3.

11. **The model choice is not justified in the main text** (Methodology: "designs and justifies AI models"). Add half a sentence pointing to Appendix I: maximum effort was still reasoning after 10 minutes where low effort answered in 25 s, and DeepSeek Flash used 4 to 7 times the tokens and wrongly called a trip impossible.

## Would Strengthen the Paper

12. **No conclusion or limitations paragraph.** The paper ends at Section 6, which is unusual for an academic technical report. Three or four sentences would do: when to use each solution, the main limitations (single runs, a benchmark selected on an earlier solver, synthetic maps) and future work (a controlled sweep of W on fixed instances).

13. **"Efficiency" is measured only as runtime.** The brief frames the trade-off as operational efficiency against correctness. The data also shows engineering effort: the CSP's clustered median went from 211 s to 0.83 s across solver versions (A.7), while the LLM needed no algorithm changes. One sentence in Section 5 would use this.

14. **Minor wording.**
   - The Table F11 header says "(Not timeout too)"; it should say "No", and the header would be clearer as "A valid within 800 s".
   - Section 3 reads more informally than the rest ("we used various heuristics to optimise the solver, such as").
   - Section 5 switches between "Solution A/B" and "CSP/LLM".
   - The AC-3 paragraph in B.6 sets n = 45 slots and 46 POIs, but n means the number of POIs everywhere else.
   - A.11 "rather than repeat" should be "rather than repeats".

## Rubric Points Already Covered

- **No wrapper and no merging:** both are clearly stated. The LLM has no tools, code never compares times or durations inside the safeguards, and CP-SAT is used only to build and check the test set (Section 2, Appendix H).
- **Problem formulation and success criteria:** the formal definition and the four reported measures are solid.
- **Data-backed trade-off:** numbers support every claim, and the caveats (selection bias, size and slack confound, single runs) are stated honestly.
- **Safeguard evaluation method:** scoring the same plan before and after each check, and fixing the replay sample and source hashes before any API call, is a real strength.
- **Technical Communication (15%):** graded on the video, not the paper.

## Priority

Items 1 to 5 are critical. Items 2 and 5 sit in the 25% criterion, item 3 in Methodology (20%) and item 4 in Problem Review (20%). Most fixes are one to three sentences.
