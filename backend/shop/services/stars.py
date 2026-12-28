"""Payments in Telegram Stars, the only currency allowed for digital goods.

https://core.telegram.org/bots/payments-stars
"""

import logging

from django.conf import settings
from django.db import transaction

from config.errors import Refusal, TryLater
from shop.models import Order
from telegram import bot_api

from .orders import mark_paid, mark_refunded, owns

logger = logging.getLogger(__name__)

CURRENCY = "XTR"


def invoice_link(order: Order, language: str) -> str:
    if settings.EMULATOR:
        return f"https://t.me/$dev-{order.code}"
    title, text = order.product.words(language)
    try:
        return bot_api.call(
            "createInvoiceLink",
            title=title,
            description=text,
            payload=order.code,
            currency=CURRENCY,
            prices=[{"label": title, "amount": order.price}],
        )
    except bot_api.TelegramError as error:
        logger.error("No invoice link for order %s: %s", order.code, error)
        raise TryLater from error


def find_order(code: str, user_id: int, currency: str, amount: int) -> Order | None:
    """The order that this payment is for, only if everything matches."""
    if currency != CURRENCY:
        return None
    return (
        Order.objects.select_related("product")
        .filter(code=code, user_id=user_id, price=amount, method=Order.Method.STARS)
        .first()
    )


def pre_checkout_error(code: str, user_id: int, currency: str, amount: int) -> str:
    """Why Telegram must not take the money. Empty when it may."""
    order = find_order(code, user_id, currency, amount)
    if order is None:
        return "invalid_invoice"
    if order.status != Order.Status.PENDING:
        return "already_paid"
    if not order.product.is_active:
        return "not_sold"
    if order.product.once and owns(user_id, order.product):
        return "already_owned"
    return ""


def apply_payment(code: str, user_id: int, currency: str, amount: int, charge_id: str) -> Order:
    """The money has been taken. Telegram may report it more than once.

    A mismatch means money came in and there is nothing to give for it: a person must look.
    """
    if find_order(code, user_id, currency, amount) is None:
        logger.error("Payment %s does not match order %s", charge_id, code)
        raise Refusal("mismatch")
    order = mark_paid(code, charge_id)
    if order.external_id != charge_id:
        logger.error("Payment %s is a second one for order %s", charge_id, code)
        raise Refusal("mismatch")
    return order


def refund(code: str) -> Order:
    """Return the Stars, then take back the coins."""
    with transaction.atomic():
        order = Order.objects.select_for_update().get(code=code)
        if order.method != Order.Method.STARS or order.status not in (
            Order.Status.PAID,
            Order.Status.REFUNDING,
        ):
            raise ValueError("Only paid Stars orders can be refunded.")
        order.status = Order.Status.REFUNDING
        order.save(update_fields=["status"])

    # Outside the transaction: a slow network must not hold the row lock.
    # If the answer is lost, the order stays in "refunding" and can be retried.
    if not settings.EMULATOR:
        try:
            bot_api.call(
                "refundStarPayment",
                user_id=order.user_id,
                telegram_payment_charge_id=order.external_id,
            )
        except bot_api.TelegramError as error:
            if "CHARGE_ALREADY_REFUNDED" not in str(error):
                raise
    return mark_refunded(code)


def apply_refund(charge_id: str) -> None:
    """Telegram told the bot about a refund, maybe one made outside the admin."""
    order = Order.objects.filter(external_id=charge_id, method=Order.Method.STARS).first()
    if order is None:
        logger.warning("Refund for an unknown charge")
        return
    mark_refunded(order.code)
