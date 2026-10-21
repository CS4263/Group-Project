"""Turn a model response into a JSON object, or explain why it cannot be read."""

import json
import re

FENCE = re.compile(r"```([A-Za-z0-9_+-]*)[ \t]*\n(.*?)```", re.DOTALL)


def parse_response(text: str, structured: dict | None) -> tuple[dict | None, str | None]:
    """Return (object, error). A response that contains code is rejected:
    the planner must reason, not program."""
    if structured is not None:
        return structured, None
    blocks = FENCE.findall(text)
    if any(lang.lower() not in ("", "json") for lang, _ in blocks):
        return None, "The response contains code. Return only reasoning and the JSON itinerary."
    candidates = [body for lang, body in blocks]
    if not candidates:
        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end > start:
            candidates = [text[start:end + 1]]
    if not candidates:
        return None, "No JSON object was found in the response."
    try:
        obj = json.loads(candidates[-1])
    except json.JSONDecodeError as e:
        return None, f"The final JSON block could not be parsed: {e}."
    if not isinstance(obj, dict):
        return None, "The final JSON block is not an object."
    return obj, None
