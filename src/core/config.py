from dotenv import load_dotenv
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
dotenv_path = BASE_DIR / ".env"

load_dotenv(dotenv_path)

SECRET_KEY = os.getenv("SECRET_KEY")

DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT")
DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")

ADMIN_EMAIL = os.getenv("ADMIN_EMAIL")
ADMIN_FULLNAME = os.getenv("ADMIN_FULLNAME")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD")


def _get_int_env(name: str, default: int) -> int:
    value = os.getenv(name)
    try:
        return int(value) if value is not None else int(default)
    except (TypeError, ValueError):
        return int(default)


MAX_ACTIVE_EXPERIMENTS_PER_SUBJECT = _get_int_env("MAX_ACTIVE_EXPERIMENTS_PER_SUBJECT", 10)
SERIES_EXPERIMENT_LIMIT = _get_int_env("SERIES_EXPERIMENT_LIMIT", 30)
SERIES_LOOKBACK_DAYS = _get_int_env("SERIES_LOOKBACK_DAYS", 30)
REST_COOLDOWN_DAYS = _get_int_env("REST_COOLDOWN_DAYS", 30)

CHECK_INTERVAL_SECONDS = _get_int_env("CHECK_INTERVAL_SECONDS", 30)

ENABLE_TEST_ENDPOINTS = os.getenv("ENABLE_TEST_ENDPOINTS", "0") == "1"
TEST_RESET_TOKEN = os.getenv("TEST_RESET_TOKEN", "")

TORTOISE_ORM = {
    "connections": {
        "default": {
            "engine": "tortoise.backends.asyncpg",
            "credentials": {
                "host": DB_HOST,
                "port": DB_PORT,
                "user": DB_USER,
                "password": DB_PASSWORD,
                "database": DB_NAME,
            },
            "minsize": 5,
            "maxsize": 10,
        }
    },
    "apps": {
        "models": {
            "models": ["models.db", "aerich.models"],
            "default_connection": "default",
        }
    }
}
