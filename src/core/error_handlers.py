from uuid import uuid4
from datetime import datetime, timezone

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

from exceptions import ApiError


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def api_error_handler(request: Request, exc: ApiError):
        return JSONResponse(
            status_code=exc.status_code,
            content=exc.to_dict(
                trace_id=getattr(request.state, "trace_id", None),
                path=request.url.path,
            ),
        )

    @app.exception_handler(RequestValidationError)
    async def request_validation_handler(request: Request, exc: RequestValidationError):
        errors = exc.errors()
        content_type = (request.headers.get("content-type") or "").lower()

        has_body_errors = any(_is_body_error(error) for error in errors)
        has_json_parse_error = any(_is_json_parse_error(error) for error in errors)
        has_unsupported_content_type = (
            request.method in {"POST", "PUT", "PATCH"}
            and has_body_errors
            and content_type
            and "application/json" not in content_type
        )

        if has_json_parse_error:
            return _error_response(
                request,
                status_code=400,
                code="BAD_REQUEST",
                message="Невалидный JSON",
                details={"hint": "Проверьте запятые/кавычки"},
            )

        if has_unsupported_content_type:
            return _error_response(
                request,
                status_code=400,
                code="BAD_REQUEST",
                message="Неподдерживаемый Content-Type",
                details={"hint": "Используйте Content-Type: application/json"},
            )

        return _error_response(
            request,
            status_code=422,
            code="VALIDATION_FAILED",
            message="Некоторые поля не прошли валидацию",
            field_errors=_build_field_errors(errors),
        )


def _error_response(
    request: Request,
    status_code: int,
    code: str,
    message: str,
    details: dict | None = None,
    field_errors: list[dict] | None = None,
) -> JSONResponse:
    payload = {
        "code": code,
        "message": message,
        "traceId": getattr(request.state, "trace_id", None) or str(uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "path": request.url.path,
    }

    if details is not None:
        payload["details"] = details

    if field_errors is not None:
        payload["fieldErrors"] = field_errors

    return JSONResponse(status_code=status_code, content=payload)


def _is_body_error(error: dict) -> bool:
    loc = error.get("loc") or ()
    return len(loc) > 0 and loc[0] == "body"


def _is_json_parse_error(error: dict) -> bool:
    err_type = (error.get("type") or "").lower()
    msg = (error.get("msg") or "").lower()
    return err_type in {"json_invalid", "json_decode"} or "json decode" in msg


def _field_name_from_loc(loc) -> str:
    if len(loc) >= 2:
        return str(loc[1]) if len(loc) == 2 else ".".join(str(p) for p in loc[1:])
    if len(loc) == 1:
        return str(loc[0])
    return "unknown"


def _build_field_errors(errors) -> list[dict]:
    result = []

    for error in errors:
        loc = error.get("loc") or ()
        msg = error.get("msg")
        err_type = (error.get("type") or "").lower()

        if err_type in {"missing", "missing_field"} or (
            isinstance(msg, str) and msg.lower() == "field required"
        ):
            rejected_value = None
        else:
            rejected_value = error.get("input")

        result.append({
            "field": _field_name_from_loc(loc),
            "issue": msg,
            "rejectedValue": rejected_value,
        })

    return result
