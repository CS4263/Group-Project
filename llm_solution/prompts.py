"""Prompts for the planner. Bump PROMPT_VERSION whenever any text here changes,
so results stay attributable to the prompt that produced them."""

import json

PROMPT_VERSION = "v1"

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

SYSTEM = f"""\
You are an itinerary planner. You plan by reasoning, without running code or calling tools. Do not write code.

{RULES}

{FORMAT}"""

FREE_TEXT_TAIL = "Reason step by step, then end your answer with the final JSON object in a ```json code block."
SCHEMA_TAIL = "Return the itinerary as the JSON object."


def instance_text(instance: dict) -> str:
    return "Instance:\n" + json.dumps(instance, indent=1)


def answer_tail(structured: bool) -> str:
    return SCHEMA_TAIL if structured else FREE_TEXT_TAIL


def plan_prompt(instance: dict, structured: bool) -> str:
    return f"{instance_text(instance)}\n\nPlan the itinerary. {answer_tail(structured)}"


def feedback_prompt(instance: dict, previous_text: str, violations: list[str], structured: bool) -> str:
    listed = "\n".join(f"- {v}" for v in violations)
    return (f"{instance_text(instance)}\n\n"
            f"Your previous itinerary was:\n{previous_text}\n\n"
            f"An independent checker found these violations:\n{listed}\n\n"
            f"Produce a corrected, complete itinerary. {answer_tail(structured)}")


VERIFY_FORMAT = """\
Output format: a single JSON object.
{
  "verdict": "correct" or "incorrect",
  "issues": [list of rule violations you found, empty if none],
  "revised": the itinerary JSON object, unchanged if correct, corrected if not
}"""


def verify_prompt(instance: dict, plan_text: str, structured: bool) -> str:
    tail = ("Return the JSON object." if structured
            else "Reason step by step, then end your answer with the JSON object in a ```json code block.")
    return (f"{instance_text(instance)}\n\n"
            f"Proposed itinerary:\n{plan_text}\n\n"
            "Verify this itinerary against every rule: recompute each arrival, start, end and return time "
            "from the travel matrix, and check windows, ordering, leg limits, rest and coverage.\n\n"
            f"{VERIFY_FORMAT}\n\n{tail}")
