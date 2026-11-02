"""Prompts for the planner.

Prompt versions:
- v1: rules, output format, and the instance as JSON.
- v2: v1 with the instance laid out for reading (labelled travel rows, each
  POI's latest start per day) and one solved example.
- v3: v2 plus a planning approach described in words.
- v4: v2 with the infeasibility rule rewritten, so the model claims
  infeasibility only with a specific contradiction and otherwise returns its
  best complete itinerary.
- v5: v4 for the constraint satisfaction cases: the travel objective is
  replaced by the goal of any valid itinerary, and the example no longer
  totals its travel.
- v6: v5 with the infeasibility rule replaced by a proof rule: a claim must
  name one of a fixed list of proof kinds and say whether it is proven, and an
  estimate or a failed search does not count. The output gains the
  proof_kind and proven fields.
- v7: v6 plus an audit rule: before answering with a plan, the model checks
  it against a short list (every POI once, every leg including hotel legs,
  recomputed times, rest) and fixes what fails.
- v8: v6 with the travel rows cut to the legs allowed by max_leg_travel,
  nearest first. Nothing else changes; without max_leg_travel the rows are as
  in v6.
- v9: v8 with the allowed legs listed in the fixed v6 order instead of
  nearest first. Without max_leg_travel the rows are as in v6.
- v10: v6 with a duration field in every stop: the model copies the POI's
  duration next to start and end, and end must equal start + duration.
- v11: v6 with the times worked out in the answer (S8): every stop gives the
  travel minutes of the leg into it, the arrival, the start, the POI's
  duration and the end, and every day gives the travel minutes back to the
  hotel, so each time is written next to the numbers it is added from.

The text of an existing version must never change, so results stay
attributable to the prompt that produced them. Add a new version instead.

With code_times, the LLM chooses the order, the hotel departure and the rest
length; code adds up the times (see timing.py).
"""

import json

PROMPT_VERSIONS = ("v1", "v2", "v3", "v4", "v5", "v6", "v7", "v8", "v9", "v10", "v11")

RULES = """\
Rules (all times are integer minutes since midnight, 540 = 09:00):
1. The trip lasts exactly meta.days days. Each day starts and ends at the hotel. Leave the hotel at or after minute 0 and return by minute 1440.
2. Visit every POI exactly once, on a day when its hours entry for that day is not null. hours[0] is Day 1. A day may have no visits.
3. No waiting: arrival time = departure time of the previous stop + travel minutes. The visit starts exactly on arrival, and arrival must be at or after the POI's open time.
4. A visit lasts exactly the POI's duration and must end at or before its close time.
5. No lingering: leave each POI as soon as the visit ends. The only flexible pauses on a day are the hotel departure time and, when min_rest is set, one rest block.
6. travel.minutes[i][j] is the travel time from travel.nodes[i] to travel.nodes[j]. It may be asymmetric.
7. constraints.ordering: each {before, after} pair means before must be visited earlier in the trip (earlier on the same day, or on an earlier day). null means off.
8. constraints.max_leg_travel: no single leg, hotel legs included, may take longer than this. null means off.
9. constraints.min_rest: on each day with 2 or more visits, take exactly one rest block of at least this many minutes, starting the moment a visit ends and finishing before travelling to the next visit of that day. Never after the last visit of a day. null means off, and then no rest block is allowed.
10. Objective: among valid itineraries, minimise total travel minutes summed over all days.
If no valid itinerary exists, say so instead of returning an invalid one."""

INFEASIBLE_RULE = "If no valid itinerary exists, say so instead of returning an invalid one."

OBJECTIVE_RULE = "10. Objective: among valid itineraries, minimise total travel minutes summed over all days."

GOAL_RULE = """\
10. Goal: any itinerary that meets rules 1 to 9 is a correct answer. Total travel is not scored, but every travel minute uses time a day needs for visits, so prefer short legs when days are full."""

STRICT_INFEASIBLE_RULE = """\
Answer "infeasible" only if you can name a specific contradiction, such as ordering rules that form a cycle, or POIs whose windows, durations and travel times cannot all fit into the days they are open. Not having found a plan yet is not a contradiction: try other day assignments and orders, and if you still have no valid itinerary, return your best complete itinerary instead."""

PROOF_RULE = """\
Answer "infeasible" only with a proof, and name its kind in proof_kind:
- always_closed: a POI is closed on every day.
- window_too_short: on every day a POI is open, its latest start is before its open time.
- window_clash: POIs whose windows, durations and travel times cannot all fit into the days they are open.
- ordering_cycle: ordering rules that form a cycle.
- ordering_vs_hours: an ordering rule that the POIs' open days and hours make impossible to meet.
- capacity_bound: the time some visits need exceeds the time available, where every term is an exact sum or a guaranteed minimum, such as each POI's cheapest incoming leg. Words like "about", "roughly" or "looks too tight" mean it is an estimate, not a proof.
Set proven to true only if every step of the reason can be checked against the instance. An estimate or a failed search is not a proof: legs between nearby POIs are often much shorter than the average leg, and the legs from and to the hotel can fall outside the POIs' opening hours. Without a proof, keep searching: try other day assignments and orders, and return your best complete itinerary."""

AUDIT_RULE = """\
Before you answer with a plan, check it against this list and fix anything that fails:
- Coverage: count the POIs across all days. Every POI in the list appears exactly once.
- Legs: every leg is at most max_leg_travel, including each day's first leg from the hotel and last leg back to the hotel.
- Times: on each day, recompute every arrival as the previous departure plus the travel minutes. Each start equals its arrival and is at or after opening, each end equals the start plus that POI's duration and is at or before closing, and the return equals the last departure plus the travel back to the hotel.
- Rest: on each day with 2 or more visits, exactly one rest block of at least min_rest, starting when a visit ends, and never after the last visit."""

FORMAT = """\
Output format: a single JSON object.
{
  "status": "plan" or "infeasible",
  "days": [                       one entry per trip day, in order (null if infeasible)
    {
      "depart": int or null,      hotel departure (null only on a day with no visits)
      "stops": [{"poi": "P2", "start": int, "end": int}, ...],
      "rest": {"after": "P2", "start": int, "end": int} or null,
      "return": int or null       hotel arrival (null only on a day with no visits)
    }
  ],
  "reason": null, or why no valid itinerary exists,
  "conflict_pois": null, or the POI ids that make it impossible
}"""

CODE_TIMES_FORMAT = """\
Output format: a single JSON object.
{
  "status": "plan" or "infeasible",
  "days": [                       one entry per trip day, in order (null if infeasible)
    {
      "depart": int or null,      hotel departure (null only on a day with no visits)
      "order": ["P2", "P1", ...], POI ids in visiting order
      "rest": {"after": "P2", "minutes": int} or null
    }
  ],
  "reason": null, or why no valid itinerary exists,
  "conflict_pois": null, or the POI ids that make it impossible
}
You do not write visit times. They are computed from your choices: each arrival is the previous departure plus travel, each visit starts on arrival and lasts its duration, and the rest block starts when its visit ends. Choose depart and the rest minutes so that every arrival falls at or after opening and every visit ends by closing."""

# The example instance from docs/SCHEMA.md, used as the worked example in v2 and v3.
EXAMPLE_INSTANCE = {
    "meta": {"size": 3, "days": 2},
    "hotel": {"id": "H", "name": "Hotel"},
    "pois": [
        {"id": "P1", "name": "Museum", "duration": 60,
         "hours": [{"open": 600, "close": 1020}, {"open": 600, "close": 1020}]},
        {"id": "P2", "name": "Garden", "duration": 60, "hours": [{"open": 540, "close": 720}, None]},
        {"id": "P3", "name": "Market", "duration": 60, "hours": [None, {"open": 960, "close": 1260}]},
    ],
    "travel": {"nodes": ["H", "P1", "P2", "P3"],
               "minutes": [[0, 20, 35, 25], [20, 0, 15, 30], [35, 15, 0, 20], [25, 30, 20, 0]]},
    "constraints": {"ordering": [{"before": "P1", "after": "P3"}],
                    "max_leg_travel": 40, "min_rest": 60, "max_wait": None},
}

EXAMPLE_REASONING = """\
P2 is open only on Day 1 and P3 only on Day 2, so P1 must share a day with one of them. P1 must come before P3, so P1 goes on Day 1 with P2 (P2 closes early, so P2 first).
Day 1: leave at 505, arrive at P2 at 505 + 35 = 540 (opens 540), visit 540 to 600. Rest 600 to 660 (60 minutes). Travel 15 to P1, arrive 675, visit 675 to 735 (closes 1020). Return 735 + 20 = 755.
Day 2: leave at 935, arrive at P3 at 935 + 25 = 960 (opens 960), visit 960 to 1020. Return 1020 + 25 = 1045.
Every leg is at most 35, within the limit of 40. Total travel 35 + 15 + 20 + 25 + 25 = 120."""

EXAMPLE_TRAVEL_TOTAL = " Total travel 35 + 15 + 20 + 25 + 25 = 120."

EXAMPLE_ANSWER = {
    "status": "plan",
    "days": [
        {"depart": 505,
         "stops": [{"poi": "P2", "start": 540, "end": 600}, {"poi": "P1", "start": 675, "end": 735}],
         "rest": {"after": "P2", "start": 600, "end": 660}, "return": 755},
        {"depart": 935, "stops": [{"poi": "P3", "start": 960, "end": 1020}], "rest": None, "return": 1045},
    ],
    "reason": None,
    "conflict_pois": None,
}

EXAMPLE_ANSWER_CODE_TIMES = {
    "status": "plan",
    "days": [
        {"depart": 505, "order": ["P2", "P1"], "rest": {"after": "P2", "minutes": 60}},
        {"depart": 935, "order": ["P3"], "rest": None},
    ],
    "reason": None,
    "conflict_pois": None,
}

APPROACH = """\
Suggested approach:
1. For each POI, note the days it is open and its start range from open to latest start. POIs with narrow start ranges anchor the schedule.
2. On a multi-day trip, assign POIs to days first, respecting open days and ordering rules, and keeping POIs that are close to each other on the same day.
3. Within a day, order stops mostly by start range. Choose the hotel departure so the first arrival lands at or after opening.
4. Waiting is not allowed, so after the first stop every arrival is fixed by the travel times. The rest block is the only way to absorb slack: place it where the next stop would otherwise be reached before it opens.
5. Keep every leg within max_leg_travel and prefer short legs to reduce total travel."""


STOPS_FIELD = '      "stops": [{"poi": "P2", "start": int, "end": int}, ...],\n'
DURATION_STOPS_FIELD = (
    '      "stops": [{"poi": "P2", "start": int, "duration": int, "end": int}, ...],\n'
    "                                  duration: that POI's duration copied from the POI list; end = start + duration\n")


def with_durations(answer: dict, instance: dict) -> dict:
    """The worked example's answer with each stop's duration, for v10."""
    durations = {p["id"]: p["duration"] for p in instance["pois"]}
    days = [{**day, "stops": [{"poi": s["poi"], "start": s["start"], "duration": durations[s["poi"]], "end": s["end"]}
                              for s in day["stops"]]} for day in answer["days"]]
    return {**answer, "days": days}


WORKED_STOPS_FIELD = (
    '      "stops": [{"poi": "P2", "travel": int, "arrive": int, "start": int, "duration": int, "end": int}, ...],\n'
    "                                  travel: minutes of the leg into this stop, from the hotel, the previous stop\n"
    "                                  or the rest; arrive = the departure before that leg + travel; start = arrive;\n"
    "                                  duration: that POI's duration copied from the POI list; end = start + duration\n")
RETURN_FIELD = '      "return": int or null       hotel arrival (null only on a day with no visits)\n'
WORKED_RETURN_FIELD = (
    '      "return_travel": int or null,  minutes of the leg from the last stop back to the hotel\n'
    '      "return": int or null       hotel arrival = the last stop\'s end + return_travel (null only on a day with no visits)\n')


def with_worked_times(answer: dict, instance: dict) -> dict:
    """The worked example's answer with every leg and arrival written out, for v11."""
    durations = {p["id"]: p["duration"] for p in instance["pois"]}
    nodes, minutes = instance["travel"]["nodes"], instance["travel"]["minutes"]
    leg = lambda a, b: minutes[nodes.index(a)][nodes.index(b)]
    hotel = instance["hotel"]["id"]
    days = []
    for day in answer["days"]:
        place, clock, stops = hotel, day["depart"], []
        for s in day["stops"]:
            travel = leg(place, s["poi"])
            stops.append({"poi": s["poi"], "travel": travel, "arrive": clock + travel, "start": s["start"],
                          "duration": durations[s["poi"]], "end": s["end"]})
            place, clock = s["poi"], s["end"]
            if day["rest"] and day["rest"]["after"] == s["poi"]:
                clock = day["rest"]["end"]
        back = leg(place, hotel) if day["stops"] else None
        days.append({"depart": day["depart"], "stops": stops, "rest": day["rest"],
                     "return_travel": back, "return": day["return"]})
    return {**answer, "days": days}


CONFLICT_FIELD = '  "conflict_pois": null, or the POI ids that make it impossible\n}'
PROOF_FIELDS = (
    '  "conflict_pois": null, or the POI ids that make it impossible,\n'
    '  "proof_kind": null, or the kind of proof (see the infeasibility rule),\n'
    '  "proven": null, or true only if the reason is a proof\n}')


def render(instance: dict, version: str) -> str:
    """The instance as the LLM sees it."""
    if version == "v1":
        return "Instance:\n" + json.dumps(instance, indent=1)
    c = instance["constraints"]
    ordering = ", ".join(f"{r['before']} before {r['after']}" for r in c["ordering"]) if c["ordering"] else "off"
    lines = [
        f"Trip: {instance['meta']['days']} day(s). Hotel: {instance['hotel']['id']}. POIs: {instance['meta']['size']}.",
        f"Ordering: {ordering}",
        f"max_leg_travel: {c['max_leg_travel'] if c['max_leg_travel'] is not None else 'off'}",
        f"min_rest: {c['min_rest'] if c['min_rest'] is not None else 'off (no rest block allowed)'}",
        "max_wait: " + ("off (no waiting allowed)" if c["max_wait"] is None else str(c["max_wait"])),
        "",
        "POIs (duration; per day: open to close, and the latest start = close minus duration):",
    ]
    for p in instance["pois"]:
        windows = [f"Day {d} closed" if h is None
                   else f"Day {d} {h['open']} to {h['close']} (latest start {h['close'] - p['duration']})"
                   for d, h in enumerate(p["hours"], 1)]
        lines.append(f"{p['id']} {p['duration']} min: " + "; ".join(windows))
    nodes, matrix = instance["travel"]["nodes"], instance["travel"]["minutes"]
    limit = c["max_leg_travel"]
    if version == "v8" and limit is not None:
        # Only restates rule 8: legs over the limit are left out, the rest sorted nearest first.
        lines += ["", f"Travel minutes, allowed legs only, one row per origin, nearest first "
                      f"(origin: destination minutes, ...). A leg that is not listed takes longer than "
                      f"max_leg_travel ({limit}) and may not be used:"]
        for i, a in enumerate(nodes):
            legs = sorted((matrix[i][j], j) for j in range(len(nodes)) if j != i and matrix[i][j] <= limit)
            lines.append(f"{a}: " + (", ".join(f"{nodes[j]} {t}" for t, j in legs) or "none"))
        return "\n".join(lines)
    if version == "v9" and limit is not None:
        # Only restates rule 8: legs over the limit are left out, the rest kept in the v6 order.
        lines += ["", f"Travel minutes, allowed legs only, one row per origin, in the same order as the nodes "
                      f"(origin: destination minutes, ...). A leg that is not listed takes longer than "
                      f"max_leg_travel ({limit}) and may not be used:"]
        for i, a in enumerate(nodes):
            legs = [f"{b} {matrix[i][j]}" for j, b in enumerate(nodes) if j != i and matrix[i][j] <= limit]
            lines.append(f"{a}: " + (", ".join(legs) or "none"))
        return "\n".join(lines)
    lines += ["", "Travel minutes, one row per origin (origin: destination minutes, ...):"]
    for i, a in enumerate(nodes):
        lines.append(f"{a}: " + ", ".join(f"{b} {matrix[i][j]}" for j, b in enumerate(nodes) if j != i))
    return "\n".join(lines)


def system_prompt(version: str, code_times: bool) -> str:
    rules = RULES.replace(INFEASIBLE_RULE, STRICT_INFEASIBLE_RULE) if version in ("v4", "v5") else RULES
    if version in ("v6", "v7", "v8", "v9", "v10", "v11"):
        rules = RULES.replace(INFEASIBLE_RULE, PROOF_RULE)
    if version in ("v5", "v6", "v7", "v8", "v9", "v10", "v11"):
        rules = rules.replace(OBJECTIVE_RULE, GOAL_RULE)
    if version == "v7":
        rules += "\n" + AUDIT_RULE
    output_format = CODE_TIMES_FORMAT if code_times else FORMAT
    if version in ("v6", "v7", "v8", "v9", "v10", "v11"):
        output_format = output_format.replace(CONFLICT_FIELD, PROOF_FIELDS)
    if version == "v10":
        output_format = output_format.replace(STOPS_FIELD, DURATION_STOPS_FIELD)
    if version == "v11":
        output_format = output_format.replace(STOPS_FIELD, WORKED_STOPS_FIELD).replace(RETURN_FIELD, WORKED_RETURN_FIELD)
    text = ("You are an itinerary planner. You plan by reasoning, without running code or calling tools. "
            f"Do not write code.\n\n{rules}\n\n{output_format}")
    if version == "v1":
        return text
    answer = EXAMPLE_ANSWER_CODE_TIMES if code_times else EXAMPLE_ANSWER
    if version in ("v6", "v7", "v8", "v9", "v10", "v11"):
        answer = {**answer, "proof_kind": None, "proven": None}
    if version == "v10":
        answer = with_durations(answer, EXAMPLE_INSTANCE)
    if version == "v11":
        answer = with_worked_times(answer, EXAMPLE_INSTANCE)
    reasoning = EXAMPLE_REASONING.replace(EXAMPLE_TRAVEL_TOTAL, "") if version in ("v5", "v6", "v7", "v8", "v9", "v10", "v11") else EXAMPLE_REASONING
    text += ("\n\nWorked example.\n" + render(EXAMPLE_INSTANCE, version)
             + "\n\nReasoning:\n" + reasoning + "\n\nAnswer:\n" + json.dumps(answer))
    if version == "v3":
        text += "\n\n" + APPROACH
    return text


FREE_TEXT_TAIL = "Reason step by step, then end your answer with the final JSON object in a ```json code block."
SCHEMA_TAIL = "Return the itinerary as the JSON object."


def answer_tail(structured: bool) -> str:
    return SCHEMA_TAIL if structured else FREE_TEXT_TAIL


def plan_prompt(instance: dict, version: str, structured: bool) -> str:
    return f"{render(instance, version)}\n\nPlan the itinerary. {answer_tail(structured)}"


def feedback_prompt(instance: dict, version: str, previous_text: str, violations: list[str], structured: bool) -> str:
    listed = "\n".join(f"- {v}" for v in violations)
    return (f"{render(instance, version)}\n\n"
            f"Your previous itinerary was:\n{previous_text}\n\n"
            f"An independent checker found these violations:\n{listed}\n\n"
            f"Produce a corrected, complete itinerary. {answer_tail(structured)}")


def unproven_prompt(instance: dict, version: str, claim: dict, structured: bool) -> str:
    return (f"{render(instance, version)}\n\n"
            f"Your previous answer said no valid itinerary exists, without a proof:\n{claim.get('reason')}\n\n"
            "An estimate or a failed search is not accepted. Build a complete itinerary: assign the POIs to days, "
            "respecting open days and ordering rules, then schedule each day. Answer \"infeasible\" again only "
            f"with proven set to true and one of the listed proof kinds. {answer_tail(structured)}")


IMPROVE_VERSION = "improve_v2"


def plan_breakdown(instance: dict, plan: dict) -> str:
    """Travel per day and the longest legs of the LLM's own plan, worked out from the plan itself."""
    nodes, matrix = instance["travel"]["nodes"], instance["travel"]["minutes"]
    idx = {n: i for i, n in enumerate(nodes)}
    hotel = instance["hotel"]["id"]
    per_day, legs = [], []
    for d, day in enumerate(plan["days"], 1):
        route = [hotel] + [s["poi"] for s in day["stops"]] + [hotel] if day["stops"] else []
        day_legs = [(matrix[idx[a]][idx[b]], d, a, b) for a, b in zip(route, route[1:])]
        per_day.append(f"Day {d} {sum(t for t, *_ in day_legs)}")
        legs.extend(day_legs)
    longest = sorted(legs, key=lambda leg: -leg[0])[:5]  # ties keep route order
    return ("Travel per day: " + ", ".join(per_day) + "\n"
            + "Longest legs: " + "; ".join(f"Day {d} {a} to {b} {t} min" for t, d, a, b in longest))


def improve_prompt(instance: dict, version: str, plan: dict, travel: int, structured: bool) -> str:
    return (f"{render(instance, version)}\n\n"
            f"Your itinerary below is valid and uses {travel} travel minutes in total.\n"
            f"{plan_breakdown(instance, plan)}\n\n{json.dumps(plan)}\n\n"
            "Return a different valid itinerary with less total travel. Do not return the same itinerary: "
            "reorder stops within a day or move POIs between days to shorten the longest legs, while keeping "
            "every rule. An independent checker will keep whichever of the two itineraries is valid and shorter, "
            f"so an attempt that turns out longer costs nothing. {answer_tail(structured)}")


DURATION_CHECK_VERSION = "duration_check_v1"


def plan_visits(plan: dict) -> dict:
    """Each visit of the LLM's own plan by POI: (day number, start, end)."""
    return {s["poi"]: (d, s["start"], s["end"]) for d, day in enumerate(plan["days"], 1) for s in day["stops"]}


def duration_check_prompt(instance: dict, plan: dict, structured: bool) -> str:
    """S9: one narrow question per visit, with the visits in the order of the POI list, so each
    visit's row lines up with its POI's duration instead of following the day's sequence."""
    order = [p["id"] for p in instance["pois"]]
    visits = plan_visits(plan)
    durations = "\n".join(f"{p['id']} {p['duration']}" for p in instance["pois"])
    rows = "\n".join(f"{poi}: Day {visits[poi][0]}, {visits[poi][1]} to {visits[poi][2]}"
                     for poi in sorted(visits, key=lambda p: order.index(p) if p in order else len(order)))
    tail = ("Return the JSON object." if structured
            else "End your answer with the JSON object in a ```json code block.")
    return ("POI durations in minutes, from the POI list:\n" + durations + "\n\n"
            "Visits in a proposed itinerary, in the same POI order (start to end):\n" + rows + "\n\n"
            "Check the length of every visit, in this order. Copy the POI's duration from the list above into "
            "listed_duration. Take it from the list, never from the visit's times. Then write end minus start "
            "into visit_length, and set match to whether the two are equal.\n\n"
            'Output format: {"visits": [{"poi": "P2", "listed_duration": int, "visit_length": int, '
            '"match": true or false}, ...]}, one entry per visit.\n\n' + tail)


def duration_fix_prompt(instance: dict, version: str, plan: dict, mismatched: list[dict], structured: bool) -> str:
    """S9: the plan back to the LLM with the visits its own check found too long or too short.
    Each line quotes the LLM's own lookup, never the instance."""
    visits = plan_visits(plan)
    listed = "\n".join(
        f"- {v['poi']} (Day {visits[v['poi']][0]}): the POI list gives {v['listed_duration']} minutes, but the visit "
        f"runs {visits[v['poi']][1]} to {visits[v['poi']][2]} ({visits[v['poi']][2] - visits[v['poi']][1]} minutes)."
        for v in mismatched if v.get("poi") in visits)
    return (f"{render(instance, version)}\n\n"
            f"Your itinerary was:\n{json.dumps(plan)}\n\n"
            f"Your own check of the visit lengths found these visits that do not last the POI's duration:\n{listed}\n\n"
            "Produce a corrected, complete itinerary in which every visit lasts exactly its POI's duration. "
            "Changing a visit shifts the times after it, so recompute every later arrival, start, end, rest and "
            f"return on that day, and keep every other rule. {answer_tail(structured)}")


TEMPORAL_CHECK_VERSION = "temporal_check_v1"


def temporal_check_prompt(instance: dict, plan: dict, structured: bool) -> str:
    """S10 supplies source values only; the model performs every lookup and comparison."""
    source = [{"poi": p["id"], "duration": p["duration"],
               "hours": [{"day": d, "window": h} for d, h in enumerate(p["hours"], 1)]}
              for p in instance["pois"]]
    visits = [{"poi": stop["poi"], "day": d, "stop": k, "start": stop["start"], "end": stop["end"]}
              for d, day in enumerate(plan["days"], 1) for k, stop in enumerate(day["stops"], 1)]
    tail = ("Return the JSON object." if structured
            else "End your answer with the JSON object in a ```json code block.")
    return (f"Required durations and opening hours from the instance:\n{json.dumps(source)}\n\n"
            f"Scheduled visits, with one-based day and stop numbers:\n{json.dumps(visits)}\n\n"
            "Check every scheduled visit separately, preserving its day and stop number, including repeated POIs. "
            "First copy listed_duration from the source and open/close from that POI's scheduled day. "
            "A null window means closed; copy null for both open and close. "
            "An unknown POI or a day outside the source is a window mismatch; use null open/close "
            "and use 0 for listed_duration only if the POI is unknown. "
            "Copy start and end exactly from the scheduled visit. Work backward: compute implied_start as "
            "end minus listed_duration, then set duration_matches to whether implied_start equals start. "
            "Set window_matches to true only if the POI is open that day, start is at or after open, "
            "and end is at or before close. Equality at the boundaries is allowed. "
            "Do not assume a plan or any previous check is correct. Do not rewrite the itinerary.\n\n"
            'Output format: {"visits": [{"poi": "P2", "day": 1, "stop": 1, "listed_duration": int, '
            '"open": int or null, "close": int or null, "start": int, "end": int, '
            '"implied_start": int, "duration_matches": true or false, "window_matches": true or false}, ...]}. '
            "Return one entry per scheduled visit. " + tail)


def temporal_fix_prompt(instance: dict, version: str, plan: dict, flagged: list[dict], structured: bool) -> str:
    """Quote the model's own findings without calculating or correcting them in code."""
    return (f"{render(instance, version)}\n\nYour itinerary was:\n{json.dumps(plan)}\n\n"
            f"Your temporal check flagged these visits:\n{json.dumps(flagged)}\n\n"
            "Use the instance to correct the flagged duration or opening-hours inconsistencies. "
            "Return a complete itinerary, preserving every required visit and the number of days. "
            "Keep unaffected visits unchanged where possible. When changing times, account for travel, "
            "all subsequent visits, rest and the hotel return, and preserve all other constraints. "
            "Do not shorten required visits, invent opening hours or introduce waiting. "
            f"{answer_tail(structured)}")


VERIFY_FORMAT = """\
Output format: a single JSON object.
{
  "verdict": "correct" or "incorrect",
  "issues": [list of rule violations you found, empty if none],
  "revised": the itinerary JSON object, unchanged if correct, corrected if not
}"""


def verify_prompt(instance: dict, version: str, plan_text: str, structured: bool) -> str:
    tail = ("Return the JSON object." if structured
            else "Reason step by step, then end your answer with the JSON object in a ```json code block.")
    return (f"{render(instance, version)}\n\n"
            f"Proposed itinerary:\n{plan_text}\n\n"
            "Verify this itinerary against every rule: recompute each arrival, start, end and return time "
            "from the travel matrix, and check windows, ordering, leg limits, rest and coverage.\n\n"
            f"{VERIFY_FORMAT}\n\n{tail}")
