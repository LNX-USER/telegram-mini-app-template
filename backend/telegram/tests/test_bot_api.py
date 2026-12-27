import io
import logging
from unittest import mock

import httpx
from django.core.cache import cache
from django.test import SimpleTestCase, override_settings

from telegram import bot_api

TOKEN = "7:very-secret"


@override_settings(TELEGRAM_BOT_TOKEN=TOKEN, EMULATOR=False)
class BotApiTest(SimpleTestCase):
    def setUp(self):
        cache.clear()

    def answer(self, **reply):
        """Replaces only the network, everything in httpx still runs."""
        return mock.patch.object(httpx.HTTPTransport, "handle_request", **reply)

    def test_returns_the_result(self):
        with self.answer(return_value=httpx.Response(200, json={"ok": True, "result": 5})):
            self.assertEqual(bot_api.call("getSomething"), 5)

    def test_a_refusal_keeps_the_reason(self):
        refusal = httpx.Response(400, json={"ok": False, "description": "BOT_BLOCKED"})
        with (
            self.answer(return_value=refusal),
            self.assertRaisesMessage(bot_api.TelegramError, "BOT_BLOCKED"),
        ):
            bot_api.call("sendMessage")

    def test_the_token_is_never_logged(self):
        log = io.StringIO()
        handler = logging.StreamHandler(log)
        root = logging.getLogger()
        self.addCleanup(root.setLevel, root.level)
        self.addCleanup(root.removeHandler, handler)
        root.setLevel(logging.INFO)
        root.addHandler(handler)

        ok = httpx.Response(200, json={"ok": True, "result": 5})
        with self.answer(return_value=ok):
            bot_api.call("getMe")
        with self.answer(side_effect=httpx.ConnectError(f"bot{TOKEN} failed")):
            self.assertEqual(bot_api.bot_username(), "")
        self.assertIn("ConnectError", log.getvalue())
        self.assertNotIn(TOKEN, log.getvalue())

    def test_asks_for_the_username_once(self):
        me = httpx.Response(200, json={"ok": True, "result": {"username": "shop_bot"}})
        with self.answer(return_value=me) as network:
            names = {bot_api.bot_username() for _ in range(3)}
        self.assertEqual((names, network.call_count), ({"shop_bot"}, 1))

    def test_a_dead_telegram_does_not_hold_up_every_visitor(self):
        with self.answer(side_effect=httpx.ConnectTimeout("slow")) as network:
            names = {bot_api.bot_username() for _ in range(3)}
        self.assertEqual((names, network.call_count), ({""}, 1))
