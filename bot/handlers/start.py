import logging
import os
from datetime import datetime

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import (
    FSInputFile,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
    WebAppInfo,
)

from config import (
    APP_NAME,
    COMMUNITY_BUTTON_TEXT,
    COMMUNITY_URL,
    RATE_LIMIT_SECONDS,
    START_BUTTON_TEXT,
    WEB_APP_URL,
    WELCOME_MESSAGE,
)
from services.registration import ensure_registered

logger = logging.getLogger(__name__)
router = Router()

_BANNER_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)),
    "media",
    "banner.jpg",
)

_last_requests: dict[int, datetime] = {}


def _check_rate_limit(user_id: int) -> bool:
    now = datetime.now()
    last = _last_requests.get(user_id)
    if last and (now - last).total_seconds() < RATE_LIMIT_SECONDS:
        return False
    _last_requests[user_id] = now
    return True


def _build_keyboard() -> InlineKeyboardMarkup | None:
    buttons: list[InlineKeyboardButton] = []
    if WEB_APP_URL:
        buttons.append(
            InlineKeyboardButton(
                text=START_BUTTON_TEXT,
                web_app=WebAppInfo(url=WEB_APP_URL),
            )
        )
    if COMMUNITY_URL:
        buttons.append(
            InlineKeyboardButton(text=COMMUNITY_BUTTON_TEXT, url=COMMUNITY_URL)
        )
    if not buttons:
        return None
    return InlineKeyboardMarkup(inline_keyboard=[buttons])


@router.message(Command("start"))
async def cmd_start(message: Message) -> None:
    if not message.from_user:
        return

    user_id = message.from_user.id
    if not _check_rate_limit(user_id):
        await message.answer("Please wait before sending this command again.")
        return

    username = message.from_user.username or f"user_{user_id}"
    args = message.text.split() if message.text else []
    referral_code = args[1] if len(args) > 1 else None

    await ensure_registered(user_id, username, referral_code)

    welcome_text = WELCOME_MESSAGE.format(app_name=APP_NAME)
    keyboard = _build_keyboard()

    try:
        if os.path.exists(_BANNER_PATH):
            await message.answer_photo(
                photo=FSInputFile(_BANNER_PATH),
                caption=welcome_text,
                reply_markup=keyboard,
            )
        else:
            await message.answer(welcome_text, reply_markup=keyboard)
    except Exception:
        logger.exception("Error sending start message to %d", user_id)
        await message.answer("Something went wrong. Please try again later.")
