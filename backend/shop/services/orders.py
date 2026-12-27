from django.db import transaction
from django.utils import timezone

from ledger.models import Entry
from ledger.services import post_entry
from shop.models import Order, Product
from users.models import CustomUser

NANO = 10**9


class ShopError(Exception):
    """The buyer can fix this. The code is translated in the app."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def price_of(product: Product, method: str) -> int:
    if method == Order.Method.TON:
        # A second guard for the rule in Product.clean: digital goods never go for TON.
        if product.kind != Product.Kind.PHYSICAL or not product.price_ton:
            raise ShopError("method_not_allowed")
        return int(product.price_ton * NANO)
    if product.kind == Product.Kind.PHYSICAL:
        raise ShopError("method_not_allowed")
    price = product.price_stars if method == Order.Method.STARS else product.price_coins
    if not price:
        raise ShopError("method_not_allowed")
    return price


@transaction.atomic
def create_order(user_id: int, product: Product, method: str, delivery: str = "") -> Order:
    price = price_of(product, method)
    if product.kind == Product.Kind.PHYSICAL and not delivery.strip():
        raise ShopError("delivery_required")

    # Locks the buyer, so two taps cannot buy a one per person item twice.
    CustomUser.objects.select_for_update().get(pk=user_id)
    if product.once and owns(user_id, product):
        raise ShopError("already_owned")

    order = Order.objects.create(
        user_id=user_id,
        product=product,
        method=method,
        price=price,
        coins=product.coins,
        delivery=delivery.strip(),
    )
    if method == Order.Method.COINS:
        post_entry(user_id, -price, Entry.Kind.SPEND, f"order:{order.code}")
        order = mark_paid(order.code, None)
    return order


def owns(user_id: int, product: Product) -> bool:
    return Order.objects.filter(user_id=user_id, product=product, status=Order.Status.PAID).exists()


@transaction.atomic
def mark_paid(code: str, external_id: str | None) -> Order:
    """Give the buyer what they paid for. Safe to call again."""
    order = Order.objects.select_for_update().get(code=code)
    if order.status != Order.Status.PENDING:
        return order
    order.status = Order.Status.PAID
    order.external_id = external_id
    order.paid_at = timezone.now()
    order.save(update_fields=["status", "external_id", "paid_at"])
    if order.coins:
        post_entry(order.user_id, order.coins, Entry.Kind.PURCHASE, f"order:{order.code}")
    return order


@transaction.atomic
def mark_refunded(code: str) -> Order:
    """Take back the coins of a refunded order. Safe to call again."""
    order = Order.objects.select_for_update().get(code=code)
    if order.status not in (Order.Status.PAID, Order.Status.REFUNDING):
        return order
    order.status = Order.Status.REFUNDED
    order.save(update_fields=["status"])

    buyer = CustomUser.objects.select_for_update().get(pk=order.user_id)
    # Coins already spent cannot be taken back, the balance stops at zero.
    taken = min(order.coins, buyer.balance)
    if taken:
        post_entry(buyer.pk, -taken, Entry.Kind.REFUND, f"refund:{order.code}")
    return order
