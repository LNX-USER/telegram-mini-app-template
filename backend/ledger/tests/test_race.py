from functools import partial

from config.tests.race import RaceTestCase
from ledger.models import Entry
from ledger.services import NotEnoughCoins, post_entry
from users.models import CustomUser


class LedgerRaceTest(RaceTestCase):
    def test_the_same_coins_are_not_spent_twice(self):
        CustomUser.objects.create_user(1, balance=100)
        results = self.run_together(
            *(partial(post_entry, 1, -100, Entry.Kind.SPEND, f"order:{i}") for i in range(8))
        )
        refused = [result for result in results if isinstance(result, NotEnoughCoins)]
        self.assertEqual((len(refused), CustomUser.objects.get().balance), (7, 0))

    def test_the_same_payment_is_credited_once(self):
        CustomUser.objects.create_user(1)
        self.run_together(*[partial(post_entry, 1, 50, Entry.Kind.PURCHASE, "order:1")] * 8)
        self.assertEqual(CustomUser.objects.get().balance, 50)
