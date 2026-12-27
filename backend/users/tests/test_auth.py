from unittest import mock

from django.conf import settings
from django.test import TestCase, override_settings

from users.models import CustomUser
from users.services.init_data import InvalidInitData, check_init_data, sign_init_data

ANN = {"id": 1001, "username": "ann", "first_name": "Ann"}


class InitDataTest(TestCase):
    def test_accepts_what_telegram_signed(self):
        data = check_init_data(sign_init_data(ANN, "1:token", "ref_X"), "1:token", 60)
        self.assertEqual(data.user["id"], 1001)
        self.assertEqual(data.start_param, "ref_X")

    def test_refuses_another_bot_token(self):
        with self.assertRaises(InvalidInitData):
            check_init_data(sign_init_data(ANN, "1:token"), "2:token", 60)

    def test_refuses_a_changed_user(self):
        raw = sign_init_data(ANN, "1:token").replace("1001", "1002")
        with self.assertRaises(InvalidInitData):
            check_init_data(raw, "1:token", 60)

    def test_refuses_old_data(self):
        with mock.patch("users.services.init_data.time.time", return_value=1_000):
            raw = sign_init_data(ANN, "1:token")
        with self.assertRaisesMessage(InvalidInitData, "expired"):
            check_init_data(raw, "1:token", 60)

    def test_refuses_garbage(self):
        for raw in ("", "hash=", "hash=абв", "user=1&hash=00"):
            with self.subTest(raw), self.assertRaises(InvalidInitData):
                check_init_data(raw, "1:token", 60)


class SignInTest(TestCase):
    def sign_in(self, user=ANN, start_param=""):
        raw = sign_init_data(user, settings.TELEGRAM_BOT_TOKEN, start_param)
        return self.client.post("/api/auth/", {"init_data": raw}, "application/json")

    def test_returns_tokens_that_open_the_api(self):
        session = self.sign_in().json()
        headers = {"Authorization": f"Bearer {session['access']}"}
        self.assertEqual(self.client.get("/api/me/", headers=headers).json()["username"], "ann")

        fresh = self.client.post(
            "/api/auth/refresh/", {"refresh": session["refresh"]}, "application/json"
        )
        self.assertIn("access", fresh.json())

    def test_refuses_a_bad_signature(self):
        response = self.client.post("/api/auth/", {"init_data": "hash=1"}, "application/json")
        self.assertEqual(response.status_code, 403)

    def test_refuses_a_blocked_user(self):
        CustomUser.objects.create_user(1001, is_active=False)
        self.assertEqual(self.sign_in().status_code, 403)

    def test_updates_the_profile_on_the_next_visit(self):
        self.sign_in()
        self.sign_in(ANN | {"username": "ann_new"})
        self.assertEqual(CustomUser.objects.get().username, "ann_new")

    def test_two_users_can_share_a_username(self):
        self.sign_in()
        self.assertEqual(self.sign_in(ANN | {"id": 1002}).status_code, 200)

    def test_remembers_who_invited_a_new_user(self):
        inviter = CustomUser.objects.create_user(5)
        self.sign_in(start_param=f"ref_{inviter.referral_code}")
        self.assertEqual(CustomUser.objects.get(pk=1001).referred_by, inviter)
        inviter.refresh_from_db()
        self.assertEqual(inviter.balance, settings.REFERRAL_BONUS)

    def test_an_existing_user_cannot_be_invited(self):
        self.sign_in()
        inviter = CustomUser.objects.create_user(5)
        self.sign_in(start_param=f"ref_{inviter.referral_code}")
        self.assertIsNone(CustomUser.objects.get(pk=1001).referred_by)


class ClosedEndpointsTest(TestCase):
    def test_api_is_closed_by_default(self):
        self.assertEqual(self.client.get("/api/me/").status_code, 401)

    def test_health_is_open(self):
        self.assertEqual(self.client.get("/api/health/").json(), {"status": "ok"})

    @override_settings(BOT_SECRET="s3cret")
    def test_bot_endpoints_need_the_secret(self):
        for headers in ({}, {"X-Bot-Secret": "wrong"}):
            response = self.client.get("/api/bot/users/ids/", headers=headers)
            self.assertEqual(response.status_code, 403)

        CustomUser.objects.create_user(7)
        response = self.client.get("/api/bot/users/ids/", headers={"X-Bot-Secret": "s3cret"})
        self.assertEqual(response.json(), {"user_ids": [7]})

    @override_settings(BOT_SECRET="")
    def test_an_empty_secret_never_matches(self):
        response = self.client.get("/api/bot/users/ids/", headers={"X-Bot-Secret": ""})
        self.assertEqual(response.status_code, 403)
