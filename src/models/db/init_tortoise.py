from tortoise import Tortoise
from core.config import TORTOISE_ORM


async def init():
    # Enable global fallback so ORM works across tasks without explicit TortoiseContext
    await Tortoise.init(config=TORTOISE_ORM, _enable_global_fallback=True)
    await Tortoise.generate_schemas(safe=True)


async def close():
    await Tortoise.close_connections()
