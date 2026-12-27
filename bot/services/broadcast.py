from __future__ import annotations

import asyncio
import logging
import time
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from aiogram import Bot
from aiogram.exceptions import (
    TelegramBadRequest,
    TelegramForbiddenError,
    TelegramRetryAfter,
)
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

from config import BROADCAST_CONCURRENCY, WEB_APP_URL
from services.backend import backend

logger = logging.getLogger(__name__)

ProgressCallback = Callable[[int, int, int, int], Awaitable[None]]


@dataclass
class BroadcastResult:
    run_id: str
    total: int
    sent: int = 0
    failed: int = 0


@dataclass
class BroadcastMessage:
    """Description of a broadcast post."""

    text: str
    image_file_id: str | None = None
    btn_text: str | None = None
    btn_url: str | None = None

    def build_markup(self) -> InlineKeyboardMarkup | None:
        if not self.btn_text or not self.btn_url:
            return None
        # The app must open inside Telegram: a plain link would open a browser.
        target = (
            {"web_app": WebAppInfo(url=self.btn_url)}
            if self.btn_url == WEB_APP_URL
            else {"url": self.btn_url}
        )
        button = InlineKeyboardButton(text=self.btn_text, **target)
        return InlineKeyboardMarkup(inline_keyboard=[[button]])


async def _send_one(
    bot: Bot,
    user_id: int,
    msg: BroadcastMessage,
    semaphore: asyncio.Semaphore,
    sent_ids: set[int],
    result: BroadcastResult,
) -> None:
    """Send one message with retry and deduplication."""
    if user_id in sent_ids:
        return

    async with semaphore:
        markup = msg.build_markup()
        retry_after = 0

        for attempt in range(3):
            if retry_after:
                await asyncio.sleep(retry_after)
                retry_after = 0

            try:
                if msg.image_file_id:
                    await bot.send_photo(
                        chat_id=user_id,
                        photo=msg.image_file_id,
                        caption=msg.text,
                        reply_markup=markup,
                    )
                else:
                    await bot.send_message(
                        chat_id=user_id,
                        text=msg.text,
                        reply_markup=markup,
                    )

                sent_ids.add(user_id)
                result.sent += 1
                return

            except TelegramRetryAfter as exc:
                retry_after = exc.retry_after + 1
                logger.warning(
                    "FloodWait %ds for user %d (attempt %d)",
                    retry_after,
                    user_id,
                    attempt + 1,
                )

            except (TelegramForbiddenError, TelegramBadRequest):
                result.failed += 1
                return

            except Exception as exc:
                logger.warning(
                    "Send error for user %d (attempt %d): %s",
                    user_id,
                    attempt + 1,
                    exc,
                )
                retry_after = 2**attempt

        result.failed += 1


async def run_broadcast(
    bot: Bot,
    msg: BroadcastMessage,
    *,
    progress_cb: ProgressCallback | None = None,
) -> BroadcastResult:
    """Broadcast a message to all active backend users."""
    run_id = str(uuid.uuid4())
    logger.info("Broadcast %s started", run_id)

    user_ids = await backend.user_ids()
    total = len(user_ids)
    result = BroadcastResult(run_id=run_id, total=total)
    sent_ids: set[int] = set()

    semaphore = asyncio.Semaphore(BROADCAST_CONCURRENCY)
    start_time = time.monotonic()

    chunk_size = 1_000
    for chunk_start in range(0, total, chunk_size):
        chunk = user_ids[chunk_start : chunk_start + chunk_size]
        tasks = [_send_one(bot, uid, msg, semaphore, sent_ids, result) for uid in chunk]
        await asyncio.gather(*tasks)

        processed = chunk_start + len(chunk)
        if progress_cb and processed < total:
            elapsed = int(time.monotonic() - start_time)
            await progress_cb(result.sent, result.failed, total, elapsed)

    logger.info(
        "Broadcast %s finished: sent=%d failed=%d total=%d",
        run_id,
        result.sent,
        result.failed,
        total,
    )
    return result
