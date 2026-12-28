from base64 import b64encode

from django.contrib.auth.models import Permission
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse_lazy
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

    def test_the_database_refuses_a_negative_balance(self):
        with self.assertRaises(IntegrityError):
            CustomUser.objects.update(balance=-1)


class HistoryTest(TestCase):
    def setUp(self):
        self.api = APIClient()
        self.api.force_authenticate(self.add_user(1, entries=45))
        self.add_user(2, entries=1)

    def add_user(self, pk, entries):
        user = CustomUser.objects.create_user(pk)
        for number in range(entries):
            post_entry(pk, 1, Entry.Kind.ADJUSTMENT, f"test:{pk}:{number}")
        return user

    def test_next_leads_through_all_own_entries(self):
        path, balances = "ledger/", []
        while path:
            page = self.api.get(f"/api/{path}").json()
            balances += [row["balance_after"] for row in page["results"]]
            path = page["next"]
        self.assertEqual(balances, list(range(45, 0, -1)))

    def test_a_made_up_cursor_is_not_found(self):
        for position in ("abc", "9" * 5000):
            cursor = b64encode(f"p={position}".encode()).decode()
            with self.subTest(position[:3]):
                response = self.api.get("/api/ledger/", {"cursor": cursor})
                self.assertEqual(
                    (response.status_code, response.json()["code"]), (404, "not_found")
                )

    def test_a_page_costs_one_query(self):
        with self.assertNumQueries(1):
            self.api.get("/api/ledger/")


class AdjustmentTest(TestCase):
    page = reverse_lazy("admin:ledger_entry_add")

    def setUp(self):
        CustomUser.objects.create_user(1, balance=10)
        self.client.force_login(CustomUser.objects.create_superuser(9))

    def add(self, amount):
        return self.client.post(self.page, {"user": 1, "amount": amount})

    def balance(self):
        return CustomUser.objects.get(pk=1).balance

    def test_a_superuser_corrects_a_balance_through_the_ledger(self):
        self.assertRedirects(self.add(-4), reverse_lazy("admin:ledger_entry_changelist"))
        entry = Entry.objects.get()
        self.assertEqual((entry.kind, entry.amount, self.balance()), ("adjustment", -4, 6))

    def test_impossible_amounts_are_form_errors(self):
        self.assertContains(self.add(-11), "The balance is only 10.")
        self.assertContains(self.add(0), "Zero changes nothing.")
        self.assertEqual(self.balance(), 10)

    def test_other_staff_cannot_do_it(self):
        staff = CustomUser.objects.create_user(3, is_staff=True)
        staff.user_permissions.add(Permission.objects.get(codename="add_entry"))
        self.client.force_login(staff)
        self.assertEqual(self.add(1000).status_code, 403)
