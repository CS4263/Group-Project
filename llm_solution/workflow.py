"""Workflow controller. Ordinary code decides which safeguards run and when to
stop; the LLM alone decides the visiting order, schedule and rest placement."""

import json
import time
from collections import Counter
from dataclasses import dataclass, field

from . import prompts
from .checker import check
from .parser import parse_response
from .schemas import (CODE_TIMES_ITINERARY_SCHEMA, DURATION_CHECK_SCHEMA, ITINERARY_SCHEMA, TEMPORAL_CHECK_SCHEMA, duration_schema, planner_view,
                      proof_schema, verify_schema, worked_schema)
from .timing import expand

MAX_ROUNDS = 5  # cap on checker feedback retries, and on self-verification rounds


@dataclass(frozen=True)
class Config:
    structured: bool = False     # schema-constrained output
    checker: str = "off"         # "off", "reject" (withhold invalid), "retry" (feedback, then withhold)
    self_verify: bool = False    # LLM checks and revises its own itinerary
    samples: int = 1             # independent generations; above 1, a majority must agree on the routes
    prompt: str = "v1"           # prompt version, see prompts.py
    code_times: bool = False     # LLM picks order, departure and rest length; code fills in times
    improve_rounds: int = 0      # after a valid plan, ask the LLM for one with less travel (needs the checker)
    proof_retry: bool = False    # an infeasibility claim the LLM itself marks unproven gets one more call (needs v6 to v11)
    verify_rounds: int = MAX_ROUNDS  # cap on self verification rounds
    recheck_flagged: bool = False  # S7: a plan the review calls incorrect is reviewed again; still incorrect means no answer
    duration_check: bool = False  # S9: the LLM checks each visit's length against the POI list, then fixes what it flags
    temporal_check: bool = False  # S10: backward duration and opening-hours checks, followed by at most one fix


CONFIGS = {
    "baseline": Config(),
    "schema": Config(structured=True),
    "checker_reject": Config(checker="reject"),
    "checker_retry": Config(checker="retry"),
    "self_verify": Config(self_verify=True),
    "self_consistency": Config(samples=5),
    "schema_retry": Config(structured=True, checker="retry"),
    "schema_retry_consistency": Config(structured=True, checker="retry", samples=5),
    "all": Config(structured=True, checker="retry", self_verify=True, samples=5),
    "schema_retry_improve": Config(structured=True, checker="retry", improve_rounds=1),
    "schema_proof": Config(structured=True, proof_retry=True),
    "schema_proof_durations": Config(structured=True, proof_retry=True, duration_check=True),
    "schema_proof_durations_temporal": Config(structured=True, proof_retry=True, duration_check=True,
                                               temporal_check=True),
    "schema_proof_verify": Config(structured=True, proof_retry=True, self_verify=True, verify_rounds=1),
    "schema_proof_verify_durations": Config(structured=True, proof_retry=True, self_verify=True,
                                            verify_rounds=1, duration_check=True),
    "schema_proof_verify_recheck": Config(structured=True, proof_retry=True, self_verify=True, verify_rounds=1,
                                          recheck_flagged=True),
    "schema_proof_verify_recheck_durations": Config(structured=True, proof_retry=True, self_verify=True,
                                                    verify_rounds=1, recheck_flagged=True, duration_check=True),
}


@dataclass
class WorkflowResult:
    returned: dict | None = None      # what the planner hands to the user
    abstain_reason: str | None = None
    attempts: list[dict] = field(default_factory=list)
    wall_s: float = 0.0               # what the user waits, end to end

    def to_dict(self) -> dict:
        return {
            "returned": self.returned,
            "abstain_reason": self.abstain_reason,
            "calls": len(self.attempts),
            "wall_s": self.wall_s,
            "latency_s": sum(a["response"]["latency_s"] for a in self.attempts),  # summed over calls
            "input_tokens": sum(a["response"]["input_tokens"] for a in self.attempts),
            "output_tokens": sum(a["response"]["output_tokens"] for a in self.attempts),
            "attempts": self.attempts,
        }


def is_plan(obj) -> bool:
    return isinstance(obj, dict) and obj.get("status") == "plan"


def is_infeasible_claim(obj) -> bool:
    return isinstance(obj, dict) and obj.get("status") == "infeasible"


def is_proven(obj) -> bool:
    """The LLM's own statement that its infeasibility claim is a proof of a listed kind."""
    return obj.get("proven") is True and obj.get("proof_kind") is not None


def route_key(obj):
    """What independent samples must agree on: the per-day visiting order."""
    if is_infeasible_claim(obj):
        return ("infeasible",)
    if is_plan(obj) and isinstance(obj.get("days"), list):
        try:
            return tuple(tuple(s["poi"] for s in day["stops"]) for day in obj["days"])
        except (TypeError, KeyError):
            return None
    return None


class Planner:
    def __init__(self, client, config: Config):
        self.client = client
        self.config = config

    @property
    def prompt_version(self) -> str:
        return self.config.prompt + ("+code_times" if self.config.code_times else "")

    def ask(self, instance: dict, attempts: list[dict], role: str, sample: int, user: str):
        cfg = self.config
        itinerary_schema = CODE_TIMES_ITINERARY_SCHEMA if cfg.code_times else ITINERARY_SCHEMA
        if cfg.prompt in ("v6", "v7", "v8", "v9", "v10", "v11"):
            itinerary_schema = proof_schema(itinerary_schema)
        if cfg.prompt == "v10":
            itinerary_schema = duration_schema(itinerary_schema)
        if cfg.prompt == "v11":
            itinerary_schema = worked_schema(itinerary_schema)
        reviews = role in ("verify", "recheck")
        schema = verify_schema(itinerary_schema) if reviews else itinerary_schema
        if role == "duration_check":
            schema = DURATION_CHECK_SCHEMA
        if role == "temporal_check":
            schema = TEMPORAL_CHECK_SCHEMA
        response = self.client.call(prompts.system_prompt(cfg.prompt, cfg.code_times), user,
                                    schema if cfg.structured else None)
        obj, error = (None, f"Model call failed: {response.error}") if response.error \
            else parse_response(response.text, response.structured)
        raw = obj
        if cfg.code_times and obj is not None and role != "temporal_check":
            if reviews:
                if isinstance(obj.get("revised"), dict):
                    revised, error = expand(instance, obj["revised"])
                    obj = {**obj, "revised": revised} if revised is not None else None
            else:
                obj, error = expand(instance, obj)
        version = self.prompt_version + (f"+{prompts.IMPROVE_VERSION}" if role == "improve" else "")
        if role in ("duration_check", "duration_fix"):
            version += f"+{prompts.DURATION_CHECK_VERSION}"
        if role in ("temporal_check", "temporal_fix"):
            version += f"+{prompts.TEMPORAL_CHECK_VERSION}"
        attempts.append({"role": role, "sample": sample, "prompt_version": version,
                         "response": response.to_dict(), "raw": raw, "parsed": obj, "parse_error": error})
        return obj, error, response.text

    def generate(self, instance: dict, sample: int):
        """One independent generation, with the per-sample safeguards applied.
        Returns the final candidate and this sample's attempts."""
        structured, version = self.config.structured, self.config.prompt
        attempts = []
        obj, error, text = self.ask(instance, attempts, "plan", sample,
                                    prompts.plan_prompt(instance, version, structured))

        if self.config.proof_retry and is_infeasible_claim(obj) and not is_proven(obj):
            # Decided by the LLM's own proof fields, never by the checker.
            obj, error, text = self.ask(instance, attempts, "unproven", sample,
                                        prompts.unproven_prompt(instance, version, obj, structured))

        review = None
        if self.config.self_verify:
            for _ in range(self.config.verify_rounds):
                # With the proof retry, a claim already carries the LLM's own proof, so only plans are reviewed.
                if obj is None or (self.config.proof_retry and is_infeasible_claim(obj)):
                    break
                review, _, _ = self.ask(instance, attempts, "verify", sample,
                                        prompts.verify_prompt(instance, version, json.dumps(obj), structured))
                if review is None or review.get("verdict") == "correct" or not isinstance(review.get("revised"), dict):
                    break
                obj = review["revised"]

        if self.config.recheck_flagged and review is not None and review.get("verdict") != "correct":
            # S7: decided by the LLM's own review verdicts, never by the checker.
            flagged = True
            if isinstance(review.get("revised"), dict):
                recheck, _, _ = self.ask(instance, attempts, "recheck", sample,
                                         prompts.verify_prompt(instance, version, json.dumps(obj), structured))
                flagged = recheck is None or recheck.get("verdict") != "correct"
            if flagged:
                attempts[-1]["flagged"] = True
                obj = None

        if self.config.duration_check and is_plan(obj):
            obj = self.check_durations(instance, attempts, sample, obj)

        if self.config.temporal_check and is_plan(obj):
            obj = self.check_temporal(instance, attempts, sample, obj)

        if self.config.checker == "retry":
            for _ in range(MAX_ROUNDS):
                if is_infeasible_claim(obj):
                    break  # the checker cannot verify an infeasibility claim
                if obj is None:
                    feedback = [error]
                else:
                    verdict = check(instance, obj)
                    attempts[-1]["runtime_check"] = verdict.to_dict()
                    if verdict.valid:
                        break
                    feedback = [v.message for v in verdict.violations]
                previous = json.dumps(obj) if obj is not None else text[-4000:]
                obj, error, text = self.ask(instance, attempts, "feedback", sample,
                                            prompts.feedback_prompt(instance, version, previous, feedback, structured))

        if self.config.improve_rounds and is_plan(obj):
            best = check(instance, obj)
            # Only the plan's own travel total is fed back; the optimum stays in the answer key.
            for _ in range(self.config.improve_rounds if best.valid else 0):
                candidate, _, _ = self.ask(instance, attempts, "improve", sample,
                                           prompts.improve_prompt(instance, version, obj, best.travel, structured))
                if candidate is None:
                    continue
                verdict = check(instance, candidate)
                attempts[-1]["runtime_check"] = verdict.to_dict()
                if verdict.valid and verdict.travel < best.travel:
                    obj, best = candidate, verdict
        return obj, attempts

    def check_durations(self, instance: dict, attempts: list[dict], sample: int, plan: dict) -> dict:
        """S9: decided by the LLM's own per visit check, never by the checker. A visit the LLM marks as
        not matching sends the plan back for one fix; anything but a plan from that call keeps the plan."""
        structured = self.config.structured
        found, _, _ = self.ask(instance, attempts, "duration_check", sample,
                               prompts.duration_check_prompt(instance, plan, structured))
        visits = found.get("visits") if isinstance(found, dict) else None
        mismatched = [v for v in visits or [] if isinstance(v, dict) and v.get("match") is False]
        if not mismatched:
            return plan
        fixed, _, _ = self.ask(instance, attempts, "duration_fix", sample,
                               prompts.duration_fix_prompt(instance, self.config.prompt, plan, mismatched, structured))
        return fixed if is_plan(fixed) else plan

    def check_temporal(self, instance: dict, attempts: list[dict], sample: int, plan: dict) -> dict:
        """S10 routes only the model's flags; no programmatic time or window comparison."""
        structured = self.config.structured
        found, _, _ = self.ask(instance, attempts, "temporal_check", sample,
                               prompts.temporal_check_prompt(instance, plan, structured))
        visits = found.get("visits") if isinstance(found, dict) else None
        flagged = [v for v in visits or [] if isinstance(v, dict)
                   and (v.get("duration_matches") is False or v.get("window_matches") is False)]
        if not flagged:
            return plan
        fixed, _, _ = self.ask(instance, attempts, "temporal_fix", sample,
                               prompts.temporal_fix_prompt(instance, self.config.prompt, plan, flagged, structured))
        return fixed if is_plan(fixed) else plan

    def run(self, instance: dict) -> WorkflowResult:
        start = time.monotonic()
        result = self.decide(instance)
        result.wall_s = time.monotonic() - start
        return result

    def decide(self, instance: dict) -> WorkflowResult:
        view = planner_view(instance)
        result = WorkflowResult()
        # Samples run one after another: concurrent calls slow each other down.
        samples = [self.generate(view, k) for k in range(self.config.samples)]
        candidates = [obj for obj, _ in samples]
        result.attempts = [a for _, attempts in samples for a in attempts]
        uses_checker = self.config.checker != "off"

        if self.config.samples > 1:
            keys = [route_key(c) for c in candidates]
            counts = Counter(k for k in keys if k is not None)
            top = counts.most_common(1)
            if not top or top[0][1] < self.config.samples // 2 + 1:
                result.abstain_reason = "no_agreement"
                return result
            group = [c for c, k in zip(candidates, keys) if k == top[0][0]]
            # Among agreeing samples, take the first one the checker accepts if the checker is on,
            # otherwise the first one.
            chosen = group[0]
            if uses_checker:
                chosen = next((c for c in group if is_infeasible_claim(c) or check(instance, c).valid), group[0])
        else:
            chosen = candidates[0]

        if chosen is None:
            if any(a.get("flagged") for a in result.attempts):
                result.abstain_reason = "flagged_by_review"
            elif uses_checker:
                result.abstain_reason = "unparseable"
            return result
        if uses_checker and not (is_infeasible_claim(chosen) or check(instance, chosen).valid):
            result.abstain_reason = "checker_rejected"
            return result
        result.returned = chosen
        return result
