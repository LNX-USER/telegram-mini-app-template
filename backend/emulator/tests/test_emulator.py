import os
import subprocess
import sys

from django.conf import settings
from django.test import SimpleTestCase

from shop.tests.test_orders import ShopTestCase


class EmulatorTest(ShopTestCase):
    def test_signs_in_through_the_real_check(self):
        raw = self.client.get("/api/dev/init-data/?id=7&username=bob").json()["init_data"]
        session = self.client.post("/api/auth/", {"init_data": raw}, "application/json").json()
        self.assertEqual(session["user"]["username"], "bob")

    def test_a_test_payment_credits_coins(self):
        answer = self.buy("coins-600", "stars").json()
        code = answer["order"]["code"]
        self.assertEqual(answer["invoice_link"], f"https://t.me/$dev-{code}")
        self.client.post(f"/api/dev/invoices/{code}/")
        self.assertEqual(self.balance(), 600)
        self.assertEqual(self.client.post(f"/api/dev/invoices/{code}/").status_code, 409)
        self.assertEqual(self.balance(), 600)


class EmulatorIsOffTest(SimpleTestCase):
    """Loads the settings afresh, the way a server would."""

    def load(self, **env):
        clean = {"PATH": os.environ["PATH"], "PYTHON_DOTENV_DISABLED": "1"}
        code = "from django.conf import settings; print(settings.EMULATOR)"
        return subprocess.run(
            [sys.executable, "-c", code],
            cwd=settings.BASE_DIR,
            env=clean | {"DJANGO_SETTINGS_MODULE": "config.settings"} | env,
            capture_output=True,
            text=True,
        )

    def test_only_debug_without_a_token_turns_it_on(self):
        self.assertEqual(self.load(DJANGO_DEBUG="1").stdout.strip(), "True")
        with_token = self.load(DJANGO_DEBUG="1", TELEGRAM_BOT_TOKEN="1:x")
        self.assertEqual(with_token.stdout.strip(), "False")

    def test_production_does_not_start_without_secrets(self):
        result = self.load(TELEGRAM_BOT_TOKEN="1:x", BOT_SECRET="x")
        self.assertIn("Set SECRET_KEY in .env", result.stderr)

        ready = self.load(TELEGRAM_BOT_TOKEN="1:x", BOT_SECRET="x", SECRET_KEY="x" * 50)
        self.assertEqual(ready.stdout.strip(), "False")
