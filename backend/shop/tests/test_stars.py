from unittest import mock

from django.test import override_settings

from ledger.models import Entry
from ledger.services import post_entry
from shop.models import Order, Product
from shop.services import stars
from telegram.bot_api import TelegramError

from .base import ShopTestCase

BOT = {"X-Bot-Secret": "s3cret"}


@override_settings(BOT_SECRET="s3cret", EMULATOR=False)
class StarsTest(ShopTestCase):
    def setUp(self):
        super().setUp()
        with mock.patch("telegram.bot_api.call", return_value="https://t.me/$x") as call:
            answer = self.buy("coins-100", "stars").json()
        self.invoice = call.call_args.kwargs
        self.link = answer["invoice_link"]
        self.code = answer["order"]["code"]
        self.payment = {
            "code": self.code,
            "user_id": 1,
            "currency": "XTR",
            "amount": 50,
            "charge_id": "charge-1",
        }

    def bot(self, path, data):
        return self.client.post(f"/api/bot/{path}/", data, "application/json", headers=BOT)

    def test_invoice_is_in_stars_and_names_the_order(self):
        self.assertEqual(self.link, "https://t.me/$x")
        self.assertEqual((self.invoice["currency"], self.invoice["payload"]), ("XTR", self.code))

    def pre_checkout(self, **change):
        return self.bot("pre-checkout", self.payment | change).json()["error"]

    def test_pre_checkout_lets_the_right_payment_through(self):
        self.assertEqual(self.pre_checkout(), "")

    def test_pre_checkout_refuses_an_invoice_that_does_not_match(self):
        for change in ({"user_id": 2}, {"amount": 1}, {"currency": "USD"}, {"code": "no"}):
            with self.subTest(change):
                self.assertEqual(self.pre_checkout(**change), "invalid_invoice")

    def test_pre_checkout_refuses_a_paid_order(self):
        self.bot("payments", self.payment)
        self.assertEqual(self.pre_checkout(), "already_paid")

    def test_pre_checkout_refuses_a_product_taken_off_sale(self):
        Product.objects.update(is_active=False)
        self.assertEqual(self.pre_checkout(), "not_sold")

    def test_pre_checkout_refuses_an_item_bought_for_coins_meanwhile(self):
        with mock.patch("telegram.bot_api.call", return_value="https://t.me/$x"):
            code = self.buy("crown", "stars").json()["order"]["code"]
        post_entry(1, 300, Entry.Kind.ADJUSTMENT, "test")
        self.buy("crown", "coins")
        self.assertEqual(self.pre_checkout(code=code, amount=150), "already_owned")

    def test_a_repeated_payment_is_credited_once(self):
        for _ in range(3):
            self.assertEqual(self.bot("payments", self.payment).status_code, 200)
        self.assertEqual(self.balance(), 100)
        self.assertEqual(Entry.objects.count(), 1)

    def test_a_payment_that_does_not_match_gives_nothing(self):
        for change in ({"amount": 1}, {"user_id": 2}, {"currency": "USD"}):
            with self.subTest(change):
                self.assertEqual(self.bot("payments", self.payment | change).status_code, 409)
        self.assertEqual(self.balance(), 0)

    def test_a_second_charge_for_one_order_is_reported(self):
        self.bot("payments", self.payment)
        with self.assertLogs("shop.services.stars", "ERROR"):
            response = self.bot("payments", self.payment | {"charge_id": "charge-2"})
        self.assertEqual((response.status_code, response.json()["code"]), (409, "mismatch"))
        self.assertEqual(self.balance(), 100)

    def test_a_silent_telegram_asks_to_try_later(self):
        with mock.patch("telegram.bot_api.call", side_effect=TelegramError("timeout")):
            response = self.buy("coins-100", "stars")
        self.assertEqual((response.status_code, response.json()["code"]), (503, "try_later"))

    def test_payments_need_the_bot_secret(self):
        response = self.client.post("/api/bot/payments/", self.payment, "application/json")
        self.assertEqual(response.status_code, 403)

    def test_refund_returns_stars_and_takes_coins(self):
        self.bot("payments", self.payment)
        with mock.patch("telegram.bot_api.call") as call:
            stars.refund(self.code)
        call.assert_called_once_with(
            "refundStarPayment", user_id=1, telegram_payment_charge_id="charge-1"
        )
        self.assertEqual(self.balance(), 0)
        self.assertEqual(Order.objects.get().status, "refunded")

        # Telegram also reports the refund to the bot, that must not take coins again.
        post_entry(1, 100, Entry.Kind.ADJUSTMENT, "test")
        self.bot("refunds", {"charge_id": "charge-1"})
        self.assertEqual(self.balance(), 100)

    def test_a_refund_with_a_lost_answer_can_be_retried(self):
        self.bot("payments", self.payment)
        with (
            mock.patch("telegram.bot_api.call", side_effect=TelegramError("timeout")),
            self.assertRaises(TelegramError),
        ):
            stars.refund(self.code)
        self.assertEqual((Order.objects.get().status, self.balance()), ("refunding", 100))

        done = TelegramError("Bad Request: CHARGE_ALREADY_REFUNDED")
        with mock.patch("telegram.bot_api.call", side_effect=done):
            stars.refund(self.code)
        self.assertEqual((Order.objects.get().status, self.balance()), ("refunded", 0))

    def test_spent_coins_do_not_make_the_balance_negative(self):
        self.bot("payments", self.payment)
        post_entry(1, -70, Entry.Kind.SPEND, "test")
        self.bot("refunds", {"charge_id": "charge-1"})
        self.assertEqual(self.balance(), 0)
