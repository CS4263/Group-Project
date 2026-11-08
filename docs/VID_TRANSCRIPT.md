# Narration script

One block per slide. Paste each block into the text-to-speech tool separately.

## Slide 1: Title

Imagine it's your first trip to a new city. You've got six days, about fifty places to see, each with its own opening hours. You ask an AI to plan it, and a few minutes later, you have a beautiful itinerary. Then, on day three, you arrive at a museum... and it closed an hour ago. So, should you have trusted that plan? To find out, we put two very different planners head to head. A classical constraint solver, the kind of search we covered in this course. And a large language model, that simply writes the plan itself.

## Slide 2: People plan trips with AI, but don't fully trust it

That scenario isn't far-fetched. More than half of travellers have already used AI to help plan a trip. But only about eight percent rely on it alone, and around half go back and double-check what it told them. On the TravelPlanner benchmark, GPT-4 passed just zero point six percent of tasks. That's why itinerary planning makes a great test. We can check exactly whether a plan is valid, and the planner has to decide both which day each place goes on, and in what order.

## Slide 3: Visit every place, on time, over N days

Here's the problem. There's a hotel, and a set of places to visit, between forty-five and fifty-six of them, spread over five to seven days. Every visit takes thirty or sixty minutes, and each place has an opening window that can change from day to day. Each day starts at the hotel and has to get back before a deadline. And there's one rule that makes it tight: no waiting. A visit starts the moment you arrive. Every instance has the base rules, plus at most one extra. An ordering rule, where five pairs of places must happen in a set order. A leg limit, which caps how long any single journey can be. Or a rest rule, which forces a break into each day. Because every place must be visited, this is a travelling salesman problem with time windows, so it's NP-hard.

## Slide 4: A benchmark built to stress the solver

To test both solutions, we generated seventy-two solvable instances. Each one hides a planted plan, so we know a solution exists. They cover three map layouts: uniform, clustered, and a hotel in the corner. Six sizes, and the four constraint classes. We also built nine impossible instances, by shrinking the opening windows until an independent solver proved no plan exists. Every case gets eight hundred seconds. One caveat up front: we picked these cases because they were slow for an earlier version of our solver. So this is a stress test, not a random sample. We measure four things. Did it give a valid answer? When it failed, could you tell? How long did it take? And what did the safeguards cost?

## Slide 5: What prior work shows, and what it leaves open

A quick look at prior work. Operations research treats this as the tourist trip design problem, usually as orienteering, where you're allowed to skip places. We require every place, so ours is closer to the travelling salesman problem with time windows. On the language model side, the results are rough. GPT-4 barely passes TravelPlanner, and on NATURAL PLAN, accuracy falls as trips get longer. Newer reasoning models do better, but they don't come with guarantees. Safeguards are a mixed bag too. Feedback from an external checker lifted TravelPlanner from about four percent to about twenty-one. But asking a model to critique itself dropped graph colouring accuracy from sixteen percent to two. What's missing is a head-to-head against an exact solver on runtime, and a clear account of what safeguards cost. That's the gap we target.

## Slide 6: The whole trip as one sequence

Solution A is a constraint satisfaction problem, solved by backtracking search. The key design choice is how we encode a trip. Instead of a separate variable for each day, the whole trip is one long sequence. Each position holds either a place, or an END token that closes the current day. So with n places and D days, there are n plus D minus one positions, and exactly D minus one END tokens. The hotel at the start and end of each day is implied. Then we only need two global constraints over the whole sequence: the base timing rules, and whichever extra rule the instance has. We chose this encoding because a visit's time depends on everything before it that day. Filling the sequence left to right lets us compute times as we go.

## Slide 7: Backtracking with ordering and pruning

On top of plain backtracking, we added four things. First, variable order is simply left to right, since each time depends on the visit before it. Second, value order: we try the place that can start earliest, which keeps time free for later visits. Third, forward checking. Once a place is used, it's removed from every later position. And fourth, a feasibility check. If some unvisited place can't fit on any remaining day, we cut that branch right away. The payoff is a guarantee. Every partial plan breaks no rule, so any complete plan we return is valid. And we only throw away branches that can't possibly be completed, so when the solver says there's no plan, there really isn't one. The price is time. In the worst case, it's exponential.

## Slide 8: Why earliest-start order, and why not AC-3

Let me defend two design choices in Solution A. First, value order. Say the last visit can end at ten o'clock at the earliest. P7 is the closest place, just five minutes away, but it doesn't open until ten thirty. P4 is further, but we could start there at ten past ten. So P4 goes first, then P9, then P7. A place that's closed today, or ending the day early, goes last, since both waste the time we have left. Second, why not AC-3, from the course? AC-3 needs binary constraints, and ours are global. Breaking them into arcs would cost about a hundred and eight thousand checks per pass, and over five million along a single path. So we use cheaper pruning instead. For example, places that can never share a day are grouped up front. If a group has more members left than there are days left, the branch fails immediately. That's just the pigeonhole principle.

## Slide 9: The LLM writes the whole plan itself

Solution B is a large language model that plans directly. We used Claude Sonnet five point five, at low reasoning effort. The prompt gives it the rules, the travel times written as labelled rows, the opening windows, the latest start for each place, and one worked example. It answers in a fixed JSON format: either a full timetable, or a claim that no plan exists. Importantly, it can't run code, and it never sees a solver or our checker. Our own code only builds prompts and passes the model's flags along. It never compares times itself. That matters, because the point is to expose the model's own reasoning, and its own mistakes.

## Slide 10: Safeguards designed around the errors we saw

Before choosing safeguards, we looked at what actually goes wrong. Across twelve runs, thirty-three of two hundred and eighty-eight first plans weren't valid. Most of the errors were about time: arriving before a place opens, starting too early, or finishing after it closes. Next came wrong visit durations. So S6 targets opening windows, and S5 targets durations. S1 came from an earlier round of experiments, where the base model kept giving up. On twenty hard but solvable cases, it called twelve of them impossible, each in under fifteen seconds, with reasons like: capacity looks too tight, but I did not prove a contradiction. Requiring a real proof, and retrying once without one, cut those false claims to zero, and lifted valid plans from six to as many as nineteen.

## Slide 11: Three self-contained safeguards, one fix each

After generation, the plan goes through three safeguards, and each one gets at most one fix. S1 is an evidence gate. If the model says no plan exists, but doesn't mark that as proven with an allowed proof type, we retry once and ask for an itinerary. S5 is a factored duration check. The model copies each required duration, works out end minus start, and flags any mismatch. S6 is a temporal check. It rebuilds each start time from the end time and the duration, then checks it against the opening window. The numbering has gaps because we also tried S2, S3 and S4, and rejected them. More on that in a minute. Normally this takes three model calls, and at most six. Two rules shaped this design. No safeguard ever sees our checker, because an exact checker is a classical component, and the brief asks us to keep the two solutions separate. And each check gets just one fix, which caps the cost, and stops the model from endlessly repairing its own repairs.

## Slide 12: The CSP was faster, and never silently wrong

So, how did they do? Out of seventy-two solvable cases, the CSP solver returned sixty-nine valid plans and three timeouts. It never returned a wrong plan. The language model returned sixty-five valid plans, four timeouts, and three invalid plans. And here's the important part. Those three invalid plans looked exactly like the good ones. No warning at all. When the solver fails, you know it failed. When the model fails, you might not. On speed, the median case took the solver two point six six seconds, and the model about a hundred and ninety. On the sixty-two cases both of them solved, the model took a hundred and eleven times longer, at the median. And interestingly, no case was failed by both. Each one solved every case the other missed.

## Slide 13: The CSP leads at every time limit

This chart shows how many valid answers each solution had by a given time limit. The solver has thirty-one valid plans within one second, and fifty-three within a minute. The model has zero within a minute, because a single generation takes over a minute on its own. The model's line climbs steadily after that, but it stays below the solver at every limit, all the way to eight hundred seconds. So the speed advantage we expected from the language model just didn't show up on this benchmark.

## Slide 14: The LLM won only where search got stuck

Each dot here is one case. The solver's time runs along the bottom, the model's time up the side, both on log scales. Anything above the dashed line means the solver finished first, and that's almost everything. The model came first in only seven cases. Those were exactly the cases where the search ran past two hundred seconds, or timed out completely. So that's the trade-off we expected, but it showed up in seven cases out of seventy-two. One more thing. The model's planning time is almost perfectly predicted by how much it writes. The correlation with output tokens is zero point nine nine seven. Longer answers are slower, but they're not more likely to be right.

## Slide 15: When no plan exists, the gap widens

The nine impossible cases are where the difference really shows. The solver proved all nine had no plan, every one within the limit, with a median of four hundred and twenty seconds. That's the cost of a guarantee: it has to exhaust the search. The model did much worse. Just one correct claim inside the limit. Six timeouts. And two plans that quietly left places out. Our duration and timing checks missed that, because they look at the visits that are there, not the ones that are missing. And in two cases, the S1 gate actually threw away a correct no-plan answer, because the model hadn't marked it as proven.

## Slide 16: More spending did not buy more valid plans

What did all this cost? The safeguards took about eleven and a half percent of model call time. Across all our runs, Solution B used five and a half million tokens. That's about thirty-three dollars at list prices. But spending more didn't mean more valid plans. On the clustered cases, S1 on its own matched the final stack at twenty-three valid plans, while our most expensive setup only got nineteen. And the model isn't consistent, either. The same prompt, on the same twenty-four cases, gave twenty-one valid plans one time, and twenty the next.

## Slide 17: Targeted checks helped; self-review hurt

Here's the core safeguard result. Each pair of bars compares the same plans before and after a safeguard. Dark bars are plans it fixed, and orange bars are good plans it broke. To measure the safeguard rather than luck, we scored the exact same plan before and after each step. The three we kept, S1, S5 and S6, only ever helped. In the final run, sixty-one first answers were valid, and the safeguards brought that up to sixty-six, without breaking a single valid plan. S5 caught three of the four duration errors it was designed for, and S6 caught all three opening-window errors. Now compare S2, a whole-plan self-review. It fixed five plans, but it broke nine that were already valid. It also showed a subtle failure. In two runs, the reviewer insisted the plan had an extra day that wasn't there, and then 'fixed' it by squashing the whole trip into a single day. S3, which rechecks and abstains, withheld six bad answers, but also one good one. And S4, writing out every calculation, just made answers longer, without fixing the arithmetic. So the lesson is: narrow checks with a specific job work. Asking the model to review its whole plan doesn't.

## Slide 18: Safeguards reduce risk; they don't verify

Stepping back to responsible AI. There are two harms here. A plan that looks fine but isn't can make a traveller miss things they planned their whole day around. And a false no-plan claim can make them give up on a trip that was actually possible. In the NIST generative AI profile, these fall under confabulation, and human-AI configuration. Across all our experiments, thirty-three of two hundred and eighty-eight first answers weren't valid. So a tidy JSON format clearly isn't the same thing as reliability. And even a good safeguard can make things worse. One S6 repair fixed an opening-time error, and introduced two closing-time errors. So our safeguards reduce risk. They don't make a plan verified, and a product shouldn't present it that way.

## Slide 19: The expected trade-off mostly didn't appear

So, what did we learn? We expected a trade-off: the language model fast, the solver correct. On our benchmark, that mostly didn't happen. The solver was both correct and faster, in sixty-five of seventy-two cases. The model only came out ahead where the search got stuck. So why do people still use language models more? Convenience. A solver has to be built for each problem, by someone who can code the constraints. A language model just takes your request, in plain language. But that convenience has a cost: the model can be wrong without warning. Targeted safeguards caught some of those errors, broad self-review made things worse, and no safeguard could guarantee a plan. In the end, that's the key difference. A solver tells you when it fails... a language model doesn't.
