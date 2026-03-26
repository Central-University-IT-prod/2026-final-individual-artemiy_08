from fastapi import APIRouter, Depends, Query

from core.auth_helper import require_admin, require_auth
from manage import feature_flag_service
from models.schemas.CreateFlagRequest import CreateFlagRequest
from models.schemas.UpdateFlagDefaultRequest import UpdateFlagDefaultRequest

router = APIRouter(prefix="/flags", tags=["flags"])


@router.post("", status_code=201, dependencies=[Depends(require_admin)])
async def create_flag(body: CreateFlagRequest):
    flag = await feature_flag_service.create_flag(body)
    return flag.as_dict


@router.get("", status_code=200, dependencies=[Depends(require_auth)])
async def list_flags(
        size: int = Query(50, ge=1, le=500),
        page: int = Query(0, ge=0),
):
    flags, total = await feature_flag_service.list_flags(size, page)
    return {
        "items": [flag.as_dict for flag in flags],
        "total": total,
        "page": page,
        "size": size,
    }


@router.get("/{id}", status_code=200, dependencies=[Depends(require_auth)])
async def get_flag(id: str):
    flag = await feature_flag_service.get_flag(id)
    return flag.as_dict


@router.patch("/{id}/default", status_code=200, dependencies=[Depends(require_admin)])
async def update_flag_default(id: str, body: UpdateFlagDefaultRequest):
    flag = await feature_flag_service.update_default(id, body)
    return flag.as_dict
