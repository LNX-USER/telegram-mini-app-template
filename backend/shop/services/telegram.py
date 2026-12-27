import logging

import httpx
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)


class TelegramError(Exception):
    pass


def call(method: str, **params):
    """Call the Bot API. https://core.telegram.org/bots/api"""
    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/{method}"
    try:
        answer = httpx.post(url, json=params, timeout=10).json()
    except (httpx.HTTPError, ValueError) as error:
        # The error text holds the URL, and the URL holds the bot token.
        raise TelegramError(f"{method}: {type(error).__name__}") from None
    if not answer.get("ok"):
        raise TelegramError(answer.get("description", "unknown error"))
    return answer["result"]


def bot_username() -> str:
    """Needed for invite links. Asked once an hour, not on every visit."""
    if settings.EMULATOR:
        return "your_bot"
    name = cache.get("bot_username")
    if name is None:
        try:
            name = call("getMe")["username"]
        except TelegramError as error:
            logger.warning("Cannot get the bot username: %s", error)
            return ""
        cache.set("bot_username", name, 3600)
    return name
