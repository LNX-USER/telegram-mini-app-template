"""What the shop writes to buyers. Messages for admins stay in English."""

EN = {
    "invoice": "Order {number}",
    "paid_goods": "Order {number} is paid. We are making it and will write when it leaves.",
    "paid_digital": "Thank you! {title} is open in the app and stays yours.",
    "making": "We are making order {number}.",
    "on_the_way": "Order {number} is on the way.",
    "delivered": "Order {number} is delivered. Enjoy!",
}

RU = {
    "invoice": "Заказ {number}",
    "paid_goods": "Заказ {number} оплачен. Уже готовим, напишем, когда он будет в пути.",
    "paid_digital": "Спасибо! «{title}» уже в приложении и останется у тебя.",
    "making": "Готовим заказ {number}.",
    "on_the_way": "Заказ {number} уже в пути.",
    "delivered": "Заказ {number} доставлен. Приятного аппетита!",
}


def text(key: str, language: str, **values) -> str:
    return (RU if language == "ru" else EN)[key].format(**values)
