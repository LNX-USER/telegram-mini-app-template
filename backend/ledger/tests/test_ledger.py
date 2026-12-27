from django.test import TestCase
from rest_framework.test import APIClient

from ledger.models import Entry
from ledger.services import NotEnoughCoins, post_entry
from users.models import CustomUser


class PostEntryTest(TestCase):
    def setUp(self):
        self.user = CustomUser.objects.create_user(1)

    def balance(self):
        self.user.refresh_from_db()
        return self.user.balance

    def test_adds_coins_and_writes_history(self):
        entry, created = post_entry(1, 100, Entry.Kind.PURCHASE, "order:1")
        self.assertTrue(created)
        self.assertEqual((entry.balance_after, self.balance()), (100, 100))

    def test_the_same_key_pays_once(self):
        first, _ = post_entry(1, 100, Entry.Kind.PURCHASE, "order:1")
        second, created = post_entry(1, 100, Entry.Kind.PURCHASE, "order:1")
        self.assertFalse(created)
        self.assertEqual(first, second)
        self.assertEqual(self.balance(), 100)

    def test_never_goes_below_zero(self):
        post_entry(1, 10, Entry.Kind.DAILY, "daily:1")
        with self.assertRaises(NotEnoughCoins):
            post_entry(1, -11, Entry.Kind.SPEND, "order:2")
        self.assertEqual(self.balance(), 10)
        self.assertEqual(Entry.objects.count(), 1)

    def test_balance_equals_the_sum_of_entries(self):
        for index, amount in enumerate((50, -20, 5, -35)):
            post_entry(1, amount, Entry.Kind.ADJUSTMENT, f"test:{index}")
        self.assertEqual(self.balance(), sum(Entry.objects.values_list("amount", flat=True)))


class HistoryTest(TestCase):
    def test_shows_only_own_entries(self):
        for pk in (1, 2):
            user = CustomUser.objects.create_user(pk)
            post_entry(pk, pk * 10, Entry.Kind.DAILY, f"daily:{pk}")
        client = APIClient()
        client.force_authenticate(user)
        amounts = [row["amount"] for row in client.get("/api/ledger/").json()["results"]]
        self.assertEqual(amounts, [20])
