from uuid import uuid4
from datetime import datetime, timezone


class ApiError(Exception):
    code: str = "INTERNAL_SERVER_ERROR"
    status_code: int = 500

    def __init__(self, message: str, details: dict):
        self.details = details
        self.message = message

    def to_dict(self, trace_id: str, path: str) -> dict:
        res = {
            "code": self.code,
            "message": self.message,
            "traceId": trace_id or str(uuid4()),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "path": path,
        }

        if self.details:
            res["details"] = self.details

        return res


class EmailError(ApiError):
    code = "EMAIL_ALREADY_EXISTS"
    status_code = 409


class UnauthorizedError(ApiError):
    code = "UNAUTHORIZED"
    status_code = 401


class InactiveError(ApiError):
    code = "USER_INACTIVE"
    status_code = 423


class ForbiddenError(ApiError):
    code = "FORBIDDEN"
    status_code = 403


class NotFoundError(ApiError):
    code = "NOT_FOUND"
    status_code = 404


class ConflictError(ApiError):
    code = "CONFLICT"
    status_code = 409


class BadRequestError(ApiError):
    code = "BAD_REQUEST"
    status_code = 400


class ValidationError(ApiError):
    code = "VALIDATION_ERROR"
    status_code = 422


class RuleNameError(ApiError):
    code = "RULE_NAME_ALREADY_EXISTS"
    status_code = 409


class DslValidatorError(Exception):
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message

    def to_dict(self, position: int = None, near: str = None) -> dict:
        res = {
            "code": self.code,
            "message": self.message,
        }

        if position is not None:
            res["position"] = position
        if near is not None:
            res["near"] = near

        return res
