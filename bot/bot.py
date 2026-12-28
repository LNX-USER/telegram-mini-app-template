import asyncio
import logging
from functools import partial

from aiogram import Bot, Dispatcher
from aiogram.exceptions import TelegramAPIError

from config import ADMIN_IDS, BACKEND_URL, BOT_SECRET, OUTBOX_PATH, TELEGRAM_BOT_TOKEN
from handlers import broadcast, payments, start
from services.backend import Backend
from services.outbox import Outbox
from texts import text

logger = logging.getLogger(__name__)

dispatcher = Dispatcher()
# Payments go first: no other handler may take a message that carries money.
dispatcher.include_routers(payments.router, broadcast.router, start.router)


async def tell_buyer(bot: Bot, note: dict, answer: dict) -> None:
    if answer.get("status") != "paid" or "chat_id" not in note:
        return
    key = "paid_coins" if answer["coins"] else "paid"
    await bot.send_message(note["chat_id"], text(key, note["language"], coins=answer["coins"]))


async def tell_admins(bot: Bot, path: str, data: dict) -> None:
    for admin_id in ADMIN_IDS:
        try:
            await bot.send_message(
                admin_id, f"The backend refused {path}. Check it by hand: {data}"
            )
        except TelegramAPIError as error:
            logger.warning("Admin %s got no message: %s", admin_id, type(error).__name__)


async def main() -> None:
    if not TELEGRAM_BOT_TOKEN or not BOT_SECRET:
        raise SystemExit("Set TELEGRAM_BOT_TOKEN and BOT_SECRET in .env")

    bot = Bot(TELEGRAM_BOT_TOKEN)
    backend = Backend(BACKEND_URL, BOT_SECRET)
    outbox = Outbox(OUTBOX_PATH, backend, partial(tell_buyer, bot), partial(tell_admins, bot))

    # Keep pending updates: a payment made while the bot was down is one of them.
    await bot.delete_webhook(drop_pending_updates=False)
    sender = asyncio.create_task(outbox.run())
    try:
        await dispatcher.start_polling(bot, backend=backend, outbox=outbox)
    finally:
        sender.cancel()
        await backend.close()
        outbox.close()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    asyncio.run(main())
