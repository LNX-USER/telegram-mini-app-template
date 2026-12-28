"""What the shop writes to buyers, in HTML of Telegram. Messages for admins stay in English."""

from html import escape

EN = {
    "invoice": "Order {number}",
    "paid_goods": "✅ <b>Order {number} is paid</b>\n\n{items}\n\n"
    "We are making it and will write when it leaves.",
    "paid_digital": "🎉 <b>Thank you!</b>\n\n{title} is open in the app and stays yours.",
    "making": "☕ <b>We are making order {number}</b>",
    "on_the_way": "📦 <b>Order {number} is on the way</b>\n\n{items}\n\n"
    "We will write when it is at your door.",
    "delivered": "🎉 <b>Order {number} is delivered</b>\n\n{items}\n\nEnjoy! ❤️",
    "open_order": "Open the order",
    "open_guide": "Read",
}

RU = {
    "invoice": "Заказ {number}",
    "paid_goods": "✅ <b>Заказ {number} оплачен</b>\n\n{items}\n\n"
    "Уже готовим. Напишем, когда он будет в пути.",
    "paid_digital": "🎉 <b>Спасибо!</b>\n\n«{title}» уже в приложении и останется у тебя.",
    "making": "☕ <b>Готовим заказ {number}</b>",
    "on_the_way": "📦 <b>Заказ {number} уже в пути</b>\n\n{items}\n\n"
    "Напишем, когда он будет у двери.",
    "delivered": "🎉 <b>Заказ {number} доставлен</b>\n\n{items}\n\nПриятного аппетита! ❤️",
    "open_order": "Открыть заказ",
    "open_guide": "Читать",
}


def text(key: str, language: str, **values) -> str:
    values = {name: escape(str(value)) for name, value in values.items()}
    return (RU if language == "ru" else EN)[key].format(**values)
