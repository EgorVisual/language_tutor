import json


def parse_json_array(raw: str) -> list[dict]:
    if not raw:
        return []
    start = raw.find("[")
    end = raw.rfind("]")
    if start == -1 or end == -1 or end <= start:
        return []
    try:
        payload = json.loads(raw[start : end + 1])
    except (json.JSONDecodeError, ValueError):
        return []
    return payload if isinstance(payload, list) else []


def parse_json_object(raw: str) -> dict:
    if not raw:
        return {}
    start = raw.find("{")
    end = raw.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return {}
    try:
        payload = json.loads(raw[start : end + 1])
    except (json.JSONDecodeError, ValueError):
        return {}
    return payload if isinstance(payload, dict) else {}
