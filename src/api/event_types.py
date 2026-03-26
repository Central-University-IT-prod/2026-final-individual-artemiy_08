from fastapi import APIRouter, Depends, Query
from core.auth_helper import require_admin
from manage import event_type_service
from models.schemas.CreateEventTypeRequest import CreateEventTypeRequest
from models.schemas.UpdateEventTypeRequest import UpdateEventTypeRequest

router = APIRouter(prefix="/event-types", tags=["event-types"])


@router.post("", status_code=201, dependencies=[Depends(require_admin)])
async def create_event_type(body: CreateEventTypeRequest):
    item = await event_type_service.create_event_type(body)
    return item.as_dict


@router.get("", status_code=200, dependencies=[Depends(require_admin)])
async def list_event_types(include_archived: bool = Query(False)):
    items = await event_type_service.list_event_types(include_archived=include_archived)
    return {
        "items": [item.as_dict for item in items],
        "total": len(items),
    }


@router.get("/{key}", status_code=200, dependencies=[Depends(require_admin)])
async def get_event_type(key: str):
    item = await event_type_service.get_event_type(key)
    return item.as_dict


@router.patch("/{key}", status_code=200, dependencies=[Depends(require_admin)])
async def update_event_type(key: str, body: UpdateEventTypeRequest):
    item = await event_type_service.update_event_type(key, body)
    return item.as_dict


@router.post("/{key}/archive", status_code=200, dependencies=[Depends(require_admin)])
async def archive_event_type(key: str):
    item = await event_type_service.archive_event_type(key)
    return item.as_dict