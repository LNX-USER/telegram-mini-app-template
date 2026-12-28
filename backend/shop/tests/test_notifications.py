from unittest import mock

from django.test import override_settings

from shop.models import Order
from shop.services.orders import mark_paid, move_to_step
from shop.texts import EN, RU
from telegram.bot_api import TelegramError, background

from .base import CART, ShopTestCase


@override_settings(ADMIN_IDS=[8, 9])
class NotificationsTest(ShopTestCase):
    def pay(self, cart=CART, method="card", **extra):
        code = self.code(cart, method, **extra)
        with self.messages() as sent:
            mark_paid(code, code)
        return code, sent

    def test_a_paid_order_is_announced_once(self):
        code, sent = self.pay(comment="Ring twice")
        number = Order.objects.get().pk
        self.assertEqual(sent[0], (1, EN["paid_goods"].format(number=number)))
        report = (
            f"New order {number}\n2 × Latte\n1 × Croissant\nTotal: 12.40 USD, paid by card\n"
            "Address: 12 Green Street\nComment: Ring twice"
        )
        self.assertEqual(sent[1:], [(8, report), (9, report)])
        with self.messages() as repeated:
            mark_paid(code, code)
        self.assertEqual(repeated, [])

    def test_the_buyer_reads_in_the_language_of_the_order(self):
        _, sent = self.pay({"guide": 1}, "stars", language="ru")
        self.assertEqual(sent[0], (1, RU["paid_digital"].format(title="Гид")))
        self.assertIn("Total: 150 Stars", sent[1][1])

    def test_admins_see_how_much_ton_came(self):
        _, sent = self.pay(method="ton")
        self.assertIn("Total: 12.40 USD, paid 3.9 GRAM", sent[1][1])

    def test_every_new_step_is_announced_once(self):
        code, _ = self.pay()
        with self.messages() as sent:
            for step in ("on_the_way", "on_the_way", "delivered"):
                move_to_step(code, step)
        number = Order.objects.get().pk
        expected = [(1, EN[key].format(number=number)) for key in ("on_the_way", "delivered")]
        self.assertEqual(sent, expected)

    @override_settings(EMULATOR=False, PROVIDER_TOKEN="1:TEST")
    def test_a_silent_telegram_does_not_break_the_order(self):
        with mock.patch("telegram.bot_api.call", return_value="https://t.me/$x"):
            code = self.code(CART, "card")
        with (
            mock.patch("telegram.bot_api.call", side_effect=TelegramError("blocked")) as call,
            self.assertLogs("telegram.bot_api", "WARNING"),
        ):
            with self.captureOnCommitCallbacks(execute=True):
                mark_paid(code, "charge")
                move_to_step(code, "on_the_way")
            background.submit(int).result()
        self.assertEqual(call.call_count, 4)
        self.assertEqual(self.look(code)["step"], "on_the_way")

    def test_both_languages_have_the_same_texts(self):
        self.assertEqual(EN.keys(), RU.keys())
