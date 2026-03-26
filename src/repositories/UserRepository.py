from models.db.User import User


class UserRepository:
    @staticmethod
    async def get_user_by_email(email: str) -> User | None:
        user = await User.get_or_none(email=email)

        return user

    @staticmethod
    async def get_user_by_id(id: str) -> User | None:
        user = await User.get_or_none(uuid=id)

        return user

    @staticmethod
    async def create_user(
            email: str,
            password: str,
            full_name: str,
            role: str,
            approver_list: list | None = None,
            minimum_approval_threshold: int | None = None
    ) -> User:

        user = await User.create(email=email, password=password, full_name=full_name, role=role,
                                 approver_list=approver_list, minimum_approval_threshold=minimum_approval_threshold)

        return user

    @staticmethod
    async def list_admin_ids() -> list[str]:
        admins = await User.filter(role="ADMIN").all().only("uuid")
        return [str(admin.uuid) for admin in admins]

    @staticmethod
    async def list_user_ids_by_roles(roles: list[str]) -> list[str]:
        users = await User.filter(role__in=roles).all().only("uuid")
        return [str(user.uuid) for user in users]

    @staticmethod
    async def list_users(size: int, page: int) -> (list[User], int):
        items = await User.filter().all().offset(size * page).limit(size).order_by("created_at")
        total = await User.all().count()

        return items, total

    @staticmethod
    async def change_role(user_id: str, role: str) -> User:
        user = await UserRepository.get_user_by_id(user_id)
        user.role = role

        await user.save()
        return user
