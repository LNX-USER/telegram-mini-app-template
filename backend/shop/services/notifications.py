"""Messages of the bot about orders. Call them after the commit: they use the network."""

from django.conf import settings

from shop.models import Order
from shop.texts import text
from telegram.bot_api import send_message


def order_paid(order_id: int) -> None:
    order = Order.objects.prefetch_related("items__product").get(pk=order_id)
    send_message(order.user_id, words_for_buyer(order))
    for admin_id in settings.ADMIN_IDS:
        send_message(admin_id, words_for_admin(order))


def step_changed(order: Order) -> None:
    send_message(order.user_id, text(order.step, order.language, number=order.pk))


def words_for_buyer(order: Order) -> str:
    if order.method == Order.Method.STARS:
        title, _ = order.items.all()[0].product.words(order.language)
        return text("paid_digital", order.language, title=title)
    return text("paid_goods", order.language, number=order.pk)


def words_for_admin(order: Order) -> str:
    lines = [f"New order {order.pk}"]
    lines += [item.label("en") for item in order.items.all()]
    lines.append(f"Total: {total_for_admin(order)}")
    if order.address:
        lines.append(f"Address: {order.address}")
    if order.comment:
        lines.append(f"Comment: {order.comment}")
    return "\n".join(lines)


def total_for_admin(order: Order) -> str:
    if order.method == Order.Method.STARS:
        return f"{order.total} Stars"
    money = f"{order.total / 100:.2f} {settings.CURRENCY}"
    if order.method == Order.Method.TON:
        return f"{money}, paid {order.ton_amount.normalize():f} TON"
    return f"{money}, paid by {order.get_method_display().lower()}"
