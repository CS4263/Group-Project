"""Checker tests on hand-built schedules for the example instance in docs/SCHEMA.md."""

import copy

import pytest

from llm_solution.checker import check

INSTANCE = {
    "meta": {"size": 3, "days": 2},
    "hotel": {"id": "H", "name": "Hotel"},
    "pois": [
        {"id": "P1", "name": "Museum", "duration": 60,
         "hours": [{"open": 600, "close": 1020}, {"open": 600, "close": 1020}]},
        {"id": "P2", "name": "Garden", "duration": 60,
         "hours": [{"open": 540, "close": 720}, None]},
        {"id": "P3", "name": "Market", "duration": 60,
         "hours": [None, {"open": 960, "close": 1260}]},
    ],
    "travel": {
        "nodes": ["H", "P1", "P2", "P3"],
        "minutes": [[0, 20, 35, 25], [20, 0, 15, 30], [35, 15, 0, 20], [25, 30, 20, 0]],
    },
    "constraints": {"ordering": [{"before": "P1", "after": "P3"}],
                    "max_leg_travel": 40, "min_rest": 60, "max_wait": None},
}

VALID = {
    "status": "plan",
    "days": [
        {"depart": 505,
         "stops": [{"poi": "P2", "start": 540, "end": 600}, {"poi": "P1", "start": 675, "end": 735}],
         "rest": {"after": "P2", "start": 600, "end": 660},
         "return": 755},
        {"depart": 935, "stops": [{"poi": "P3", "start": 960, "end": 1020}], "rest": None, "return": 1045},
    ],
    "reason": None,
    "conflict_pois": None,
}


def codes(result):
    return {v.code for v in result.violations}


def mutate(fn, instance=INSTANCE):
    plan = copy.deepcopy(VALID)
    fn(plan)
    return check(instance, plan)


def test_valid_plan():
    result = check(INSTANCE, VALID)
    assert result.valid, result.violations
    assert result.travel == 120


def test_non_plan_status_is_invalid():
    result = check(INSTANCE, {"status": "infeasible", "days": None})
    assert codes(result) == {"format"}


def test_wrong_day_count():
    assert codes(mutate(lambda p: p["days"].pop())) == {"day_count"}


def test_missing_and_duplicate():
    def f(p):
        p["days"][1]["stops"][0]["poi"] = "P2"
    assert {"missing_poi", "duplicate_poi"} <= codes(mutate(f))


def test_unknown_poi():
    def f(p):
        p["days"][1]["stops"][0]["poi"] = "P9"
    assert "unknown_poi" in codes(mutate(f))


def test_early_arrival_and_waiting():
    def f(p):
        p["days"][0]["depart"] = 495  # arrive P2 at 530, opens 540
    assert {"early_arrival", "waiting"} <= codes(mutate(f))


def test_start_before_arrival():
    def f(p):
        p["days"][0]["stops"][1].update(start=670, end=730)
        p["days"][0]["return"] = 750
    assert "time_mismatch" in codes(mutate(f))


def test_window_close():
    def f(p):
        d = p["days"][0]
        d["rest"]["end"] = 1000
        d["stops"][1].update(start=1015, end=1075)
        d["return"] = 1095
    result = mutate(f)
    assert codes(result) == {"window_close"}
    assert "P1 closes at minute 1020, but the visit ends at minute 1075" in result.violations[0].message


def test_wrong_duration():
    def f(p):
        p["days"][1]["stops"][0]["end"] = 1010
        p["days"][1]["return"] = 1035
    assert codes(mutate(f)) == {"duration"}


def test_closed_day():
    def f(p):
        p["days"][0]["stops"], p["days"][1]["stops"] = (
            [{"poi": "P3", "start": 530, "end": 590}, {"poi": "P1", "start": 680, "end": 740}],
            [{"poi": "P2", "start": 960, "end": 1020}])
    assert "closed_day" in codes(mutate(f))


def test_ordering():
    def f(p):
        p["days"][0], p["days"][1] = (
            {"depart": 505, "stops": [{"poi": "P2", "start": 540, "end": 600}], "rest": None, "return": 635},
            {"depart": 935, "stops": [{"poi": "P3", "start": 960, "end": 1020}, {"poi": "P1", "start": 1110, "end": 1170}],
             "rest": {"after": "P3", "start": 1020, "end": 1080}, "return": 1190})
    assert "ordering" in codes(mutate(f))


def test_max_leg():
    tight = copy.deepcopy(INSTANCE)
    tight["constraints"]["max_leg_travel"] = 30
    result = mutate(lambda p: None, instance=tight)
    assert codes(result) == {"max_leg"}  # H to P2 is 35


def test_rest_missing():
    def f(p):
        d = p["days"][0]
        d["rest"] = None
        d["stops"][1].update(start=615, end=675)
        d["return"] = 695
    assert codes(mutate(f)) == {"rest_missing"}


def test_rest_too_short():
    def f(p):
        d = p["days"][0]
        d["rest"]["end"] = 630
        d["stops"][1].update(start=645, end=705)
        d["return"] = 725
    assert codes(mutate(f)) == {"rest_too_short"}


def test_rest_after_last_visit():
    def f(p):
        p["days"][0]["rest"]["after"] = "P1"
    assert "rest_placement" in codes(mutate(f))


def test_rest_not_allowed_without_min_rest():
    loose = copy.deepcopy(INSTANCE)
    loose["constraints"]["min_rest"] = None
    assert "rest_not_allowed" in codes(mutate(lambda p: None, instance=loose))


def test_rest_must_start_when_visit_ends():
    def f(p):
        p["days"][0]["rest"].update(start=610, end=660)
    assert "rest_timing" in codes(mutate(f))


def test_return_after_midnight():
    def f(p):
        d = p["days"][1]
        d["depart"], d["stops"][0]["start"], d["stops"][0]["end"], d["return"] = 1175, 1200, 1260, 1285
    assert codes(mutate(f)) == set()
    late = copy.deepcopy(INSTANCE)
    late["pois"][2]["hours"][1]["close"] = 1440
    late["travel"]["minutes"][3][0] = 200

    def g(p):
        d = p["days"][1]
        d["depart"], d["stops"][0]["start"], d["stops"][0]["end"], d["return"] = 1335, 1360, 1420, 1620
    assert "day_bounds" in codes(mutate(g, instance=late))


@pytest.mark.parametrize("bad", [None, [], "plan", {"status": "plan", "days": [{"stops": "x"}, {}]}])
def test_malformed(bad):
    assert not check(INSTANCE, bad).valid


@pytest.mark.parametrize("field", ["depart", "return", "rest"])
def test_missing_day_fields_are_invalid(field):
    plan = copy.deepcopy(VALID)
    del plan["days"][1][field]
    assert "format" in codes(check(INSTANCE, plan))


def with_empty_day():
    instance, plan = copy.deepcopy(INSTANCE), copy.deepcopy(VALID)
    instance["meta"]["days"] += 1
    for poi in instance["pois"]:
        poi["hours"].append(None)
    plan["days"].append({"stops": [], "rest": None, "depart": None, "return": None})
    return instance, plan


@pytest.mark.parametrize("depart,returned", [(None, None), (0, 0), (0, 1440)])
def test_empty_day_valid_times(depart, returned):
    instance, plan = with_empty_day()
    plan["days"][-1].update(depart=depart, **{"return": returned})
    assert check(instance, plan).valid


@pytest.mark.parametrize("field,value", [("depart", -1), ("return", 1441), ("depart", True), ("return", "noon")])
def test_empty_day_rejects_invalid_times(field, value):
    instance, plan = with_empty_day()
    plan["days"][-1][field] = value
    assert not check(instance, plan).valid


def test_empty_day_rejects_return_before_departure():
    instance, plan = with_empty_day()
    plan["days"][-1].update(depart=600, **{"return": 500})
    assert not check(instance, plan).valid


def test_exact_window_and_leg_boundaries_are_valid():
    instance = copy.deepcopy(INSTANCE)
    for d, day in enumerate(VALID["days"]):
        for stop in day["stops"]:
            poi = next(p for p in instance["pois"] if p["id"] == stop["poi"])
            poi["hours"][d] = {"open": stop["start"], "close": stop["end"]}
    instance["constraints"]["max_leg_travel"] = 35
    assert check(instance, VALID).valid


def test_asymmetric_return_leg_is_checked_in_correct_direction():
    instance = copy.deepcopy(INSTANCE)
    instance["travel"]["minutes"][3][0] = 26
    assert "time_mismatch" in codes(check(instance, VALID))
    plan = copy.deepcopy(VALID)
    plan["days"][1]["return"] += 1
    assert check(instance, plan).valid


@pytest.mark.parametrize("offset", [-1, 1])
def test_rest_duration_can_exceed_minimum_but_cannot_be_shorter(offset):
    plan = copy.deepcopy(VALID)
    plan["days"][0]["rest"]["end"] += offset
    plan["days"][0]["stops"][1]["start"] += offset
    plan["days"][0]["stops"][1]["end"] += offset
    plan["days"][0]["return"] += offset
    assert check(INSTANCE, plan).valid == (offset > 0)
