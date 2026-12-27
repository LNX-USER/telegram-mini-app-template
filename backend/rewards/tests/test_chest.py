from collections import Counter
from datetime import timedelta
from unittest import mock

from django.test import SimpleTestCase, TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from rewards.services import PRIZES, draw
from users.models import CustomUser


class DrawTest(SimpleTestCase):
    def test_every_ticket_belongs_to_the_right_prize(self):
        total = sum(prize.weight for prize in PRIZES)
        wins = Counter()
        for ticket in range(total):
            with mock.patch("rewards.services.secrets.randbelow", return_value=ticket):
                wins[draw()] += 1
        self.assertEqual(wins, {prize: prize.weight for prize in PRIZES})


class ChestTest(TestCase):
    def setUp(self):
        self.user = CustomUser.objects.create_user(1)
        self.api = APIClient()
        self.api.force_authenticate(self.user)

    def test_opens_once_a_day(self):
        self.assertTrue(self.api.get("/api/chest/").json()["available"])
        prize = self.api.post("/api/chest/").json()
        self.assertEqual(prize["balance"], prize["coins"])

        self.assertEqual(self.api.post("/api/chest/").status_code, 409)
        self.assertFalse(self.api.get("/api/chest/").json()["available"])
        self.user.refresh_from_db()
        self.assertEqual(self.user.balance, prize["coins"])

    def test_opens_again_tomorrow(self):
        self.api.post("/api/chest/")
        tomorrow = timezone.now() + timedelta(days=1)
        with mock.patch("rewards.services.timezone.now", return_value=tomorrow):
            self.assertEqual(self.api.post("/api/chest/").status_code, 200)
