import logging

from aiogram import Router
from aiogram.types import Message, PreCheckoutQuery

from config import MAX_DEPOSIT_STARS, MIN_DEPOSIT_STARS
from services.webhook import send_deposit_webhook, send_payment_webhook

logger = logging.getLogger(__name__)
router = Router()


@router.pre_checkout_query(lambda q: True)
async def process_pre_checkout(pcq: PreCheckoutQuery) -> None:
    payload = pcq.invoice_payload or ""
    currency = pcq.currency
    amount = pcq.total_amount

    logger.info(
        "PreCheckout user=%d payload=%s currency=%s amount=%d",
        pcq.from_user.id,
        payload,
        currency,
        amount,
    )

    if currency != "XTR":
        await pcq.answer(ok=False, error_message="Unsupported payment currency.")
        return

    if payload.startswith("stars_deposit:"):
        parts = payload.split(":")
        if len(parts) != 5:
            await pcq.answer(ok=False, error_message="Invalid deposit request.")
            return

        try:
            payload_user_id = int(parts[1])
            payload_amount = int(parts[2])
        except ValueError:
            await pcq.answer(ok=False, error_message="Invalid deposit request.")
            return

        if payload_user_id != pcq.from_user.id:
            logger.warning(
                "PreCheckout user mismatch: payload=%d actual=%d",
                payload_user_id,
                pcq.from_user.id,
            )
            await pcq.answer(
                ok=False,
                error_message="This payment belongs to another user.",
            )
            return

        if payload_amount != amount:
            await pcq.answer(ok=False, error_message="Payment amount mismatch.")
            return

        if amount < MIN_DEPOSIT_STARS:
            await pcq.answer(
                ok=False,
                error_message=f"Minimum deposit is {MIN_DEPOSIT_STARS} Stars.",
            )
            return

        if amount > MAX_DEPOSIT_STARS:
            await pcq.answer(
                ok=False,
                error_message=f"Maximum deposit is {MAX_DEPOSIT_STARS} Stars.",
            )
            return

        await pcq.answer(ok=True)
        return

    if payload.startswith("stars_invoice:"):
        await pcq.answer(ok=True)
        return

    await pcq.answer(ok=False, error_message="Unknown payment type.")


@router.message(lambda m: bool(m.successful_payment))
async def successful_payment_handler(message: Message) -> None:
    payment = message.successful_payment
    payload = payment.invoice_payload or ""

    data = {
        "currency": payment.currency,
        "total_amount": payment.total_amount,
        "invoice_payload": payment.invoice_payload,
        "telegram_payment_charge_id": payment.telegram_payment_charge_id,
        "provider_payment_charge_id": payment.provider_payment_charge_id,
    }

    try:
        if payload.startswith("stars_deposit:"):
            text = await send_deposit_webhook(data)
        elif payload.startswith("stars_invoice:"):
            text = await send_payment_webhook(data)
        else:
            logger.warning("Unknown payment payload: %s", payload)
            await message.answer("Payment received, but payload type is unknown.")
            return

        await message.answer(text=str(text))

    except Exception:
        logger.exception("Error handling successful_payment")
        await message.answer("Payment processing failed.")
