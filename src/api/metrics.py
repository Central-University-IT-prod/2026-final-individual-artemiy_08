from fastapi import APIRouter, Depends, Query

from core.auth_helper import require_admin, require_auth
from manage import metric_service
from models.schemas.CreateMetricRequest import CreateMetricRequest
from models.schemas.UpdateMetricRequest import UpdateMetricRequest

router = APIRouter(prefix="/metrics", tags=["metrics"])


@router.post("", status_code=201, dependencies=[Depends(require_admin)])
async def create_metric(body: CreateMetricRequest):
    return await metric_service.create_metric(body)


@router.get("", status_code=200, dependencies=[Depends(require_auth)])
async def list_metrics(include_archived: bool = Query(False)):
    items = await metric_service.list_metrics(include_archived=include_archived)
    return {"items": items, "total": len(items)}


@router.get("/{key}", status_code=200, dependencies=[Depends(require_auth)])
async def get_metric(key: str):
    return await metric_service.get_metric(key)


@router.put("/{key}", status_code=200, dependencies=[Depends(require_admin)])
async def update_metric(key: str, body: UpdateMetricRequest):
    return await metric_service.update_metric(key, body)


@router.post("/{key}/archive", status_code=200, dependencies=[Depends(require_admin)])
async def archive_metric(key: str):
    return await metric_service.archive_metric(key)
