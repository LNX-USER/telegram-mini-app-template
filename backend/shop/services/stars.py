"""Payments in Telegram Stars, the only currency allowed for digital goods.

https://core.telegram.org/bots/payments-stars
"""

import logging

from django.conf import settings
from django.db import transaction

from shop.models import Order

from . import telegram
from .orders import mark_paid, mark_refunded, owns

logger = logging.getLogger(__name__)

CURRENCY = "XTR"


def invoice_link(order: Order, language: str) -> str:
    if settings.EMULATOR:
        return f"https://t.me/$dev-{order.code}"
    product = order.product
    title, text = (
        (product.title_ru, product.text_ru)
        if language == "ru"
        else (product.title_en, product.text_en)
    )
    return telegram.call(
        "createInvoiceLink",
        title=title,
        description=text,
        payload=order.code,
        currency=CURRENCY,
        prices=[{"label": title, "amount": order.price}],
    )


def pre_checkout_error(code: str, user_id: int, currency: str, amount: int) -> str:
    """Why Telegram must not take the money. Empty when it may."""
    order = Order.objects.select_related("product").filter(code=code).first()
    if (
        order is None
        or order.method != Order.Method.STARS
        or order.user_id != user_id
        or (currency, amount) != (CURRENCY, order.price)
    ):
        return "This invoice is not valid. Open the shop again."
    if order.status != Order.Status.PENDING:
        return "This order is already paid."
    if not order.product.is_active:
        return "This product is no longer sold."
    if order.product.once and owns(user_id, order.product):
        return "You already have this."
    return ""


class PaymentMismatch(Exception):
    pass


def apply_payment(code: str, user_id: int, currency: str, amount: int, charge_id: str) -> Order:
    """The money has been taken. Telegram may report it more than once."""
    order = Order.objects.filter(code=code, method=Order.Method.STARS).first()
    if order is None or order.user_id != user_id or (currency, amount) != (CURRENCY, order.price):
        raise PaymentMismatch(f"payment {charge_id} does not match order {code}")
    order = mark_paid(code, charge_id)
    if order.external_id != charge_id:
        raise PaymentMismatch(f"order {code} is already paid by another charge")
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
            telegram.call(
                "refundStarPayment",
                user_id=order.user_id,
                telegram_payment_charge_id=order.external_id,
            )
        except telegram.TelegramError as error:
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
