from exceptions import NotFoundError, ConflictError
from models.db.FeatureFlag import FeatureFlag
from repositories.FeatureFlagRepository import FeatureFlagRepository


class FeatureFlagService:
    def __init__(self, flag_repo: FeatureFlagRepository):
        self.flag_repo = flag_repo

    async def create_flag(self, body) -> FeatureFlag:
        if await self.flag_repo.get_by_id(body.key):
            raise ConflictError("flag key already registered", {})
        return await self.flag_repo.create_flag(body.key, str(body.default), body.type.value)

    async def list_flags(self, size: int, page: int) -> tuple[list[FeatureFlag], int]:
        return await self.flag_repo.list_flags(size, page)

    async def get_flag(self, flag_id: str) -> FeatureFlag:
        flag = await self.flag_repo.get_by_id(flag_id)
        if not flag:
            raise NotFoundError("Flag not found", {"id": flag_id})

        return flag

    async def update_default(self, flag_id: str, body) -> FeatureFlag:
        flag = await self.get_flag(flag_id)

        updated = await self.flag_repo.update_default(flag, str(body.default))
        return updated
