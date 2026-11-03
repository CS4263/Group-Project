"""Independent checker. It validates a supplied itinerary against the rules in
docs/SCHEMA.md and reports each violation precisely.

It never proposes a new order, shifts times, or searches for a fix. Any
revised itinerary must come from the LLM.
"""

from dataclasses import dataclass, field


@dataclass
class Violation:
    code: str
    message: str


@dataclass
class CheckResult:
    valid: bool
    violations: list[Violation] = field(default_factory=list)
    travel: int | None = None  # total travel of the routes, if they could be read

    def to_dict(self) -> dict:
        return {
            "valid": self.valid,
            "violations": [{"code": v.code, "message": v.message} for v in self.violations],
            "travel": self.travel,
        }


def is_int(x) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def check_structure(instance: dict, plan) -> list[Violation]:
    """Shape checks. If any fail, the timing checks are not meaningful."""
    out = []
    if not isinstance(plan, dict):
        return [Violation("format", "The itinerary is not a JSON object.")]
    if plan.get("status") != "plan":
        return [Violation("format", 'The itinerary status must be "plan".')]
    days = plan.get("days")
    n_days = instance["meta"]["days"]
    if not isinstance(days, list) or len(days) != n_days:
        return [Violation("day_count", f"The trip has {n_days} day(s), so 'days' must list exactly {n_days} entries.")]
    for d, day in enumerate(days, 1):
        if not isinstance(day, dict) or not isinstance(day.get("stops"), list):
            out.append(Violation("format", f"Day {d}: each day needs a 'stops' list."))
            continue
        if any(key not in day for key in ("depart", "return", "rest")):
            out.append(Violation("format", f"Day {d}: 'depart', 'return' and 'rest' fields are required."))
        for s in day["stops"]:
            if not (isinstance(s, dict) and isinstance(s.get("poi"), str) and is_int(s.get("start")) and is_int(s.get("end"))):
                out.append(Violation("format", f"Day {d}: every stop needs 'poi' (string), 'start' and 'end' (integers)."))
                break
        if day["stops"]:
            if not (is_int(day.get("depart")) and is_int(day.get("return"))):
                out.append(Violation("format", f"Day {d}: a day with visits needs integer 'depart' and 'return'."))
        else:
            times = [day.get("depart"), day.get("return")]
            if any(t is not None and not is_int(t) for t in times):
                out.append(Violation("format", f"Day {d}: empty-day times must be null or integers."))
            elif any(t is not None and not 0 <= t <= 1440 for t in times):
                out.append(Violation("day_bounds", f"Day {d}: empty-day times must be within 0 to 1440."))
            elif all(t is not None for t in times) and times[1] < times[0]:
                out.append(Violation("time_mismatch", f"Day {d}: return cannot precede departure."))
        rest = day.get("rest")
        if rest is not None and not (isinstance(rest, dict) and isinstance(rest.get("after"), str)
                                     and is_int(rest.get("start")) and is_int(rest.get("end"))):
            out.append(Violation("format", f"Day {d}: 'rest' must be null or have 'after' (string), 'start' and 'end' (integers)."))
    return out


def check(instance: dict, plan) -> CheckResult:
    violations = check_structure(instance, plan)
    if violations:
        return CheckResult(False, violations)

    pois = {p["id"]: p for p in instance["pois"]}
    nodes = instance["travel"]["nodes"]
    idx = {n: i for i, n in enumerate(nodes)}
    matrix = instance["travel"]["minutes"]
    hotel = instance["hotel"]["id"]
    c = instance["constraints"]
    max_leg, min_rest, max_wait = c["max_leg_travel"], c["min_rest"], c["max_wait"]

    # Coverage: every POI exactly once, nothing invented.
    position = {}
    for d, day in enumerate(plan["days"]):
        for i, s in enumerate(day["stops"]):
            pid = s["poi"]
            if pid not in pois:
                violations.append(Violation("unknown_poi", f"Day {d + 1}: {pid} is not a POI in this instance."))
            elif pid in position:
                violations.append(Violation("duplicate_poi", f"{pid} is visited more than once."))
            else:
                position[pid] = (d, i)
    for pid in pois:
        if pid not in position:
            violations.append(Violation("missing_poi", f"{pid} is never visited."))
    if any(v.code == "unknown_poi" for v in violations):
        return CheckResult(False, violations)

    travel = 0
    for d, day in enumerate(plan["days"]):
        stops, rest = day["stops"], day["rest"]
        label = f"Day {d + 1}"
        if not stops:
            if rest is not None:
                violations.append(Violation("rest_placement", f"{label}: there are no visits, so 'rest' must be null."))
            continue

        def leg(a, b):
            nonlocal travel
            t = matrix[idx[a]][idx[b]]
            travel += t
            if max_leg is not None and t > max_leg:
                violations.append(Violation("max_leg", f"{label}: the leg {a} to {b} takes {t} minutes, above the limit of {max_leg}."))
            return t

        # Rest block rules.
        stop_ids = [s["poi"] for s in stops]
        if rest is not None:
            if min_rest is None:
                violations.append(Violation("rest_not_allowed", f"{label}: this instance has no rest requirement, so no rest block is allowed (no lingering)."))
            elif rest["after"] not in stop_ids[:-1]:
                violations.append(Violation("rest_placement", f"{label}: the rest block must come after a visit that is followed by another visit on the same day; {rest['after']} is not such a visit."))
            elif rest["end"] - rest["start"] < min_rest:
                violations.append(Violation("rest_too_short", f"{label}: the rest block lasts {rest['end'] - rest['start']} minutes, below the minimum of {min_rest}."))
        elif min_rest is not None and len(stops) >= 2:
            violations.append(Violation("rest_missing", f"{label}: the day has {len(stops)} visits, so it needs one rest block of at least {min_rest} minutes between two visits."))

        if day["depart"] < 0:
            violations.append(Violation("day_bounds", f"{label}: hotel departure at minute {day['depart']} is before 0."))

        clock, prev = day["depart"], hotel
        for s in stops:
            pid = s["poi"]
            arrival = clock + leg(prev, pid)
            hours = pois[pid]["hours"][d]
            if hours is None:
                violations.append(Violation("closed_day", f"{label}: {pid} is closed on this day."))
            if s["start"] < arrival:
                violations.append(Violation("time_mismatch", f"{label}: {pid} starts at minute {s['start']}, but the traveller only arrives at minute {arrival}."))
            elif s["start"] > arrival:
                wait = s["start"] - arrival
                if max_wait is None:
                    violations.append(Violation("waiting", f"{label}: the traveller arrives at {pid} at minute {arrival} but the visit starts at minute {s['start']}; waiting is not allowed."))
                elif wait > max_wait:
                    violations.append(Violation("waiting", f"{label}: the traveller waits {wait} minutes at {pid}, above the limit of {max_wait}."))
            if hours is not None:
                if max_wait is None and arrival < hours["open"]:
                    violations.append(Violation("early_arrival", f"{label}: the traveller arrives at {pid} at minute {arrival}, before it opens at minute {hours['open']}."))
                if s["start"] < hours["open"]:
                    violations.append(Violation("window_open", f"{label}: the visit to {pid} starts at minute {s['start']}, before it opens at minute {hours['open']}."))
                if s["end"] > hours["close"]:
                    violations.append(Violation("window_close", f"{label}: {pid} closes at minute {hours['close']}, but the visit ends at minute {s['end']}."))
            duration = pois[pid]["duration"]
            if s["end"] - s["start"] != duration:
                violations.append(Violation("duration", f"{label}: the visit to {pid} runs {s['end'] - s['start']} minutes, but it must last exactly {duration}."))
            clock = s["end"]
            if rest is not None and rest["after"] == pid:
                if rest["start"] != s["end"]:
                    violations.append(Violation("rest_timing", f"{label}: the rest block must start when the visit to {pid} ends (minute {s['end']}), not at minute {rest['start']}."))
                clock = rest["end"]
            prev = pid

        back = clock + leg(prev, hotel)
        if day["return"] != back:
            violations.append(Violation("time_mismatch", f"{label}: the traveller reaches the hotel at minute {back}, but the plan says minute {day['return']}."))
        if back > 1440:
            violations.append(Violation("day_bounds", f"{label}: the traveller returns to the hotel at minute {back}, after midnight (1440)."))

    if c["ordering"]:
        for rule in c["ordering"]:
            b, a = rule["before"], rule["after"]
            if b in position and a in position and position[b] >= position[a]:
                violations.append(Violation("ordering", f"{b} must be visited before {a}, but it is visited after it."))

    return CheckResult(not violations, violations, travel)
