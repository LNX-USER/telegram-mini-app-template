from functools import partial

from config.errors import Refusal
from config.tests.race import RaceTestCase
from shop.models import Order, Product
from shop.services.orders import create_order
from shop.services.stars import apply_payment
from users.models import CustomUser

from .base import add_products


class ShopRaceTest(RaceTestCase):
    def setUp(self):
        add_products()
        CustomUser.objects.create_user(1, balance=1000)

    def balance(self):
        return CustomUser.objects.get().balance

    def refusals(self, results):
        return [str(r.detail.code) for r in results if isinstance(r, Refusal)]

    def test_quick_taps_buy_a_one_per_person_item_once(self):
        crown = Product.objects.get(slug="crown")
        results = self.run_together(*[partial(create_order, 1, crown, "coins")] * 8)
        self.assertEqual(self.refusals(results), ["already_owned"] * 7)
        self.assertEqual((Order.objects.count(), self.balance()), (1, 700))

    def pay(self, *charges):
        order = create_order(1, Product.objects.get(slug="coins-100"), "stars")
        return self.run_together(
            *(partial(apply_payment, order.code, 1, "XTR", 50, charge) for charge in charges)
        )

    def test_a_payment_reported_many_times_at_once_is_credited_once(self):
        results = self.pay(*["charge"] * 8)
        self.assertEqual({getattr(r, "status", r) for r in results}, {"paid"})
        self.assertEqual(self.balance(), 1100)

    def test_only_one_of_two_charges_at_once_pays_the_order(self):
        with self.assertLogs("shop.services.stars", "ERROR"):
            results = self.pay(*(f"charge-{number}" for number in range(8)))
        self.assertEqual(self.refusals(results), ["mismatch"] * 7)
        self.assertEqual(self.balance(), 1100)
