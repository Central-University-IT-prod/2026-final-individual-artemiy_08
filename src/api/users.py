from fastapi import APIRouter, Depends, Query
from core.auth_helper import require_admin
from core.uuid_validator import ensure_uuid
from manage import user_service
from models.schemas.CreateUserRequest import CreateUserRequest
from models.schemas.RoleUpdateRequest import RoleUpdateRequest


router = APIRouter(prefix="/users", tags=["users"])


@router.post("", status_code=201, dependencies=[Depends(require_admin)])
async def create_user(body: CreateUserRequest):
    user = await user_service.create_user(body)

    return user.as_dict


@router.get("", status_code=200, dependencies=[Depends(require_admin)])
async def list_users(
    size: int = Query(50, ge=1, le=500),
    page: int = Query(0, ge=0),
):
    users, _total = await user_service.list_users(size, page)
    return {
        "items": [user.as_dict for user in users],
        "total": _total,
        "page": page,
        "size": size,
    }


@router.patch("/{id}/role", status_code=200, dependencies=[Depends(require_admin)])
async def update_role(id: str, body: RoleUpdateRequest):
    ensure_uuid(id)
    user = await user_service.change_role(id, body.role)

    return user.as_dict
