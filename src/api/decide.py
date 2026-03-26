from fastapi import APIRouter, Depends

from core.auth_helper import require_auth
from manage import decision_service
from models.schemas.DecideRequest import DecideRequest


router = APIRouter(tags=["decide"])


@router.post("/decide", status_code=200, dependencies=[Depends(require_auth)])
async def decide(body: DecideRequest):
    return await decision_service.decide(body)
