from concurrent.futures import ThreadPoolExecutor
from unittest import skipUnless

from django.db import connection
from django.test import TransactionTestCase

from ledger.models import Entry
from ledger.services import NotEnoughCoins, post_entry
from users.models import CustomUser


@skipUnless(connection.vendor == "postgresql", "SQLite runs one writer at a time")
class RaceTest(TransactionTestCase):
    def run_together(self, jobs):
        def work(job):
            try:
                return job()
            except NotEnoughCoins:
                return None
            finally:
                connection.close()

        with ThreadPoolExecutor(8) as pool:
            return list(pool.map(work, jobs))

    def test_the_same_coins_are_not_spent_twice(self):
        CustomUser.objects.create_user(1)
        post_entry(1, 100, Entry.Kind.ADJUSTMENT, "start")
        done = self.run_together(
            [lambda i=i: post_entry(1, -100, Entry.Kind.SPEND, f"spend:{i}") for i in range(8)]
        )
        self.assertEqual(sum(result is not None for result in done), 1)
        self.assertEqual(CustomUser.objects.get().balance, 0)

    def test_the_same_payment_is_credited_once(self):
        CustomUser.objects.create_user(1)
        self.run_together([lambda: post_entry(1, 50, Entry.Kind.PURCHASE, "order:1")] * 8)
        self.assertEqual(CustomUser.objects.get().balance, 50)
