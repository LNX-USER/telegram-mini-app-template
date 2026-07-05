import logging
import time

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
    WebAppInfo,
)

from config import BROADCAST_DEFAULT_BUTTON_TEXT, WEB_APP_URL
from middlewares.admin_auth import admin_filter, is_admin
from services.broadcast import BroadcastMessage, run_broadcast
from states.broadcast import BroadcastStates

logger = logging.getLogger(__name__)
router = Router()

CB_CONFIRM = "bc:confirm"
CB_EDIT = "bc:edit"
CB_CANCEL = "bc:cancel"


@router.message(Command("broadcast"), admin_filter)
async def cmd_broadcast(message: Message, state: FSMContext) -> None:
    current = await state.get_state()
    if current == BroadcastStates.broadcasting:
        await message.answer("A broadcast is already running.")
        return

    await state.clear()
    await state.set_state(BroadcastStates.waiting_text)
    await message.answer(
        "<b>Step 1 - Message text</b>\n\n"
        "Send the broadcast text. HTML formatting is supported.\n\n"
        "Use /cancel to stop.",
        parse_mode="HTML",
    )


@router.message(BroadcastStates.waiting_text, admin_filter)
async def step_text(message: Message, state: FSMContext) -> None:
    if message.text and message.text.strip() == "/cancel":
        await _cancel(message, state)
        return

    text = message.text or message.caption
    if not text:
        await message.answer("Please send message text.")
        return

    await state.update_data(text=text)
    await state.set_state(BroadcastStates.waiting_image)
    await message.answer(
        "<b>Step 2 - Image</b>\n\n"
        "Send an image for the broadcast.\n"
        "Use /skip to send without an image.",
        parse_mode="HTML",
    )


@router.message(BroadcastStates.waiting_image, F.photo, admin_filter)
async def step_image_photo(message: Message, state: FSMContext) -> None:
    file_id = message.photo[-1].file_id
    await state.update_data(image_file_id=file_id)
    await _ask_button_text(message, state)


@router.message(BroadcastStates.waiting_image, F.text, admin_filter)
async def step_image_text(message: Message, state: FSMContext) -> None:
    text = message.text.strip()
    if text.lower() in ("/skip", "skip"):
        await state.update_data(image_file_id=None)
        await _ask_button_text(message, state)
    elif text == "/cancel":
        await _cancel(message, state)
    else:
        await message.answer("Send an image or /skip to continue without one.")


async def _ask_button_text(message: Message, state: FSMContext) -> None:
    await state.set_state(BroadcastStates.waiting_btn_text)
    await message.answer(
        "<b>Step 3 - Button</b>\n\n"
        "Send button text.\n"
        "Use /skip to use the default Mini App button.",
        parse_mode="HTML",
    )


@router.message(BroadcastStates.waiting_btn_text, F.text, admin_filter)
async def step_btn_text(message: Message, state: FSMContext) -> None:
    text = message.text.strip()

    if text == "/cancel":
        await _cancel(message, state)
        return

    if text.lower() in ("/skip", "skip"):
        await state.update_data(
            btn_text=BROADCAST_DEFAULT_BUTTON_TEXT,
            btn_url=None,
            use_webapp=True,
        )
        await _show_preview(message, state)
        return

    await state.update_data(btn_text=text, use_webapp=False)
    await state.set_state(BroadcastStates.waiting_btn_url)
    await message.answer(
        "<b>Step 4 - Button URL</b>\n\n"
        "Send an HTTPS URL.\n"
        "Use /skip to open the Mini App.",
        parse_mode="HTML",
    )


@router.message(BroadcastStates.waiting_btn_url, F.text, admin_filter)
async def step_btn_url(message: Message, state: FSMContext) -> None:
    text = message.text.strip()

    if text == "/cancel":
        await _cancel(message, state)
        return

    if text.lower() in ("/skip", "skip"):
        await state.update_data(btn_url=None, use_webapp=True)
    else:
        if not text.startswith("https://"):
            await message.answer("URL must start with https://")
            return
        await state.update_data(btn_url=text, use_webapp=False)

    await _show_preview(message, state)


async def _show_preview(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    msg = _build_broadcast_message(data)

    await state.set_state(BroadcastStates.preview_confirm)

    confirm_kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="Send", callback_data=CB_CONFIRM),
                InlineKeyboardButton(text="Edit", callback_data=CB_EDIT),
                InlineKeyboardButton(text="Cancel", callback_data=CB_CANCEL),
            ]
        ]
    )

    await message.answer("<b>Broadcast preview:</b>", parse_mode="HTML")
    await _send_broadcast_msg_to(message.bot, message.chat.id, msg)
    await message.answer("Choose an action:", reply_markup=confirm_kb)


def _build_broadcast_message(data: dict) -> BroadcastMessage:
    use_webapp = data.get("use_webapp", False)
    btn_text = data.get("btn_text")
    btn_url = data.get("btn_url") or (WEB_APP_URL if use_webapp else None)

    return BroadcastMessage(
        text=data.get("text", ""),
        image_file_id=data.get("image_file_id"),
        btn_text=btn_text if btn_url else None,
        btn_url=btn_url,
    )


async def _send_broadcast_msg_to(bot: Bot, chat_id: int, msg: BroadcastMessage) -> None:
    """Send one preview message to a specific chat."""
    markup = None
    if msg.btn_text and msg.btn_url:
        button = (
            InlineKeyboardButton(
                text=msg.btn_text,
                web_app=WebAppInfo(url=msg.btn_url),
            )
            if msg.btn_url == WEB_APP_URL
            else InlineKeyboardButton(text=msg.btn_text, url=msg.btn_url)
        )
        markup = InlineKeyboardMarkup(inline_keyboard=[[button]])

    if msg.image_file_id:
        await bot.send_photo(
            chat_id,
            photo=msg.image_file_id,
            caption=msg.text,
            reply_markup=markup,
            parse_mode="HTML",
        )
    else:
        await bot.send_message(
            chat_id,
            text=msg.text,
            reply_markup=markup,
            parse_mode="HTML",
        )


@router.callback_query(F.data == CB_CONFIRM, BroadcastStates.preview_confirm)
async def cb_confirm(callback: CallbackQuery, state: FSMContext, bot: Bot) -> None:
    if not is_admin(callback.from_user.id):
        await callback.answer("Access denied.", show_alert=True)
        return

    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.answer()

    data = await state.get_data()
    msg = _build_broadcast_message(data)

    await state.set_state(BroadcastStates.broadcasting)

    status_msg = await callback.message.answer("Starting broadcast...")
    start_ts = time.monotonic()

    async def progress(sent: int, failed: int, total: int, elapsed: int) -> None:
        eta = int((elapsed / max(sent + failed, 1)) * (total - sent - failed))
        await status_msg.edit_text(
            f"<b>Broadcast progress</b>\n\n"
            f"Total: {total}\n"
            f"Sent: {sent}\n"
            f"Failed: {failed}\n\n"
            f"<b>Elapsed: {elapsed}s | ETA: {eta}s</b>",
            parse_mode="HTML",
        )

    try:
        result = await run_broadcast(bot, msg, progress_cb=progress)
        elapsed = int(time.monotonic() - start_ts)
        await status_msg.edit_text(
            f"<b>Broadcast finished.</b>\n\n"
            f"Total: {result.total}\n"
            f"Sent: {result.sent}\n"
            f"Failed: {result.failed}\n\n"
            f"<b>Time: {elapsed}s</b>",
            parse_mode="HTML",
        )
    except Exception as exc:
        logger.exception("Broadcast error")
        await status_msg.edit_text(f"Broadcast failed: {exc}")
    finally:
        await state.clear()


@router.callback_query(F.data == CB_EDIT, BroadcastStates.preview_confirm)
async def cb_edit(callback: CallbackQuery, state: FSMContext) -> None:
    if not is_admin(callback.from_user.id):
        await callback.answer("Access denied.", show_alert=True)
        return

    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.answer()
    await state.set_state(BroadcastStates.waiting_text)
    await callback.message.answer(
        "<b>Send the new broadcast text:</b>",
        parse_mode="HTML",
    )


@router.callback_query(F.data == CB_CANCEL, BroadcastStates.preview_confirm)
async def cb_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    if not is_admin(callback.from_user.id):
        await callback.answer("Access denied.", show_alert=True)
        return

    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.answer()
    await state.clear()
    await callback.message.answer("Broadcast canceled.")


@router.message(Command("cancel"), admin_filter)
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    await _cancel(message, state)


async def _cancel(message: Message, state: FSMContext) -> None:
    current = await state.get_state()
    if current == BroadcastStates.broadcasting:
        await message.answer("A running broadcast cannot be canceled.")
        return
    await state.clear()
    await message.answer("Broadcast draft canceled.")


@router.message(Command("admin"), admin_filter)
async def cmd_admin_help(message: Message) -> None:
    await message.answer(
        "<b>Admin panel</b>\n\n"
        "Available commands:\n"
        "/broadcast - create and send a broadcast\n"
        "/cancel - cancel the current action\n",
        parse_mode="HTML",
    )


@router.message(Command("admin", "broadcast"))
async def block_non_admin(message: Message) -> None:
    """Ignore admin commands from non-admin users."""
    logger.warning(
        "Non-admin %d tried admin command: %s",
        message.from_user.id,
        message.text,
    )
