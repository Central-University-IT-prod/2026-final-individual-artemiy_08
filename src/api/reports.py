from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Query

from core.auth_helper import require_auth
from core.uuid_validator import ensure_uuid
from manage import report_service

router = APIRouter(tags=["reports"])


@router.get("/reports/{experiment_id}", status_code=200, dependencies=[Depends(require_auth)])
async def get_report(
    experiment_id: str,
    from_dt: datetime = Query(..., alias="from", description="Начало периода (включительно), ISO 8601"),
    to_dt: datetime = Query(..., alias="to",   description="Конец  периода (не включительно), ISO 8601"),
):
    ensure_uuid(experiment_id)
    from_dt = _ensure_utc(from_dt)
    to_dt = _ensure_utc(to_dt)
    return await report_service.get_report(experiment_id, from_dt, to_dt)


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt
