"""Shared formats: instance loading, the itinerary format the LLM must produce,
and the JSON Schemas used for schema-constrained output.

Itinerary format (all times are minutes since midnight):

{
  "status": "plan" | "infeasible",
  "days": [
    {
      "depart": 505,                       # hotel departure, null on an empty day
      "stops": [{"poi": "P2", "start": 540, "end": 600}, ...],
      "rest": {"after": "P2", "start": 600, "end": 660} | null,
      "return": 755                        # hotel arrival, null on an empty day
    },
    ...
  ],
  "reason": null | "why no plan exists",
  "conflict_pois": null | ["P4", "P7"]
}
"""

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
INPUT_DIR = REPO_ROOT / "input"
ANSWER_DIR = REPO_ROOT / "output"


def load_instance(case: str) -> dict:
    """Load input/<case>.json. Only this file may reach the planner."""
    return json.loads((INPUT_DIR / f"{case}.json").read_text())


def load_answer(case: str) -> dict:
    """Load output/<case>.json. Evaluation layer only, never the planner."""
    return json.loads((ANSWER_DIR / f"{case}.json").read_text())


def planner_view(instance: dict) -> dict:
    """The instance as shown to the LLM. The generator id leaks tier and
    constraint level, so it is removed."""
    return {k: v for k, v in instance.items() if k != "id"}


def list_cases(prefix: str = "case") -> list[str]:
    """Case names in input/, for example case_001 or impossible_001."""
    return sorted(p.stem for p in INPUT_DIR.glob(f"{prefix}_*.json"))


NULLABLE_INT = {"type": ["integer", "null"]}

STOP_SCHEMA = {
    "type": "object",
    "properties": {
        "poi": {"type": "string"},
        "start": {"type": "integer"},
        "end": {"type": "integer"},
    },
    "required": ["poi", "start", "end"],
    "additionalProperties": False,
}

REST_SCHEMA = {
    "type": ["object", "null"],
    "properties": {
        "after": {"type": "string"},
        "start": {"type": "integer"},
        "end": {"type": "integer"},
    },
    "required": ["after", "start", "end"],
    "additionalProperties": False,
}

DAY_SCHEMA = {
    "type": "object",
    "properties": {
        "depart": NULLABLE_INT,
        "stops": {"type": "array", "items": STOP_SCHEMA},
        "rest": REST_SCHEMA,
        "return": NULLABLE_INT,
    },
    "required": ["depart", "stops", "rest", "return"],
    "additionalProperties": False,
}

ITINERARY_SCHEMA = {
    "type": "object",
    "properties": {
        "status": {"type": "string", "enum": ["plan", "infeasible"]},
        "days": {"type": ["array", "null"], "items": DAY_SCHEMA},
        "reason": {"type": ["string", "null"]},
        "conflict_pois": {"type": ["array", "null"], "items": {"type": "string"}},
    },
    "required": ["status", "days", "reason", "conflict_pois"],
    "additionalProperties": False,
}

# code_times format: the LLM gives order, departure and rest length; code fills in times.
CODE_TIMES_DAY_SCHEMA = {
    "type": "object",
    "properties": {
        "depart": NULLABLE_INT,
        "order": {"type": "array", "items": {"type": "string"}},
        "rest": {
            "type": ["object", "null"],
            "properties": {"after": {"type": "string"}, "minutes": {"type": "integer"}},
            "required": ["after", "minutes"],
            "additionalProperties": False,
        },
    },
    "required": ["depart", "order", "rest"],
    "additionalProperties": False,
}

CODE_TIMES_ITINERARY_SCHEMA = {
    **ITINERARY_SCHEMA,
    "properties": {**ITINERARY_SCHEMA["properties"],
                   "days": {"type": ["array", "null"], "items": CODE_TIMES_DAY_SCHEMA}},
}


PROOF_KINDS = ["always_closed", "window_too_short", "window_clash", "ordering_cycle",
               "ordering_vs_hours", "capacity_bound"]


def proof_schema(itinerary_schema: dict) -> dict:
    """The itinerary schema with the proof_kind and proven fields of prompt v6."""
    return {
        **itinerary_schema,
        "properties": {**itinerary_schema["properties"],
                       "proof_kind": {"anyOf": [{"type": "string", "enum": PROOF_KINDS}, {"type": "null"}]},
                       "proven": {"type": ["boolean", "null"]}},
        "required": itinerary_schema["required"] + ["proof_kind", "proven"],
    }


def duration_schema(itinerary_schema: dict) -> dict:
    """The itinerary schema with a duration field in every stop, for prompt v10."""
    stop = {**STOP_SCHEMA,
            "properties": {"poi": {"type": "string"}, "start": {"type": "integer"},
                           "duration": {"type": "integer"}, "end": {"type": "integer"}},
            "required": ["poi", "start", "duration", "end"]}
    day = {**DAY_SCHEMA, "properties": {**DAY_SCHEMA["properties"], "stops": {"type": "array", "items": stop}}}
    days = {"type": ["array", "null"], "items": day}
    return {**itinerary_schema, "properties": {**itinerary_schema["properties"], "days": days}}


def worked_schema(itinerary_schema: dict) -> dict:
    """The itinerary schema with every leg and arrival written out, for prompt v11 (S8).

    The fields come in the order the times are worked out: travel, arrive, start, duration, end.
    """
    stop = {**STOP_SCHEMA,
            "properties": {"poi": {"type": "string"}, "travel": {"type": "integer"}, "arrive": {"type": "integer"},
                           "start": {"type": "integer"}, "duration": {"type": "integer"}, "end": {"type": "integer"}},
            "required": ["poi", "travel", "arrive", "start", "duration", "end"]}
    day = {**DAY_SCHEMA,
           "properties": {"depart": NULLABLE_INT, "stops": {"type": "array", "items": stop}, "rest": REST_SCHEMA,
                          "return_travel": NULLABLE_INT, "return": NULLABLE_INT},
           "required": ["depart", "stops", "rest", "return_travel", "return"]}
    days = {"type": ["array", "null"], "items": day}
    return {**itinerary_schema, "properties": {**itinerary_schema["properties"], "days": days}}


def verify_schema(itinerary_schema: dict) -> dict:
    return {
        "type": "object",
        "properties": {
            "verdict": {"type": "string", "enum": ["correct", "incorrect"]},
            "issues": {"type": "array", "items": {"type": "string"}},
            "revised": itinerary_schema,
        },
        "required": ["verdict", "issues", "revised"],
        "additionalProperties": False,
    }


DURATION_CHECK_SCHEMA = {
    # S9: the lookup comes before the visit length, so the duration is copied from the POI list
    # before the visit's own times are worked out.
    "type": "object",
    "properties": {
        "visits": {"type": "array", "items": {
            "type": "object",
            "properties": {"poi": {"type": "string"}, "listed_duration": {"type": "integer"},
                           "visit_length": {"type": "integer"}, "match": {"type": "boolean"}},
            "required": ["poi", "listed_duration", "visit_length", "match"],
            "additionalProperties": False,
        }},
    },
    "required": ["visits"],
    "additionalProperties": False,
}


TEMPORAL_CHECK_SCHEMA = {
    "type": "object",
    "properties": {
        "visits": {"type": "array", "items": {
            "type": "object",
            "properties": {
                "poi": {"type": "string"}, "day": {"type": "integer"}, "stop": {"type": "integer"},
                "listed_duration": {"type": "integer"},
                "open": {"type": ["integer", "null"]}, "close": {"type": ["integer", "null"]},
                "start": {"type": "integer"}, "end": {"type": "integer"},
                "implied_start": {"type": "integer"},
                "duration_matches": {"type": "boolean"}, "window_matches": {"type": "boolean"},
            },
            "required": ["poi", "day", "stop", "listed_duration", "open", "close", "start", "end",
                         "implied_start", "duration_matches", "window_matches"],
            "additionalProperties": False,
        }},
    },
    "required": ["visits"],
    "additionalProperties": False,
}
