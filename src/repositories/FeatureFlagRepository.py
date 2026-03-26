from models.db.FeatureFlag import FeatureFlag


class FeatureFlagRepository:
    @staticmethod
    async def create_flag(key: str, default: str, flag_type: str) -> FeatureFlag:
        return await FeatureFlag.create(key=key, default=default, type=flag_type)

    @staticmethod
    async def list_flags(size: int, page: int) -> tuple[list[FeatureFlag], int]:
        items = await FeatureFlag.filter().all().offset(size * page).limit(size).order_by("created_at")
        total = await FeatureFlag.all().count()

        return items, total

    @staticmethod
    async def get_by_id(flag_id: str) -> FeatureFlag | None:
        return await FeatureFlag.get_or_none(key=flag_id)

    @staticmethod
    async def get_by_keys(flag_keys: list[str]) -> list[FeatureFlag]:
        return await FeatureFlag.filter(key__in=flag_keys).all()

    @staticmethod
    async def update_default(flag: FeatureFlag, default: str) -> FeatureFlag:
        flag.default = default
        await flag.save()

        return flag
