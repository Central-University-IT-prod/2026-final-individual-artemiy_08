from fastapi import Depends, Request
from exceptions import UnauthorizedError, ForbiddenError
from manage import jwt_service


async def require_auth(request: Request):
    auth = request.headers.get('Authorization')

    if not auth or not auth.startswith('Bearer '):
        raise UnauthorizedError("Токен отсутствует или невалиден", {})

    token = auth.split(' ', 1)[1]
    payload = jwt_service.decode(token)

    request.state.user_id = payload['sub']
    request.state.role = payload['role']

    return request.state


async def require_admin(user=Depends(require_auth)):
    if user.role != 'ADMIN':
        raise ForbiddenError("Недостаточно прав для выполнения операции", {})
    return user


async def require_experimenter(user=Depends(require_auth)):
    if user.role != 'EXPERIMENTER':
        raise ForbiddenError("Недостаточно прав для выполнения операции", {})
    return user


async def require_approver(user=Depends(require_auth)):
    if user.role != 'APPROVER':
        raise ForbiddenError("Недостаточно прав для выполнения операции", {})
    return user
