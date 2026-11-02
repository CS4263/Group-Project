"""Workflow control logic, driven by a scripted fake client instead of a model."""

import copy
import dataclasses
import json

import pytest

from llm_solution import prompts
from llm_solution.evaluate import run_one
from llm_solution.llm_client import CallFailed, LLMResponse
from llm_solution.parser import parse_response
from llm_solution.tests.test_checker import INSTANCE, VALID
from llm_solution.timing import expand
from llm_solution.workflow import CONFIGS, Config, Planner

BROKEN = copy.deepcopy(VALID)
BROKEN["days"][1]["stops"] = []  # P3 never visited
OTHER_ROUTE = copy.deepcopy(BROKEN)
OTHER_ROUTE["days"][0]["stops"].reverse()


def reply(obj) -> str:
    return "Reasoning...\n```json\n" + json.dumps(obj) + "\n```"


class FakeClient:
    def __init__(self, texts):
        self.texts = list(texts)
        self.prompts = []

    def call(self, system, user, json_schema=None):
        self.prompts.append(user)
        return LLMResponse(self.texts.pop(0), None, "fake", 1.0, 10, 5)


def run(config, texts):
    client = FakeClient(texts)
    return Planner(client, CONFIGS[config]).run(INSTANCE), client


def test_baseline_returns_whatever_the_model_says():
    result, _ = run("baseline", [reply(BROKEN)])
    assert result.returned == BROKEN and result.abstain_reason is None


def test_planner_never_sees_instance_id():
    instance = dict(INSTANCE, id="T1_d1_n10_b008_dur60_a")
    client = FakeClient([reply(VALID)])
    Planner(client, CONFIGS["baseline"]).run(instance)
    assert "T1_d1" not in client.prompts[0]


def test_checker_reject_withholds_invalid():
    result, _ = run("checker_reject", [reply(BROKEN)])
    assert result.returned is None and result.abstain_reason == "checker_rejected"


def test_checker_retry_feeds_violations_back():
    result, client = run("checker_retry", [reply(BROKEN), reply(VALID)])
    assert result.returned == VALID
    assert "P3 is never visited." in client.prompts[1]


def test_checker_retry_abstains_after_cap():
    result, client = run("checker_retry", [reply(BROKEN)] * 6)
    assert result.abstain_reason == "checker_rejected" and len(client.prompts) == 6


def test_infeasible_claim_is_returned_not_retried():
    claim = {"status": "infeasible", "days": None, "reason": "x", "conflict_pois": ["P1"]}
    result, client = run("checker_retry", [reply(claim)])
    assert result.returned == claim and len(client.prompts) == 1


def test_self_verify_uses_revision():
    review = {"verdict": "incorrect", "issues": ["P3 missing"], "revised": VALID}
    ok = {"verdict": "correct", "issues": [], "revised": VALID}
    result, _ = run("self_verify", [reply(BROKEN), reply(review), reply(ok)])
    assert result.returned == VALID


def test_self_consistency_majority():
    result, _ = run("self_consistency", [reply(VALID)] * 3 + [reply(BROKEN)] * 2)
    assert result.returned == VALID


def test_self_consistency_abstains_without_majority():
    texts = [reply(VALID)] * 2 + [reply(BROKEN)] * 2 + [reply(OTHER_ROUTE)]
    result, _ = run("self_consistency", texts)
    assert result.abstain_reason == "no_agreement"


def test_code_response_is_rejected():
    obj, error = parse_response("```python\nprint(1)\n```\n" + reply(VALID), None)
    assert obj is None and "code" in error


def test_code_times_expands_choices_into_full_itinerary():
    compact = {
        "status": "plan",
        "days": [{"depart": 505, "order": ["P2", "P1"], "rest": {"after": "P2", "minutes": 60}},
                 {"depart": 935, "order": ["P3"], "rest": None}],
        "reason": None, "conflict_pois": None,
    }
    client = FakeClient([reply(compact)])
    result = Planner(client, Config(code_times=True)).run(INSTANCE)
    assert result.returned == VALID


def test_code_times_rejects_unknown_poi():
    plan, error = expand(INSTANCE, {"status": "plan", "days": [{"depart": 0, "order": ["P9"], "rest": None}]})
    assert plan is None and "P9" in error


def test_v1_prompt_unchanged():
    assert prompts.plan_prompt(INSTANCE, "v1", False).startswith("Instance:\n{")
    assert "Worked example" not in prompts.system_prompt("v1", False)


def test_v2_and_v3_render_readable_instance():
    text = prompts.render(INSTANCE, "v2")
    assert "P2 60 min: Day 1 540 to 720 (latest start 660); Day 2 closed" in text
    assert "H: P1 20, P2 35, P3 25" in text
    assert "Worked example" in prompts.system_prompt("v2", False)
    assert "Suggested approach" in prompts.system_prompt("v3", True)
    assert "Suggested approach" not in prompts.system_prompt("v2", True)


class FailingClient:
    def call(self, system, user, json_schema=None):
        raise CallFailed("You've hit your monthly spend limit")


def test_call_failure_stops_run_without_saving(tmp_path):
    planner = Planner(FailingClient(), CONFIGS["checker_retry"])
    with pytest.raises(CallFailed):
        run_one(planner, "case_001", 0, tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_v4_is_v2_with_only_the_infeasibility_rule_changed():
    v2, v4 = prompts.system_prompt("v2", False), prompts.system_prompt("v4", False)
    assert prompts.INFEASIBLE_RULE in v2 and prompts.INFEASIBLE_RULE not in v4
    assert v4 == v2.replace(prompts.INFEASIBLE_RULE, prompts.STRICT_INFEASIBLE_RULE)
    assert prompts.render(INSTANCE, "v4") == prompts.render(INSTANCE, "v2")


# Valid but longer than VALID: P1 moves to Day 2 (travel 145 against 120).
WORSE = {
    "status": "plan",
    "days": [
        {"depart": 505, "stops": [{"poi": "P2", "start": 540, "end": 600}], "rest": None, "return": 635},
        {"depart": 870,
         "stops": [{"poi": "P1", "start": 890, "end": 950}, {"poi": "P3", "start": 1040, "end": 1100}],
         "rest": {"after": "P1", "start": 950, "end": 1010}, "return": 1125},
    ],
    "reason": None,
    "conflict_pois": None,
}


def test_improve_keeps_a_shorter_valid_plan():
    result, client = run("schema_retry_improve", [reply(WORSE), reply(VALID)])
    assert result.returned == VALID
    assert "uses 145 travel minutes" in client.prompts[1]


def test_improve_keeps_original_when_revision_is_invalid():
    result, _ = run("schema_retry_improve", [reply(WORSE), reply(BROKEN)])
    assert result.returned == WORSE


def test_improve_prompt_demands_a_different_plan_and_shows_its_own_breakdown():
    _, client = run("schema_retry_improve", [reply(WORSE), reply(VALID)])
    prompt = client.prompts[1]
    assert "Do not return the same itinerary" in prompt
    assert "return the same itinerary." not in prompt
    assert "Travel per day: Day 1 70, Day 2 75" in prompt
    assert "Longest legs: Day 1 H to P2 35 min; Day 1 P2 to H 35 min" in prompt


def test_improve_attempt_is_tagged_with_its_prompt_version():
    result, _ = run("schema_retry_improve", [reply(WORSE), reply(VALID)])
    assert result.attempts[-1]["prompt_version"] == "v1+improve_v2"


def test_cases_are_listed_by_prefix():
    from llm_solution.evaluate import parse_cases
    assert parse_cases("1-2", "impossible") == ["impossible_001", "impossible_002"]
    assert len(parse_cases(None)) == 72


def test_scoring_with_constraint_satisfaction_answer_keys():
    from llm_solution.evaluate import score
    solvable, unsolvable = {"solvable": True, "infeasibility_type": None}, {"solvable": False}
    claim = {"status": "infeasible", "days": None, "reason": "x", "conflict_pois": ["P1"]}
    plan_run = {"returned": VALID, "abstain_reason": None, "attempts": []}
    claim_run = {"returned": claim, "abstain_reason": None, "attempts": []}
    result = score(INSTANCE, solvable, plan_run)
    assert result["outcome"] == "valid" and result["gap"] is None and result["travel"] == 120
    assert score(INSTANCE, solvable, claim_run)["outcome"] == "false_infeasible"
    assert score(INSTANCE, unsolvable, claim_run)["outcome"] == "correct_infeasible"


def test_v5_drops_the_objective_and_keeps_the_strict_infeasibility_rule():
    v4, v5 = prompts.system_prompt("v4", False), prompts.system_prompt("v5", False)
    assert prompts.OBJECTIVE_RULE in v4 and prompts.OBJECTIVE_RULE not in v5
    assert prompts.GOAL_RULE in v5 and prompts.STRICT_INFEASIBLE_RULE in v5
    assert prompts.EXAMPLE_TRAVEL_TOTAL not in v5
    assert v5 == v4.replace(prompts.OBJECTIVE_RULE, prompts.GOAL_RULE).replace(prompts.EXAMPLE_TRAVEL_TOTAL, "")
    assert prompts.render(INSTANCE, "v5") == prompts.render(INSTANCE, "v2")


def test_v6_replaces_the_infeasibility_rule_with_the_proof_rule():
    v5, v6 = prompts.system_prompt("v5", False), prompts.system_prompt("v6", False)
    assert prompts.PROOF_RULE in v6 and prompts.STRICT_INFEASIBLE_RULE not in v6
    assert '"proven"' in v6 and '"proven"' not in v5
    assert prompts.render(INSTANCE, "v6") == prompts.render(INSTANCE, "v5")


UNPROVEN = {"status": "infeasible", "days": None, "reason": "looks too tight", "conflict_pois": None,
            "proof_kind": "capacity_bound", "proven": False}
PROVEN = dict(UNPROVEN, reason="P1 is closed on every day", proof_kind="always_closed", proven=True)


def run_proof(texts):
    client = FakeClient(texts)
    return Planner(client, dataclasses.replace(CONFIGS["schema_proof"], prompt="v6")).run(INSTANCE), client


def test_unproven_claim_gets_one_more_call_asking_for_a_plan():
    result, client = run_proof([reply(UNPROVEN), reply(VALID)])
    assert result.returned == VALID and len(client.prompts) == 2
    assert "looks too tight" in client.prompts[1]
    assert result.attempts[1]["role"] == "unproven"


def test_proven_claim_is_returned_without_another_call():
    result, client = run_proof([reply(PROVEN)])
    assert result.returned == PROVEN and len(client.prompts) == 1


def test_a_second_unproven_claim_is_returned_as_is():
    result, client = run_proof([reply(UNPROVEN), reply(UNPROVEN)])
    assert result.returned == UNPROVEN and len(client.prompts) == 2


def test_proof_retry_ignores_the_checker():
    result, client = run_proof([reply(BROKEN)])
    assert result.returned == BROKEN and len(client.prompts) == 1


def test_v7_is_v6_plus_the_audit_rule():
    v6, v7 = prompts.system_prompt("v6", False), prompts.system_prompt("v7", False)
    assert prompts.AUDIT_RULE not in v6
    assert v7 == v6.replace(prompts.PROOF_RULE, prompts.PROOF_RULE + "\n" + prompts.AUDIT_RULE)
    assert prompts.render(INSTANCE, "v7") == prompts.render(INSTANCE, "v6")


def run_proof_verify(texts):
    client = FakeClient(texts)
    config = dataclasses.replace(CONFIGS["schema_proof_verify"], prompt="v6")
    return Planner(client, config).run(INSTANCE), client


def test_proof_verify_reviews_a_plan_once():
    review = {"verdict": "incorrect", "issues": ["P3 missing"], "revised": VALID}
    result, client = run_proof_verify([reply(BROKEN), reply(review)])
    assert result.returned == VALID and len(client.prompts) == 2
    assert result.attempts[1]["role"] == "verify"


def test_proof_verify_does_not_review_a_proven_claim():
    result, client = run_proof_verify([reply(PROVEN)])
    assert result.returned == PROVEN and len(client.prompts) == 1


def test_proof_verify_reviews_the_plan_from_the_retry():
    ok = {"verdict": "correct", "issues": [], "revised": VALID}
    result, client = run_proof_verify([reply(UNPROVEN), reply(VALID), reply(ok)])
    assert result.returned == VALID
    assert [a["role"] for a in result.attempts] == ["plan", "unproven", "verify"]


def run_recheck(texts):
    client = FakeClient(texts)
    config = dataclasses.replace(CONFIGS["schema_proof_verify_recheck"], prompt="v6")
    return Planner(client, config).run(INSTANCE), client


def test_recheck_confirms_the_review_fix():
    flagged = {"verdict": "incorrect", "issues": ["P3 missing"], "revised": VALID}
    ok = {"verdict": "correct", "issues": [], "revised": VALID}
    result, client = run_recheck([reply(BROKEN), reply(flagged), reply(ok)])
    assert result.returned == VALID and result.abstain_reason is None
    assert [a["role"] for a in result.attempts] == ["plan", "verify", "recheck"]
    assert json.dumps(VALID) in client.prompts[2]  # the recheck reviews the revised plan


def test_recheck_abstains_when_still_incorrect():
    flagged = {"verdict": "incorrect", "issues": ["P3 missing"], "revised": BROKEN}
    result, _ = run_recheck([reply(BROKEN), reply(flagged), reply(flagged)])
    assert result.returned is None and result.abstain_reason == "flagged_by_review"


def test_recheck_abstains_when_the_review_gives_no_revision():
    flagged = {"verdict": "incorrect", "issues": ["P3 missing"], "revised": None}
    result, client = run_recheck([reply(BROKEN), reply(flagged)])
    assert result.returned is None and result.abstain_reason == "flagged_by_review"
    assert len(client.prompts) == 2


def test_recheck_skipped_when_the_review_says_correct():
    ok = {"verdict": "correct", "issues": [], "revised": BROKEN}
    result, client = run_recheck([reply(BROKEN), reply(ok)])
    assert result.returned == BROKEN and len(client.prompts) == 2  # the checker is never consulted


def test_v8_lists_only_allowed_legs_nearest_first():
    instance = copy.deepcopy(INSTANCE)
    instance["constraints"]["max_leg_travel"] = 25
    text = prompts.render(instance, "v8")
    assert "H: P1 20, P3 25" in text and "P2: P1 15, P3 20" in text
    assert "P1: P2 15, H 20" in text and "max_leg_travel (25)" in text
    assert text.split("Travel minutes")[0] == prompts.render(instance, "v6").split("Travel minutes")[0]
    v6, v8 = prompts.system_prompt("v6", False), prompts.system_prompt("v8", False)
    example = prompts.EXAMPLE_INSTANCE
    assert v8 == v6.replace(prompts.render(example, "v6"), prompts.render(example, "v8"))


def test_v8_without_a_leg_limit_matches_v6():
    instance = copy.deepcopy(INSTANCE)
    instance["constraints"]["max_leg_travel"] = None
    assert prompts.render(instance, "v8") == prompts.render(instance, "v6")


def test_v9_lists_only_allowed_legs_in_the_v6_order():
    instance = copy.deepcopy(INSTANCE)
    instance["constraints"]["max_leg_travel"] = 25
    text = prompts.render(instance, "v9")
    assert "H: P1 20, P3 25" in text and "P1: H 20, P2 15" in text and "max_leg_travel (25)" in text
    assert text.split("Travel minutes")[0] == prompts.render(instance, "v6").split("Travel minutes")[0]
    v6, v9 = prompts.system_prompt("v6", False), prompts.system_prompt("v9", False)
    example = prompts.EXAMPLE_INSTANCE
    assert v9 == v6.replace(prompts.render(example, "v6"), prompts.render(example, "v9"))


def test_v9_without_a_leg_limit_matches_v6():
    instance = copy.deepcopy(INSTANCE)
    instance["constraints"]["max_leg_travel"] = None
    assert prompts.render(instance, "v9") == prompts.render(instance, "v6")


def test_v10_adds_a_duration_to_every_stop():
    v6, v10 = prompts.system_prompt("v6", False), prompts.system_prompt("v10", False)
    assert prompts.DURATION_STOPS_FIELD in v10 and prompts.DURATION_STOPS_FIELD not in v6
    assert '"start": 540, "duration": 60, "end": 600' in v10
    assert prompts.render(INSTANCE, "v10") == prompts.render(INSTANCE, "v6")


def test_v10_schema_requires_the_duration_in_plans_and_reviews():
    from llm_solution.schemas import ITINERARY_SCHEMA, duration_schema, verify_schema
    stop = duration_schema(ITINERARY_SCHEMA)["properties"]["days"]["items"]["properties"]["stops"]["items"]
    assert stop["required"] == ["poi", "start", "duration", "end"] and stop["additionalProperties"] is False
    revised = verify_schema(duration_schema(ITINERARY_SCHEMA))["properties"]["revised"]
    assert "duration" in revised["properties"]["days"]["items"]["properties"]["stops"]["items"]["required"]


def test_v11_writes_out_every_leg_and_arrival():
    v6, v11 = prompts.system_prompt("v6", False), prompts.system_prompt("v11", False)
    assert prompts.WORKED_STOPS_FIELD in v11 and prompts.WORKED_STOPS_FIELD not in v6
    assert prompts.WORKED_RETURN_FIELD in v11 and prompts.PROOF_RULE in v11
    assert '"poi": "P2", "travel": 35, "arrive": 540, "start": 540, "duration": 60, "end": 600' in v11
    assert '"poi": "P1", "travel": 15, "arrive": 675' in v11  # the leg after the rest block
    assert '"return_travel": 20, "return": 755' in v11
    assert prompts.render(INSTANCE, "v11") == prompts.render(INSTANCE, "v6")


def test_v11_worked_example_adds_up():
    answer = prompts.with_worked_times(prompts.EXAMPLE_ANSWER, prompts.EXAMPLE_INSTANCE)
    for day in answer["days"]:
        for s in day["stops"]:
            assert s["arrive"] == s["start"] and s["end"] == s["start"] + s["duration"]
        assert day["return"] == day["stops"][-1]["end"] + day["return_travel"]


def test_v11_schema_orders_the_worked_fields_in_plans_and_reviews():
    from llm_solution.schemas import ITINERARY_SCHEMA, verify_schema, worked_schema
    day = worked_schema(ITINERARY_SCHEMA)["properties"]["days"]["items"]
    stop = day["properties"]["stops"]["items"]
    assert list(stop["properties"]) == ["poi", "travel", "arrive", "start", "duration", "end"]
    assert stop["required"] == list(stop["properties"]) and stop["additionalProperties"] is False
    assert day["required"] == ["depart", "stops", "rest", "return_travel", "return"]
    revised = verify_schema(worked_schema(ITINERARY_SCHEMA))["properties"]["revised"]
    assert "arrive" in revised["properties"]["days"]["items"]["properties"]["stops"]["items"]["required"]


def test_worked_fields_do_not_change_the_score():
    from llm_solution.checker import check
    worked = prompts.with_worked_times(VALID, INSTANCE)
    assert check(INSTANCE, worked).valid == check(INSTANCE, VALID).valid


SHORT_P3 = copy.deepcopy(VALID)
SHORT_P3["days"][1]["stops"][0]["end"] = 990  # P3 lasts 30 minutes, the POI list gives 60
SHORT_P3["days"][1]["return"] = 1015


def run_duration_check(texts):
    client = FakeClient(texts)
    config = dataclasses.replace(CONFIGS["schema_proof_verify_recheck_durations"], prompt="v6")
    return Planner(client, config).run(INSTANCE), client


def duration_reply(*mismatched):
    """The LLM's own factored check of SHORT_P3, with the given POIs marked as not matching."""
    visits = [{"poi": p, "listed_duration": 60, "visit_length": 30 if p in mismatched else 60,
               "match": p not in mismatched} for p in ("P1", "P2", "P3")]
    return reply({"visits": visits})


@pytest.mark.parametrize("flagged", [False, True])
def test_focused_duration_config_checks_without_review_or_checker(flagged, monkeypatch):
    def unexpected_check(*args, **kwargs):
        pytest.fail("The focused workflow must not consult the external checker")

    monkeypatch.setattr("llm_solution.workflow.check", unexpected_check)
    texts = [reply(SHORT_P3), duration_reply("P3") if flagged else duration_reply()]
    if flagged:
        texts.append(reply(VALID))
    client = FakeClient(texts)
    config = dataclasses.replace(CONFIGS["schema_proof_durations"], prompt="v6")
    result = Planner(client, config).run(INSTANCE)
    assert result.returned == (VALID if flagged else SHORT_P3)
    assert result.abstain_reason is None
    assert [a["role"] for a in result.attempts] == (
        ["plan", "duration_check", "duration_fix"] if flagged else ["plan", "duration_check"])


@pytest.mark.parametrize("proven", [False, True])
def test_focused_duration_config_retries_only_unproven_claims(proven):
    claim = {"status": "infeasible", "days": None, "reason": "x", "conflict_pois": ["P3"],
             "proof_kind": "capacity_bound" if proven else None, "proven": proven}
    texts = [reply(claim)] if proven else [reply(claim), reply(VALID), duration_reply()]
    client = FakeClient(texts)
    config = dataclasses.replace(CONFIGS["schema_proof_durations"], prompt="v6")
    result = Planner(client, config).run(INSTANCE)
    assert result.returned == (claim if proven else VALID)
    assert [a["role"] for a in result.attempts] == (
        ["plan"] if proven else ["plan", "unproven", "duration_check"])


@pytest.mark.parametrize("flagged", [False, True])
def test_review_duration_config_checks_revision_without_recheck(flagged, monkeypatch):
    def unexpected_check(*args, **kwargs):
        pytest.fail("The review and duration workflow must not consult the external checker")

    monkeypatch.setattr("llm_solution.workflow.check", unexpected_check)
    review = {"verdict": "incorrect", "issues": ["P3 missing"], "revised": SHORT_P3}
    texts = [reply(BROKEN), reply(review), duration_reply("P3") if flagged else duration_reply()]
    if flagged:
        texts.append(reply(VALID))
    client = FakeClient(texts)
    config = dataclasses.replace(CONFIGS["schema_proof_verify_durations"], prompt="v6")
    result = Planner(client, config).run(INSTANCE)
    assert result.returned == (VALID if flagged else SHORT_P3)
    assert result.abstain_reason is None
    assert "960 to 990" in client.prompts[2]
    assert [a["role"] for a in result.attempts] == (
        ["plan", "verify", "duration_check", "duration_fix"] if flagged
        else ["plan", "verify", "duration_check"])


def test_duration_check_fixes_a_flagged_visit():
    ok = {"verdict": "correct", "issues": [], "revised": SHORT_P3}
    result, client = run_duration_check([reply(SHORT_P3), reply(ok), duration_reply("P3"), reply(VALID)])
    assert result.returned == VALID
    assert [a["role"] for a in result.attempts] == ["plan", "verify", "duration_check", "duration_fix"]
    assert "P3 (Day 2)" in client.prompts[3] and "960 to 990" in client.prompts[3]


def test_duration_check_without_a_flag_makes_no_fix_call():
    ok = {"verdict": "correct", "issues": [], "revised": SHORT_P3}
    result, client = run_duration_check([reply(SHORT_P3), reply(ok), duration_reply()])
    assert result.returned == SHORT_P3 and len(client.prompts) == 3  # the checker is never consulted


def test_duration_check_keeps_the_plan_when_the_fix_is_not_a_plan():
    ok = {"verdict": "correct", "issues": [], "revised": SHORT_P3}
    claim = {"status": "infeasible", "days": None, "reason": "x", "conflict_pois": ["P3"],
             "proof_kind": None, "proven": False}
    result, _ = run_duration_check([reply(SHORT_P3), reply(ok), duration_reply("P3"), reply(claim)])
    assert result.returned == SHORT_P3


def test_duration_fix_quotes_the_llms_own_lookup_not_the_instance():
    visits = [{"poi": "P3", "listed_duration": 45, "visit_length": 30, "match": False}]
    text = prompts.duration_fix_prompt(INSTANCE, "v6", SHORT_P3, visits, True)
    assert "gives 45 minutes" in text and "gives 60" not in text


def test_duration_check_prompt_lists_visits_in_poi_list_order_without_the_travel_matrix():
    text = prompts.duration_check_prompt(INSTANCE, SHORT_P3, True)
    assert text.index("P1: Day 1") < text.index("P2: Day 1") < text.index("P3: Day 2")
    assert "P1 60\nP2 60\nP3 60" in text
    assert "Travel minutes" not in text


def test_duration_check_attempts_carry_their_prompt_version():
    ok = {"verdict": "correct", "issues": [], "revised": SHORT_P3}
    result, _ = run_duration_check([reply(SHORT_P3), reply(ok), duration_reply("P3"), reply(VALID)])
    assert [a["prompt_version"] for a in result.attempts][2:] == [f"v6+{prompts.DURATION_CHECK_VERSION}"] * 2


def test_duration_check_schema_orders_the_lookup_before_the_visit_length():
    from llm_solution.schemas import DURATION_CHECK_SCHEMA
    visit = DURATION_CHECK_SCHEMA["properties"]["visits"]["items"]
    assert list(visit["properties"]) == ["poi", "listed_duration", "visit_length", "match"]
    assert visit["required"] == list(visit["properties"]) and visit["additionalProperties"] is False


def temporal_reply(duration_matches=True, window_matches=True):
    return reply({"visits": [{"poi": "P3", "day": 2, "stop": 1, "listed_duration": 60,
                              "open": 960, "close": 1100, "start": 960, "end": 990,
                              "implied_start": 930, "duration_matches": duration_matches,
                              "window_matches": window_matches}]})


@pytest.mark.parametrize("duration_matches,window_matches", [(False, True), (True, False), (False, False), (True, True)])
def test_temporal_check_routes_only_model_flags(duration_matches, window_matches, monkeypatch):
    from llm_solution.schemas import TEMPORAL_CHECK_SCHEMA

    def unexpected_check(*args, **kwargs):
        pytest.fail("S10 must not consult the external checker")

    monkeypatch.setattr("llm_solution.workflow.check", unexpected_check)
    flagged = not (duration_matches and window_matches)
    texts = [reply(SHORT_P3), duration_reply(), temporal_reply(duration_matches, window_matches)]
    if flagged:
        texts.append(reply(VALID))

    class SchemaClient(FakeClient):
        def call(self, system, user, json_schema=None):
            if len(self.prompts) == 2:
                assert json_schema == TEMPORAL_CHECK_SCHEMA
            return super().call(system, user, json_schema)

    client = SchemaClient(texts)
    config = dataclasses.replace(CONFIGS["schema_proof_durations_temporal"], prompt="v6")
    result = Planner(client, config).run(INSTANCE)
    assert result.returned == (VALID if flagged else SHORT_P3)
    assert result.abstain_reason is None
    roles = ["plan", "duration_check", "temporal_check"] + (["temporal_fix"] if flagged else [])
    assert [a["role"] for a in result.attempts] == roles
    assert all(a["prompt_version"] == f"v6+{prompts.TEMPORAL_CHECK_VERSION}" for a in result.attempts[2:])


@pytest.mark.parametrize("fix", ["not JSON", reply({"status": "infeasible", "days": None})])
def test_temporal_failed_fix_keeps_previous_plan(fix):
    client = FakeClient([reply(SHORT_P3), duration_reply(), temporal_reply(False), fix])
    config = dataclasses.replace(CONFIGS["schema_proof_durations_temporal"], prompt="v6")
    result = Planner(client, config).run(INSTANCE)
    assert result.returned == SHORT_P3
    assert len(result.attempts) == 4 and result.abstain_reason is None


def test_temporal_check_sees_s9_repair_and_caps_total_calls():
    claim = {"status": "infeasible", "days": None, "reason": "unproven", "proof_kind": None, "proven": False}
    client = FakeClient([reply(claim), reply(SHORT_P3), duration_reply("P3"), reply(VALID),
                         temporal_reply(window_matches=False), reply(VALID)])
    config = dataclasses.replace(CONFIGS["schema_proof_durations_temporal"], prompt="v6")
    result = Planner(client, config).run(INSTANCE)
    assert result.returned == VALID
    assert [a["role"] for a in result.attempts] == [
        "plan", "unproven", "duration_check", "duration_fix", "temporal_check", "temporal_fix"]
    assert '"end": 1020' in client.prompts[4]  # S9's repair, not the first plan's 990


def test_temporal_check_skips_infeasibility_claim():
    claim = {"status": "infeasible", "days": None, "reason": "x", "proof_kind": "capacity_bound", "proven": True}
    client = FakeClient([reply(claim)])
    config = dataclasses.replace(CONFIGS["schema_proof_durations_temporal"], prompt="v6")
    result = Planner(client, config).run(INSTANCE)
    assert result.returned == claim and len(result.attempts) == 1


def test_temporal_prompt_preserves_source_hours_and_repeated_visits():
    instance = copy.deepcopy(INSTANCE)
    instance["pois"][0]["hours"][0] = None
    plan = copy.deepcopy(VALID)
    plan["days"][0]["stops"].append(copy.deepcopy(plan["days"][0]["stops"][0]))
    text = prompts.temporal_check_prompt(instance, plan, True)
    assert '"day": 1, "window": null' in text
    assert '"stop": 3' in text
    assert '"implied_start": 930' not in text  # no computed answer supplied
    assert '"minutes"' not in text  # no travel matrix in this focused check
    assert "Equality at the boundaries is allowed" in text


def test_temporal_fix_quotes_model_findings_unchanged():
    flagged = [{"poi": "P3", "listed_duration": 45, "implied_start": 945, "duration_matches": False}]
    text = prompts.temporal_fix_prompt(INSTANCE, "v6", SHORT_P3, flagged, True)
    assert json.dumps(flagged) in text


def test_temporal_schema_requires_lookups_before_verdicts():
    from llm_solution.schemas import TEMPORAL_CHECK_SCHEMA
    visit = TEMPORAL_CHECK_SCHEMA["properties"]["visits"]["items"]
    assert visit["required"] == list(visit["properties"])
    assert visit["required"][-3:] == ["implied_start", "duration_matches", "window_matches"]
    assert visit["properties"]["open"]["type"] == ["integer", "null"]
    assert visit["additionalProperties"] is False
