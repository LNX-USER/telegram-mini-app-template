import hashlib
import hmac

from aiogram import types
from config import ADMIN_IDS, ADMIN_SECRET


def is_admin(user_id: int) -> bool:
    """Return True if the Telegram user ID belongs to a configured admin."""
    return user_id in ADMIN_IDS


def admin_filter(event: types.Message | types.CallbackQuery) -> bool:
    return is_admin(event.from_user.id)


def generate_admin_token(user_id: int) -> str:
    if not ADMIN_SECRET:
        raise RuntimeError("ADMIN_SECRET is not configured")
    return hmac.new(
        ADMIN_SECRET.encode(),
        str(user_id).encode(),
        hashlib.sha256,
    ).hexdigest()


def verify_admin_token(user_id: int, token: str) -> bool:
    expected = generate_admin_token(user_id)
    return hmac.compare_digest(expected, token)