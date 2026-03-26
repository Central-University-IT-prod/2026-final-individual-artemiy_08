from pathlib import Path
from lark import Lark, Transformer
from dataclasses import dataclass
from typing import Any
from exceptions import DslValidatorError

GRAMMAR_PATH = Path(__file__).with_name("grammar.txt")
dsl_grammar = GRAMMAR_PATH.read_text(encoding="utf-8")

parser = Lark(dsl_grammar, parser="lalr", propagate_positions=True)


@dataclass
class Comparison:
    field: str
    operator: str
    value: Any


@dataclass
class UnaryOperator:
    op: str
    expr: Any


@dataclass
class BinaryOperator:
    op: str
    left: Any
    right: Any


class ASTBuilder(Transformer):
    @staticmethod
    def scalar_comparison(items):
        field, op, value = items
        return Comparison(str(field), str(op), value)

    @staticmethod
    def membership_comparison(items):
        field, op, values = items
        return Comparison(str(field), str(op), values)

    @staticmethod
    def number(items):
        return float(items[0])

    @staticmethod
    def string(items):
        return str(items[0])[1:-1]

    @staticmethod
    def bool(items):
        return str(items[0]).lower() == "true"

    @staticmethod
    def date(items):
        return str(items[0])

    @staticmethod
    def field(items):
        return ".".join(str(item) for item in items)

    @staticmethod
    def operator(items):
        return str(items[0])

    @staticmethod
    def scalar_operator(items):
        return str(items[0])

    @staticmethod
    def list_value(items):
        return list(items)

    @staticmethod
    def in_op(_):
        return "IN"

    @staticmethod
    def not_in_op(_):
        return "NOT IN"

    @staticmethod
    def NOT(_):
        return "NOT"

    @staticmethod
    def AND(_):
        return "AND"

    @staticmethod
    def OR(_):
        return "OR"

    @staticmethod
    def _fold_chain(items):
        node = items[0]
        i = 1

        while i < len(items):
            op = str(items[i])
            right = items[i + 1]
            node = BinaryOperator(op, node, right)
            i += 2

        return node

    @staticmethod
    def factor(items):
        if len(items) == 2 and items[0] == "NOT":
            return UnaryOperator("NOT", items[1])

        return items[0]

    @staticmethod
    def term(items):
        return ASTBuilder._fold_chain(items)

    @staticmethod
    def expression(items):
        return ASTBuilder._fold_chain(items)


SCALAR_OPS = {">", ">=", "<", "<=", "=", "==", "!="}
MEMBERSHIP_OPS = {"IN", "NOT IN"}


def _near_fragment(s: str, pos: int, before: int = 2, after: int = 2) -> str:
    start = max(0, pos - before)
    end = min(len(s), pos + after + 1)
    return s[start:end]


def _is_numeric(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def validate_ast(node, s) -> tuple[int, list[dict]]:
    errors = []
    if isinstance(node, Comparison):
        op = node.operator
        value = node.value

        if op in MEMBERSHIP_OPS:
            if not isinstance(value, list):
                errors.append(DslValidatorError("DSL_INVALID_OPERATOR", "IN/NOT IN requires list value").to_dict())
            elif len(value) == 0:
                errors.append(DslValidatorError("DSL_INVALID_OPERATOR", "IN/NOT IN list must not be empty").to_dict())
        elif op in SCALAR_OPS:
            if isinstance(value, list):
                errors.append(DslValidatorError("DSL_INVALID_OPERATOR", "Scalar operator does not accept list value").to_dict())
            if op in {">", ">=", "<", "<="} and isinstance(value, bool):
                errors.append(DslValidatorError("DSL_INVALID_OPERATOR", "Relational operators cannot be used with bool").to_dict())
        else:
            errors.append(DslValidatorError("DSL_INVALID_OPERATOR", f"Unsupported operator {op}").to_dict())

        return 1, errors

    if isinstance(node, UnaryOperator):
        n, err = validate_ast(node.expr, s)
        return 1 + n, err

    if isinstance(node, BinaryOperator):
        l, err = validate_ast(node.left, s)
        r, err2 = validate_ast(node.right, s)
        return 1 + l + r, err + err2

    errors.append(DslValidatorError("DSL_PARSE_ERROR", "Unknown AST node").to_dict(position=0, near=s[:2]))
    return 0, errors


def format_value(value):
    if isinstance(value, str):
        return f"'{value}'"
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def collect_binary(node, op, result):
    if isinstance(node, BinaryOperator) and node.op.upper() == op:
        collect_binary(node.left, op, result)
        collect_binary(node.right, op, result)
    else:
        result.append(node)


PRIORITY = {
    "OR": 1,
    "AND": 2,
    "NOT": 3,
    "ATOM": 4,
}


def normalize_expression(node, parent_prec: int) -> str:
    if isinstance(node, Comparison):
        return f"{node.field} {node.operator} {format_value(node.value)}"

    if isinstance(node, UnaryOperator):
        expr = normalize_expression(node.expr, PRIORITY["NOT"])
        result = f"NOT {expr}"

        if PRIORITY["NOT"] < parent_prec:
            return f"({result})"
        return result

    if isinstance(node, BinaryOperator):
        op = node.op.upper()
        prec = PRIORITY[op]

        parts = []
        collect_binary(node, op, parts)

        normalized = f" {op} ".join(
            normalize_expression(part, prec) for part in parts
        )

        if prec < parent_prec:
            return f"({normalized})"
        return normalized


def parse_and_validate(expression: str, max_nodes: int = 100):
    errors = []
    tree = ""

    try:
        tree = parser.parse(expression)
    except Exception as e:
        pos = getattr(e, 'pos_in_stream', None)
        near = _near_fragment(expression, pos) if pos is not None else None
        errors.append(DslValidatorError("DSL_PARSE_ERROR", str(e)).to_dict(position=pos, near=near))

    if not errors:

        ast = ASTBuilder().transform(tree)
        nodes, else_errors = validate_ast(ast, expression)

        errors += else_errors

        return ast, errors

    return None, errors


def parse_and_validate_or_none(expression: str):
    if not expression:
        return None, []

    ast, errors = parse_and_validate(expression)
    if errors:
        return None, errors

    return ast, []


if __name__ == "__main__":
    expr = "(purchase.amount > 1000 AND currency = 'RUB') OR is_new_user = true"
    ast, err = parse_and_validate(expr)
    print(ast, err, normalize_expression(ast, parent_prec=0))
