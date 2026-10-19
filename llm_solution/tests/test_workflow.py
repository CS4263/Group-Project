"""Workflow control logic, driven by a scripted fake client instead of a model."""

import copy
import json

from llm_solution.llm_client import LLMResponse
from llm_solution.parser import parse_response
from llm_solution.tests.test_checker import INSTANCE, VALID
from llm_solution.workflow import CONFIGS, Planner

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
