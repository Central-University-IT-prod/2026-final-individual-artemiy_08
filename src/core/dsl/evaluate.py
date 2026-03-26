from core.dsl.validator import Comparison, UnaryOperator, BinaryOperator
from datetime import date


def resolve_field(context: dict, field: str):
    parts = field.split(".")
    value = context
    for part in parts:
        if value is None:
            return None
        if isinstance(value, dict):
            value = value.get(part)
        else:
            return None
    return value


def _is_numeric(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _as_date(value):
    if isinstance(value, date):
        return value
    if not isinstance(value, str):
        return None

    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _normalize_eq(value):
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered == "true":
            return True
        if lowered == "false":
            return False
    return value


def _compare_relational(left, right, comparator):
    if _is_numeric(left) and _is_numeric(right):
        return comparator(float(left), float(right))

    left_date = _as_date(left)
    right_date = _as_date(right)
    if left_date is not None and right_date is not None:
        return comparator(left_date, right_date)

    try:
        return comparator(left, right)
    except TypeError:
        return False


def apply_operator(left, op, right):
    normalized_op = op.upper()

    if left is None or right is None:
        return False

    if normalized_op == ">":
        return _compare_relational(left, right, lambda x, y: x > y)
    if normalized_op == ">=":
        return _compare_relational(left, right, lambda x, y: x >= y)
    if normalized_op == "<":
        return _compare_relational(left, right, lambda x, y: x < y)
    if normalized_op == "<=":
        return _compare_relational(left, right, lambda x, y: x <= y)
    if normalized_op in {"=", "=="}:
        left_norm = _normalize_eq(left)
        right_norm = _normalize_eq(right)
        return left_norm == right_norm
    if normalized_op == "!=":
        left_norm = _normalize_eq(left)
        right_norm = _normalize_eq(right)
        return left_norm != right_norm
    if normalized_op == "IN":
        if not isinstance(right, list):
            return False
        return left in right
    if normalized_op == "NOT IN":
        if not isinstance(right, list):
            return False
        return left not in right

    return False


def evaluate_ast(node, context):
    if isinstance(node, Comparison):
        left_value = resolve_field(context, node.field)
        right_value = node.value

        return apply_operator(left_value, node.operator, right_value)

    if isinstance(node, UnaryOperator):
        return not evaluate_ast(node.expr, context)

    if isinstance(node, BinaryOperator):
        op = node.op.upper()
        if op == "AND":
            return (
                    evaluate_ast(node.left, context)
                    and evaluate_ast(node.right, context)
            )
        if op == "OR":
            return (
                    evaluate_ast(node.left, context)
                    or evaluate_ast(node.right, context)
            )

    return False
