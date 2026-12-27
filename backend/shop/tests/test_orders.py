from io import StringIO

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APIClient

from ledger.models import Entry
from ledger.services import post_entry
from shop.models import Order, Product
from users.models import CustomUser


class ShopTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("demo", verbosity=0, stdout=StringIO())
        cls.user = CustomUser.objects.create_user(1)

    def setUp(self):
        self.api = APIClient()
        self.api.force_authenticate(self.user)

    def buy(self, slug, method, **extra):
        return self.api.post(
            "/api/orders/", {"product": slug, "method": method, **extra}, format="json"
        )

    def balance(self):
        return CustomUser.objects.get(pk=1).balance


class CoinsTest(ShopTestCase):
    def test_buys_an_item_for_coins(self):
        post_entry(1, 500, Entry.Kind.ADJUSTMENT, "test")
        response = self.buy("crown", "coins")
        self.assertEqual(response.json()["order"]["status"], "paid")
        self.assertEqual(self.balance(), 200)

    def test_refuses_when_coins_run_short(self):
        response = self.buy("crown", "coins")
        self.assertEqual((response.status_code, response.json()["code"]), (409, "not_enough_coins"))
        self.assertFalse(Order.objects.exists())

    def test_sells_a_one_per_person_item_once(self):
        post_entry(1, 1000, Entry.Kind.ADJUSTMENT, "test")
        self.buy("crown", "coins")
        self.assertEqual(self.buy("crown", "coins").json()["code"], "already_owned")
        self.assertEqual(self.balance(), 700)


class RulesTest(ShopTestCase):
    def test_digital_goods_are_not_sold_for_ton(self):
        self.assertEqual(self.buy("coins-100", "ton").json()["code"], "method_not_allowed")

    def test_admin_cannot_set_a_ton_price_on_digital_goods(self):
        product = Product.objects.get(slug="coins-100")
        product.price_ton = 1
        with self.assertRaises(ValidationError):
            product.full_clean()

    def test_physical_goods_need_an_address(self):
        self.assertEqual(self.buy("tee", "ton").json()["code"], "delivery_required")

    def test_someone_elses_order_is_hidden(self):
        code = self.buy("coins-100", "stars").json()["order"]["code"]
        self.api.force_authenticate(CustomUser.objects.create_user(2))
        self.assertEqual(self.api.get(f"/api/orders/{code}/").status_code, 404)

    def test_titles_follow_the_language(self):
        titles = [
            self.api.get("/api/products/", headers={"Accept-Language": language}).json()[0]["title"]
            for language in ("ru", "en")
        ]
        self.assertEqual(titles, ["100 монет", "100 coins"])
