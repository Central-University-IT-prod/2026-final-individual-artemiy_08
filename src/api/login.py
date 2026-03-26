from fastapi import APIRouter
from manage import user_service
from models.schemas.LoginRequest import LoginRequest

router = APIRouter(tags=["login"])


@router.post("/login", status_code=200)
async def login(body: LoginRequest):
    token, user = await user_service.login(body.email, body.password)

    return {
        "accessToken": token,
        "expiresIn": 3600,
        "user": user.as_dict
    }