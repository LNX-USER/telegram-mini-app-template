"""Messages of the bot about orders. Call them after the commit, not before it."""

from django.conf import settings

from shop.models import Order
from shop.texts import text
from telegram.bot_api import send_messages


def order_paid(order_id: int) -> None:
    order = Order.objects.prefetch_related("items__product").get(pk=order_id)
    report = words_for_admin(order)
    send_messages(
        [(order.user_id, words_for_buyer(order))]
        + [(admin_id, report) for admin_id in settings.ADMIN_IDS]
    )


def step_changed(order: Order) -> None:
    send_messages([(order.user_id, text(order.step, order.language, number=order.pk))])


def wrong_transfer(order: Order, problem: str) -> None:
    report = f"{order} is not paid: {problem}. Return the money or settle it with the buyer."
    send_messages([(admin_id, report) for admin_id in settings.ADMIN_IDS])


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
        return f"{money}, paid {order.ton_amount.normalize():f} GRAM"
    return f"{money}, paid by {order.get_method_display().lower()}"
