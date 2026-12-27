from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from ledger.models import Entry
from ledger.services import post_entry
from shop.models import Order, Product
from users.models import CustomUser

from .base import ShopTestCase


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


class OpenInvoiceTest(ShopTestCase):
    def order(self, slug):
        return self.buy(slug, "stars").json()["order"]["code"]

    def test_a_one_per_person_item_has_one_open_invoice(self):
        self.assertEqual(self.order("crown"), self.order("crown"))

    def test_a_new_price_makes_a_new_invoice(self):
        old = self.order("crown")
        Product.objects.filter(slug="crown").update(price_stars=99)
        self.assertNotEqual(self.order("crown"), old)

    def test_a_coin_pack_can_be_bought_twice(self):
        self.assertNotEqual(self.order("coins-100"), self.order("coins-100"))


class RulesTest(ShopTestCase):
    def test_digital_goods_are_not_sold_for_ton(self):
        self.assertEqual(self.buy("coins-100", "ton").json()["code"], "method_not_allowed")

    def test_physical_goods_need_an_address(self):
        self.assertEqual(self.buy("tee", "ton").json()["code"], "delivery_required")

    def test_someone_elses_order_is_hidden(self):
        code = self.buy("coins-100", "stars").json()["order"]["code"]
        self.api.force_authenticate(CustomUser.objects.create_user(2))
        self.assertEqual(self.api.get(f"/api/orders/{code}/").status_code, 404)

    def test_one_person_cannot_flood_the_shop_with_orders(self):
        answers = [self.buy("coins-100", "stars") for _ in range(21)]
        self.assertEqual([answer.status_code for answer in answers], [201] * 20 + [429])
        self.assertEqual(answers[-1].json()["code"], "throttled")

    def test_wrong_products_are_refused_by_the_form_and_by_the_database(self):
        for slug, change in (
            ("coins-100", {"price_ton": 1}),
            ("coins-100", {"price_coins": 1}),
            ("coins-100", {"coins": 0}),
            ("crown", {"price_ton": 1}),
            ("crown", {"coins": 5}),
            ("tee", {"price_stars": 1}),
            ("tee", {"price_coins": 1}),
        ):
            product = Product.objects.get(slug=slug)
            for name, value in change.items():
                setattr(product, name, value)
            with self.subTest(f"{slug} {change}"):
                with self.assertRaises(ValidationError):
                    product.full_clean()
                with self.assertRaises(IntegrityError), transaction.atomic():
                    product.save()


class ProductListTest(ShopTestCase):
    def products(self, language="en"):
        return self.api.get("/api/products/", headers={"Accept-Language": language}).json()

    def test_words_follow_the_language(self):
        titles = [self.products(language)[0]["title"] for language in ("ru", "en")]
        self.assertEqual(titles, ["100 монет", "100 coins"])

    def test_the_ton_price_has_no_extra_zeros(self):
        self.assertEqual(self.products()[-1]["price_ton"], "4.5")

    def test_marks_what_the_buyer_owns(self):
        post_entry(1, 300, Entry.Kind.ADJUSTMENT, "test")
        self.buy("crown", "coins")
        self.assertEqual([p["slug"] for p in self.products() if p["owned"]], ["crown"])

    def test_the_number_of_queries_does_not_grow(self):
        for number in range(20):
            Product.objects.create(slug=f"item-{number}", kind="item", price_stars=1)
        with self.assertNumQueries(2):
            self.assertEqual(len(self.products()), 24)

    def test_physical_goods_need_a_wallet_to_pay_to(self):
        with self.settings(EMULATOR=False, TON_WALLET=""):
            self.assertNotIn("tee", [product["slug"] for product in self.products()])
