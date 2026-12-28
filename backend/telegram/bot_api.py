import logging
from typing import Any

import httpx
from django.conf import settings
from django.core.cache import cache
from django.utils import timezone

logger = logging.getLogger(__name__)

EMULATOR_CHAT = "emulator-chat"


class TelegramError(Exception):
    pass


def call(method: str, *, timeout: float = 10, **params) -> Any:
    """Call the Bot API. https://core.telegram.org/bots/api"""
    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/{method}"
    try:
        answer = httpx.post(url, json=params, timeout=timeout).json()
    except (httpx.HTTPError, ValueError) as error:
        # The error text holds the URL, and the URL holds the bot token.
        raise TelegramError(f"{method}: {type(error).__name__}") from None
    if not answer.get("ok"):
        raise TelegramError(answer.get("description", "unknown error"))
    return answer["result"]


def send_message(chat_id: int, text: str) -> None:
    """Never fails: people block the bot, and that must not break an order."""
    if settings.EMULATOR:
        # The emulator shows them in place of a chat, see emulator/views.py.
        message = {"chat_id": chat_id, "text": text, "sent_at": timezone.now()}
        cache.set(EMULATOR_CHAT, [*cache.get(EMULATOR_CHAT, []), message][-20:], None)
        logger.info("The bot writes to %s: %s", chat_id, text)
        return
    try:
        call("sendMessage", timeout=3, chat_id=chat_id, text=text)
    except TelegramError as error:
        logger.warning("No message to %s: %s", chat_id, error)


def bot_username() -> str:
    """Needed for invite links. Asked once an hour, not on every visit."""
    if settings.EMULATOR:
        return "your_bot"
    name = cache.get("bot_username")
    if name is None:
        try:
            name, seconds = call("getMe")["username"], 3600
        except TelegramError as error:
            logger.warning("Cannot get the bot username: %s", error)
            # Remember a failure too, or every visitor would wait for a dead Telegram.
            name, seconds = "", 30
        cache.set("bot_username", name, seconds)
    return name
