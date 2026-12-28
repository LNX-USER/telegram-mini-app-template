import logging
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import httpx
from django.conf import settings
from django.core.cache import cache
from django.utils import timezone

logger = logging.getLogger(__name__)

EMULATOR_CHAT = "emulator-chat"


# One thread per process sends the messages, so nobody waits for them. It starts with the
# first message, after gunicorn has made its workers, and finishes its work before an exit.
# It must not touch the database: nobody would close its connection.
background = ThreadPoolExecutor(max_workers=1, thread_name_prefix="bot-messages")


class TelegramError(Exception):
    pass


class TelegramUnavailable(TelegramError):
    """No answer at all, unlike a refusal."""


def call(method: str, *, client: httpx.Client | None = None, timeout: float = 10, **params) -> Any:
    """Call the Bot API. https://core.telegram.org/bots/api"""
    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/{method}"
    try:
        answer = (client or httpx).post(url, json=params, timeout=timeout).json()
    except (httpx.HTTPError, ValueError) as error:
        # The error text holds the URL, and the URL holds the bot token.
        raise TelegramUnavailable(f"{method}: {type(error).__name__}") from None
    if not answer.get("ok"):
        raise TelegramError(answer.get("description", "unknown error"))
    return answer["result"]


def send_messages(messages: list[tuple[int, str]]) -> None:
    """Takes (chat, text) and returns at once. A message that fails is only logged."""
    if settings.EMULATOR:
        # The emulator shows them in place of a chat, see emulator/views.py.
        now = timezone.now()
        new = [{"chat_id": chat_id, "text": text, "sent_at": now} for chat_id, text in messages]
        cache.set(EMULATOR_CHAT, [*cache.get(EMULATOR_CHAT, []), *new][-20:], None)
        for chat_id, text in messages:
            logger.info("The bot writes to %s: %s", chat_id, text)
        return
    background.submit(deliver, messages)


def deliver(messages: list[tuple[int, str]]) -> None:
    with httpx.Client() as client:
        for number, (chat_id, text) in enumerate(messages):
            try:
                call("sendMessage", client=client, timeout=3, chat_id=chat_id, text=text)
            except TelegramUnavailable as error:
                # The next ones would only wait for the same timeout.
                logger.warning("%s messages not sent: %s", len(messages) - number, error)
                return
            except TelegramError as error:
                # People block the bot, the others still get their message.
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
