"""Fill in visit times for an itinerary whose order, hotel departure and rest
length were chosen by the LLM (the code_times option).

This makes no choices. With no waiting and no lingering, every time follows
from the LLM's choices by addition; whether the result is valid is left to
the checker.
"""


def expand(instance: dict, plan: dict) -> tuple[dict | None, str | None]:
    """Turn {"depart", "order", "rest": {"after", "minutes"}} days into the full
    itinerary format. Returns (itinerary, error)."""
    if plan.get("status") != "plan":
        return plan, None
    nodes = instance["travel"]["nodes"]
    idx = {n: i for i, n in enumerate(nodes)}
    matrix = instance["travel"]["minutes"]
    duration = {p["id"]: p["duration"] for p in instance["pois"]}
    hotel = instance["hotel"]["id"]
    days = []
    try:
        for d, day in enumerate(plan["days"], 1):
            order, rest = day["order"], day.get("rest")
            unknown = [pid for pid in order if pid not in duration]
            if unknown:
                return None, f"Day {d}: {', '.join(unknown)} is not a POI in this instance."
            if not order:
                days.append({"depart": None, "stops": [], "rest": None, "return": None})
                continue
            clock, prev, stops, full_rest = day["depart"], hotel, [], None
            for pid in order:
                start = clock + matrix[idx[prev]][idx[pid]]
                stops.append({"poi": pid, "start": start, "end": start + duration[pid]})
                clock = start + duration[pid]
                if rest is not None and rest["after"] == pid:
                    full_rest = {"after": pid, "start": clock, "end": clock + rest["minutes"]}
                    clock += rest["minutes"]
                prev = pid
            if rest is not None and full_rest is None:
                return None, f"Day {d}: the rest block is after {rest['after']}, which is not visited that day."
            days.append({"depart": day["depart"], "stops": stops, "rest": full_rest,
                         "return": clock + matrix[idx[prev]][idx[hotel]]})
    except (KeyError, TypeError) as e:
        return None, f"The itinerary does not match the output format ({e!r})."
    return {**plan, "days": days}, None
