import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from config import ADMIN_IDS, BOT_SECRET, OUTBOX_PATH, TELEGRAM_BOT_TOKEN
from handlers import admin, payments, start
from services.backend import backend
from services.outbox import Outbox
from texts import text

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


async def main() -> None:
    if not TELEGRAM_BOT_TOKEN or not BOT_SECRET:
        raise SystemExit("Set TELEGRAM_BOT_TOKEN and BOT_SECRET in .env")

    bot = Bot(TELEGRAM_BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))

    async def tell_buyer(note: dict, answer: dict) -> None:
        if answer.get("status") != "paid" or "chat_id" not in note:
            return
        key = "paid_coins" if answer["coins"] else "paid"
        await bot.send_message(note["chat_id"], text(key, note["language"], coins=answer["coins"]))

    async def tell_admins(path: str, data: dict) -> None:
        for admin_id in ADMIN_IDS:
            await bot.send_message(
                admin_id, f"The backend refused {path} Check it by hand:\n<code>{data}</code>"
            )

    outbox = Outbox(OUTBOX_PATH, backend, tell_buyer, tell_admins)
    dispatcher = Dispatcher(backend=backend, outbox=outbox)
    dispatcher.include_routers(admin.router, payments.router, start.router)

    # Keep pending updates: a payment made while the bot was down is one of them.
    await bot.delete_webhook(drop_pending_updates=False)
    sender = asyncio.create_task(outbox.run())
    try:
        await dispatcher.start_polling(bot)
    finally:
        sender.cancel()
        await backend.close()


if __name__ == "__main__":
    asyncio.run(main())
