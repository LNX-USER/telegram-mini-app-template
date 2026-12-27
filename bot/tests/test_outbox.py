import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from services.backend import BackendRefused, BackendUnavailable
from services.outbox import Outbox


class FakeBackend:
    def __init__(self, *answers):
        self.answers = list(answers)
        self.sent = []

    async def request(self, method, path, data):
        self.sent.append((path, data["charge_id"]))
        answer = self.answers.pop(0) if self.answers else {"status": "paid"}
        if isinstance(answer, Exception):
            raise answer
        return answer


class OutboxTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = str(Path(folder.name) / "outbox.sqlite3")
        self.done = []
        self.refused = []

    def outbox(self, backend):
        async def on_done(note, answer):
            self.done.append(note)

        async def on_refused(path, data):
            self.refused.append(data)

        outbox = Outbox(self.path, backend, on_done, on_refused)
        self.addCleanup(outbox.close)
        return outbox

    async def test_a_payment_survives_a_restart_and_a_dead_backend(self):
        first = self.outbox(FakeBackend(BackendUnavailable("down")))
        first.put("payments/", {"charge_id": "a"}, {"chat_id": 1})
        self.assertFalse(await first.flush())

        backend = FakeBackend()
        second = self.outbox(backend)
        self.assertTrue(await second.flush())
        self.assertEqual(backend.sent, [("payments/", "a")])
        self.assertEqual((self.done, second.waiting()), ([{"chat_id": 1}], 0))

    async def test_a_refund_waits_for_its_payment(self):
        backend = FakeBackend(BackendUnavailable("down"))
        outbox = self.outbox(backend)
        outbox.put("payments/", {"charge_id": "a"}, {})
        outbox.put("refunds/", {"charge_id": "a"}, {})
        await outbox.flush()
        await outbox.flush()
        self.assertEqual([path for path, _ in backend.sent], ["payments/", "payments/", "refunds/"])

    async def test_a_refused_payment_is_reported_and_does_not_block_others(self):
        outbox = self.outbox(FakeBackend(BackendRefused("409")))
        outbox.put("payments/", {"charge_id": "a"}, {})
        outbox.put("payments/", {"charge_id": "b"}, {"chat_id": 2})
        self.assertTrue(await outbox.flush())
        self.assertEqual(self.refused, [{"charge_id": "a"}])
        self.assertEqual(self.done, [{"chat_id": 2}])

    async def test_a_user_who_blocked_the_bot_does_not_stop_the_queue(self):
        outbox = self.outbox(FakeBackend())

        async def blocked(note, answer):
            raise RuntimeError("bot was blocked by the user")

        outbox._on_done = blocked
        outbox.put("payments/", {"charge_id": "a"}, {})
        with self.assertLogs("services.outbox", "WARNING"):
            self.assertTrue(await outbox.flush())

    async def test_the_queue_survives_an_unexpected_error(self):
        outbox = self.outbox(FakeBackend(ValueError("not JSON")))
        outbox.put("payments/", {"charge_id": "a"}, {"chat_id": 1})
        with (
            mock.patch("services.outbox.FIRST_DELAY", 0),
            self.assertLogs("services.outbox", "ERROR"),
        ):
            sender = asyncio.create_task(outbox.run())
            async with asyncio.timeout(2):
                while outbox.waiting():
                    await asyncio.sleep(0)
            sender.cancel()
            await asyncio.gather(sender, return_exceptions=True)
        self.assertEqual(self.done, [{"chat_id": 1}])
