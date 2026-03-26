import json
import re


def validate(item: dict, raw_rules: str | dict | list | None) -> dict | None:
    if raw_rules is None or raw_rules == "":
        return None

    rules, parse_error = _parse(raw_rules)
    if parse_error is not None:
        return {"code": "EVENT_TYPE_RULES_INVALID", "message": parse_error}

    for rule in rules:
        if not isinstance(rule, dict):
            return {
                "code": "EVENT_TYPE_RULES_INVALID",
                "message": "validation_rules must contain rule objects",
            }

        field_name = rule.get("field")
        operator = rule.get("op")
        expected = rule.get("value")

        if not field_name or not operator:
            return {
                "code": "EVENT_TYPE_RULES_INVALID",
                "message": "each rule must include non-empty 'field' and 'op'",
            }

        actual = _get_value(item, field_name)
        if not _apply_validate(operator, actual, expected):
            return {
                "code": "RULE_VALIDATION_FAILED",
                "message": f"Rule failed: {field_name} {operator}",
            }

    return None


def _parse(raw_rules: str | dict | list) -> tuple[list[dict], str | None]:
    rules_obj = raw_rules

    if isinstance(raw_rules, str):
        try:
            rules_obj = json.loads(raw_rules)
        except json.JSONDecodeError:
            return [], "validation_rules must be valid JSON"

    if isinstance(rules_obj, list):
        return rules_obj, None

    if isinstance(rules_obj, dict):
        rules = rules_obj.get("rules")
        if rules is None:
            return [], "validation_rules object must contain 'rules'"
        if not isinstance(rules, list):
            return [], "validation_rules.rules must be a list"
        return rules, None

    return [], "validation_rules must be a JSON object or array"


def _get_value(item: dict, path: str):
    current = item
    for part in path.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


def _apply_validate(operator: str, actual, expected) -> bool:
    if operator == "required":
        return actual is not None and actual != ""

    if operator == "type":
        expected_type = str(expected).lower()
        if expected_type == "string":
            return isinstance(actual, str)
        if expected_type == "number":
            return isinstance(actual, (int, float)) and not isinstance(actual, bool)
        if expected_type == "bool":
            return isinstance(actual, bool)
        if expected_type == "object":
            return isinstance(actual, dict)
        if expected_type == "array":
            return isinstance(actual, list)
        return False

    if operator == "eq":
        return actual == expected
    if operator == "neq":
        return actual != expected

    if operator == "in":
        return isinstance(expected, (list, tuple, set)) and actual in expected
    if operator == "not_in":
        return isinstance(expected, (list, tuple, set)) and actual not in expected

    if operator == "gt":
        return actual is not None and expected is not None and actual > expected
    if operator == "gte":
        return actual is not None and expected is not None and actual >= expected
    if operator == "lt":
        return actual is not None and expected is not None and actual < expected
    if operator == "lte":
        return actual is not None and expected is not None and actual <= expected

    if operator == "between":
        return (
            isinstance(expected, (list, tuple))
            and len(expected) == 2
            and actual is not None
            and expected[0] <= actual <= expected[1]
        )

    if operator == "regex":
        return (
            isinstance(actual, str)
            and isinstance(expected, str)
            and re.match(expected, actual) is not None
        )

    return False
