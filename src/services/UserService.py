from core.password_hasher import PasswordHasher
from core.jwt_service import JwtService
from models.db.User import User
from models.schemas.CreateUserRequest import UserRole
from repositories.UserRepository import UserRepository
from exceptions import UnauthorizedError, InactiveError, EmailError, NotFoundError


class UserService:
    def __init__(self, user_repo: UserRepository, password_hasher: PasswordHasher, jwt_service: JwtService):
        self.user_repo = user_repo
        self.password_hasher = password_hasher
        self.jwt_service = jwt_service

    async def create_user(self, body) -> User:
        if await self.user_repo.get_user_by_email(body.email):
            raise EmailError("Email already registered", {"field": "email", "value": body.email})

        approver_list, minimum_approval_threshold = await self._build_approver_policy(body)
        hashed_password = await self.password_hasher.hash(body.password)
        return await self.user_repo.create_user(
            body.email,
            hashed_password,
            body.full_name,
            body.role.value,
            approver_list,
            minimum_approval_threshold,
        )

    async def login(self, email: str, password: str) -> (str, User):
        user = await self.user_repo.get_user_by_email(email)
        if not user:
            raise UnauthorizedError("Токен отсутствует или невалиден", {})

        if not await self.password_hasher.verify(password, user.password):
            raise UnauthorizedError("Токен отсутствует или невалиден", {})

        if not user.is_active:
            raise InactiveError("Пользователь деактивирован", {})

        return self.jwt_service.encode(user.uuid, user.role), user

    async def list_users(self, size: int, page: int) -> User:
        return await self.user_repo.list_users(size, page)

    async def change_role(self, user_id: str, role: str) -> User:
        user = await self.user_repo.get_user_by_id(user_id)
        if not user:
            raise NotFoundError("User not found", {})

        user = await self.user_repo.change_role(user_id, role)
        return user

    async def _build_approver_policy(self, body) -> (list[str] | None, int | None):
        if body.role != UserRole.experimenter:
            return None, None

        if body.approver_list is None:
            admin_ids = await self.user_repo.list_admin_ids()
            if admin_ids:
                return admin_ids, 1
            return None, None

        threshold = body.minimum_approval_threshold if body.minimum_approval_threshold is not None else 1
        return body.approver_list, threshold
