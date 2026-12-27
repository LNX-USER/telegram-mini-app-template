import base64
from io import StringIO
from unittest import mock

import httpx
from django.core.cache import cache
from django.core.management import call_command
from django.test import SimpleTestCase, override_settings

from shop.models import Order
from shop.services.ton import comment_payload

from .base import ShopTestCase

NANO = 10**9


class CommentPayloadTest(SimpleTestCase):
    def test_builds_the_cell_that_wallets_expect(self):
        # Magic, sizes, one root, 12 bytes of cells; no refs, 10 bytes, opcode 0, text.
        expected = "b5ee9c72" + "0101" + "0101" + "00" + "0c" + "00" + "0014" + "00000000"
        self.assertEqual(
            base64.b64decode(comment_payload("order1")).hex(), expected + b"order1".hex()
        )

    def test_refuses_a_comment_that_needs_two_cells(self):
        with self.assertRaises(ValueError):
            comment_payload("x" * 124)


@override_settings(TON_WALLET="UQshop", TON_NETWORK="testnet", EMULATOR=False)
class TonTest(ShopTestCase):
    def setUp(self):
        super().setUp()
        answer = self.buy("tee", "ton", delivery="Ann, 1 Main St").json()
        self.transfer = answer["transfer"]
        self.code = answer["order"]["code"]

    def network(self, *messages, status=200):
        request = httpx.Request("GET", "https://testnet.toncenter.com")
        answer = httpx.Response(status, request=request, json={"messages": list(messages)})
        return mock.patch("shop.services.ton.httpx.get", return_value=answer)

    def check(self, *messages, **answer):
        cache.clear()
        with self.network(*messages, **answer):
            return self.api.get(f"/api/orders/{self.code}/")

    def message(self, **change):
        return {
            "value": str(int(4.5 * NANO)),
            "bounced": False,
            "in_msg_tx_hash": "tx1",
            "message_content": {"decoded": {"type": "text_comment", "comment": self.code}},
        } | change

    def test_asks_for_the_right_transfer(self):
        self.assertEqual(self.transfer["address"], "UQshop")
        self.assertEqual(self.transfer["amount"], "4500000000")
        self.assertIn(self.code.encode(), base64.b64decode(self.transfer["payload"]))

    def test_an_arrived_transfer_pays_the_order(self):
        self.assertEqual(self.check(self.message()).json()["status"], "paid")
        self.assertEqual(Order.objects.get().external_id, "tx1")

    def test_wrong_transfers_do_not_pay(self):
        other = {"decoded": {"comment": "someone else"}}
        for change in (
            {"value": "1"},
            {"bounced": True},
            {"in_msg_tx_hash": None},
            {"message_content": other},
            {"message_content": None},
        ):
            with self.subTest(change):
                status = self.check(self.message(**change)).json()["status"]
                self.assertEqual(status, "pending")

    def test_a_silent_network_is_not_a_failed_payment(self):
        response = self.check(status=500)
        self.assertEqual((response.status_code, response.json()["code"]), (503, "try_later"))
        self.assertEqual(Order.objects.get().status, "pending")

    def test_impatient_polling_does_not_reach_the_network(self):
        with self.network() as network:
            for _ in range(5):
                self.assertEqual(self.api.get(f"/api/orders/{self.code}/").status_code, 200)
        network.assert_called_once()

    def test_finds_the_payment_of_a_buyer_who_closed_the_app(self):
        with self.network(self.message()):
            call_command("check_ton_payments", stdout=StringIO())
        self.assertEqual(Order.objects.get().status, "paid")

    def test_a_wallet_can_read_who_asks_for_money(self):
        with self.settings(APP_NAME="Chest"):
            response = self.client.get("/api/tonconnect-manifest.json", secure=True)
        self.assertEqual(
            response.json(),
            {
                "url": "https://testserver",
                "name": "Chest",
                "iconUrl": "https://testserver/icon.png",
            },
        )
        self.assertEqual(response.headers["Access-Control-Allow-Origin"], "*")
