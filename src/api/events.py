
from fastapi import APIRouter, Depends
from core.auth_helper import require_auth
from manage import event_service
from models.schemas.EventsBatchRequest import EventsBatchRequest

router = APIRouter(tags=["events"])


@router.post("/events", status_code=200, dependencies=[Depends(require_auth)])
async def ingest_events(body: EventsBatchRequest):
    return await event_service.ingest_batch(body)
