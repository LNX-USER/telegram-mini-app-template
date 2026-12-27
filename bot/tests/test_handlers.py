from unittest import mock

from aiogram.methods import AnswerPreCheckoutQuery, SendMessage

from handlers import payments
from services.backend import BackendUnavailable
from texts import EN, RU

from .base import ANN, BotTestCase


class PaymentsTest(BotTestCase):
    async def pre_checkout(self):
        query = {"currency": "XTR", "total_amount": 50, "invoice_payload": "order"}
        await self.feed(pre_checkout_query={"id": "q", "from": ANN} | query)
        [answer] = self.sent(AnswerPreCheckoutQuery)
        self.calls.clear()
        return answer.ok, answer.error_message

    async def test_pre_checkout_passes_on_the_answer(self):
        self.backend.pre_checkout_error.return_value = ""
        self.assertEqual(await self.pre_checkout(), (True, None))
        self.backend.pre_checkout_error.return_value = "Already paid."
        self.assertEqual(await self.pre_checkout(), (False, "Already paid."))

    async def test_no_money_is_taken_while_the_backend_is_down(self):
        self.backend.pre_checkout_error.side_effect = BackendUnavailable("down")
        self.assertEqual(await self.pre_checkout(), (False, RU["pay_later"]))

    async def test_a_payment_goes_to_the_outbox(self):
        payment = {
            "currency": "XTR",
            "total_amount": 50,
            "invoice_payload": "order",
            "telegram_payment_charge_id": "charge",
            "provider_payment_charge_id": "",
        }
        await self.feed(message=self.message(successful_payment=payment))
        path, data = self.outbox.put.call_args.args
        self.assertEqual((path, data["code"], data["charge_id"]), ("payments/", "order", "charge"))

    async def test_support_and_terms_answer(self):
        with (
            mock.patch.object(payments, "SUPPORT_CONTACT", "@help"),
            mock.patch.object(payments, "TERMS_URL", "https://example.com/terms"),
        ):
            await self.feed(message=self.message(text="/paysupport"))
            await self.feed(message=self.message(text="/terms"))
        support, terms = self.sent(SendMessage)
        self.assertEqual(support.text, RU["support"])
        self.assertIn("https://example.com/terms", terms.text)


class StartTest(BotTestCase):
    async def test_answers_and_saves_the_inviter(self):
        await self.feed(message=self.message(text="/start ref_ABC"))
        [answer] = self.sent(SendMessage)
        self.assertEqual(answer.text, RU["welcome"])
        self.backend.save_user.assert_awaited_once_with(1, "ann", "Ann", "ref_ABC")

    async def test_answers_even_if_the_backend_is_down(self):
        self.backend.save_user.side_effect = BackendUnavailable("down")
        with self.assertLogs("handlers.start", "WARNING"):
            await self.feed(message=self.message(text="/start"))
        self.assertEqual(len(self.sent(SendMessage)), 1)

    def test_both_languages_have_the_same_texts(self):
        self.assertEqual(EN.keys(), RU.keys())
