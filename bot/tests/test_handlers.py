import unittest
from datetime import UTC, datetime
from unittest import mock

from aiogram import Bot, Dispatcher
from aiogram.methods import AnswerPreCheckoutQuery, SendMessage
from aiogram.types import Update

from handlers import payments, start
from services.backend import Backend, BackendUnavailable
from texts import EN, RU

ANN = {"id": 1, "is_bot": False, "first_name": "Ann", "username": "ann", "language_code": "ru"}


class HandlersTest(unittest.IsolatedAsyncioTestCase):
    """Feeds real updates through the dispatcher and looks at the Bot API calls."""

    async def asyncSetUp(self):
        self.backend = mock.create_autospec(Backend, instance=True)
        self.outbox = mock.Mock()
        self.dispatcher = Dispatcher(backend=self.backend, outbox=self.outbox)
        for router in (payments.router, start.router):
            router._parent_router = None
            self.dispatcher.include_router(router)
        self.bot = Bot("1:test")
        patcher = mock.patch.object(Bot, "__call__", new=mock.AsyncMock())
        self.api = patcher.start()
        self.addCleanup(patcher.stop)

    async def feed(self, **update):
        update = Update.model_validate({"update_id": 1, **update}, context={"bot": self.bot})
        await self.dispatcher.feed_update(self.bot, update)
        return self.api.call_args.args[0] if self.api.called else None

    def message(self, **fields):
        chat = {"id": 1, "type": "private"}
        date = datetime.now(UTC)
        return {"message_id": 1, "date": date, "chat": chat, "from": ANN, **fields}

    def query(self):
        return {
            "id": "q",
            "from": ANN,
            "currency": "XTR",
            "total_amount": 50,
            "invoice_payload": "order",
        }

    async def test_pre_checkout_passes_on_the_answer(self):
        for error in ("", "This order is already paid."):
            self.backend.pre_checkout_error.return_value = error
            answer = await self.feed(pre_checkout_query=self.query())
            self.assertIsInstance(answer, AnswerPreCheckoutQuery)
            self.assertEqual((answer.ok, answer.error_message), (not error, error or None))

    async def test_no_money_is_taken_while_the_backend_is_down(self):
        self.backend.pre_checkout_error.side_effect = BackendUnavailable("down")
        answer = await self.feed(pre_checkout_query=self.query())
        self.assertEqual((answer.ok, answer.error_message), (False, RU["pay_later"]))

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

    async def test_start_answers_and_saves_the_inviter(self):
        entity = {"type": "bot_command", "offset": 0, "length": 6}
        answer = await self.feed(message=self.message(text="/start ref_ABC", entities=[entity]))
        self.assertIsInstance(answer, SendMessage)
        self.assertEqual(answer.text, RU["welcome"])
        self.backend.save_user.assert_awaited_once_with(1, "ann", "Ann", "ref_ABC")

    def test_both_languages_have_the_same_texts(self):
        self.assertEqual(EN.keys(), RU.keys())
