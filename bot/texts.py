"""Everything the bot says to users. Messages for admins stay in English."""

from config import APP_NAME, SUPPORT_CONTACT

EN = {
    "welcome": f"Welcome to {APP_NAME}. A free chest waits for you every day.",
    "open": "Open",
    "community": "Community",
    "paid": "Payment received. Your purchase is in the app.",
    "paid_coins": "Payment received. {coins} coins are on your balance.",
    "pay_later": "Payments are not available right now. Try again in a minute.",
    "invalid_invoice": "This invoice is not valid. Open the shop again.",
    "already_paid": "This order is already paid.",
    "not_sold": "This product is no longer sold.",
    "already_owned": "You already have this.",
    "support": f"Something wrong with a payment? Write to {SUPPORT_CONTACT} "
    "and attach the receipt from this chat. We can return your Stars.",
    "terms": "Terms of use: {url}",
}

RU = {
    "welcome": f"Добро пожаловать в {APP_NAME}. Каждый день тебя ждёт бесплатный сундук.",
    "open": "Открыть",
    "community": "Сообщество",
    "paid": "Оплата получена. Покупка уже в приложении.",
    "paid_coins": "Оплата получена. На баланс пришло {coins} монет.",
    "pay_later": "Оплата сейчас недоступна. Попробуй через минуту.",
    "invalid_invoice": "Этот счёт не подходит. Открой магазин ещё раз.",
    "already_paid": "Этот заказ уже оплачен.",
    "not_sold": "Этот товар больше не продаётся.",
    "already_owned": "У тебя это уже есть.",
    "support": f"Проблема с оплатой? Напиши {SUPPORT_CONTACT} "
    "и приложи чек из этого чата. Мы можем вернуть Stars.",
    "terms": "Условия использования: {url}",
}


def text(key: str, language: str | None, **values) -> str:
    table = RU if (language or "").startswith("ru") else EN
    return table[key].format(**values)
