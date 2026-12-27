from aiogram import types

from config import ADMIN_IDS


def is_admin(user_id: int) -> bool:
    """Return True if the Telegram user ID belongs to a configured admin."""
    return user_id in ADMIN_IDS


def admin_filter(event: types.Message | types.CallbackQuery) -> bool:
    return is_admin(event.from_user.id)
