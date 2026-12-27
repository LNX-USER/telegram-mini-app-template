import logging

from aiogram import Router
from aiogram.filters import CommandObject, CommandStart
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message, WebAppInfo

from config import COMMUNITY_URL, WEB_APP_URL
from services.backend import Backend, BackendRefused, BackendUnavailable
from texts import text

logger = logging.getLogger(__name__)
router = Router()


def open_app(language: str | None) -> InlineKeyboardButton | None:
    if not WEB_APP_URL:
        return None
    return InlineKeyboardButton(text=text("open", language), web_app=WebAppInfo(url=WEB_APP_URL))


def keyboard(language: str | None) -> InlineKeyboardMarkup | None:
    rows = []
    if button := open_app(language):
        rows.append([button])
    if COMMUNITY_URL:
        rows.append([InlineKeyboardButton(text=text("community", language), url=COMMUNITY_URL)])
    return InlineKeyboardMarkup(inline_keyboard=rows) if rows else None


@router.message(CommandStart())
async def start(message: Message, command: CommandObject, backend: Backend) -> None:
    user = message.from_user
    await message.answer(
        text("welcome", user.language_code), reply_markup=keyboard(user.language_code)
    )
    try:
        await backend.save_user(user.id, user.username or "", user.first_name, command.args or "")
    except (BackendUnavailable, BackendRefused) as error:
        # The user is saved anyway when they open the app.
        logger.warning("User %s is not saved: %s", user.id, error)
