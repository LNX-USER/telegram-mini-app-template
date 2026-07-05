import os
from dotenv import find_dotenv, load_dotenv

load_dotenv(find_dotenv())


def get_int_env(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return int(value)


def get_admin_ids() -> set[int]:
    raw_admins = os.getenv("ADMIN_IDS", "")
    admin_ids: set[int] = set()
    for value in raw_admins.split(","):
        value = value.strip()
        if value:
            admin_ids.add(int(value))
    return admin_ids


TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
APP_NAME = os.getenv("APP_NAME", "Mini App")
WEB_APP_URL = os.getenv("WEB_APP_URL", "")
COMMUNITY_URL = os.getenv("COMMUNITY_URL", "")

BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000").rstrip("/")
BACKEND_REGISTER_PATH = os.getenv(
    "BACKEND_REGISTER_PATH",
    "/api/users/register/",
)
BACKEND_USER_IDS_PATH = os.getenv(
    "BACKEND_USER_IDS_PATH",
    "/api/users/ids/",
)
BACKEND_WEBHOOK_PATH = os.getenv(
    "BACKEND_WEBHOOK_PATH",
    "/api/payments/stars-webhook/",
)

WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "")
ADMIN_IDS = get_admin_ids()
ADMIN_SECRET = os.getenv("ADMIN_SECRET", "")

WELCOME_MESSAGE = os.getenv(
    "WELCOME_MESSAGE",
    "Welcome to {app_name}. Open the Mini App to continue.",
)
START_BUTTON_TEXT = os.getenv("START_BUTTON_TEXT", "Open Mini App")
COMMUNITY_BUTTON_TEXT = os.getenv("COMMUNITY_BUTTON_TEXT", "Community")
BROADCAST_DEFAULT_BUTTON_TEXT = os.getenv(
    "BROADCAST_DEFAULT_BUTTON_TEXT",
    "Open Mini App",
)

MIN_DEPOSIT_STARS = get_int_env("MIN_DEPOSIT_STARS", 150)
MAX_DEPOSIT_STARS = get_int_env("MAX_DEPOSIT_STARS", 50_000)
BROADCAST_CONCURRENCY = get_int_env("BROADCAST_CONCURRENCY", 25)
BROADCAST_PROGRESS_EVERY = get_int_env("BROADCAST_PROGRESS_EVERY", 2_000)
RATE_LIMIT_SECONDS = get_int_env("RATE_LIMIT_SECONDS", 3)
