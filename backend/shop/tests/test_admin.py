from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from ledger.models import Entry
from ledger.services import post_entry
from shop.models import Order, Product
from users.models import CustomUser

from .base import ShopTestCase


class ShopAdminTest(ShopTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(CustomUser.objects.create_superuser(9))

    def add_rows(self, first_id):
        for pk in range(first_id, first_id + 5):
            user = CustomUser.objects.create_user(pk)
            product = Product.objects.create(slug=f"item-{pk}", kind="item", price_stars=1)
            Order.objects.create(user=user, product=product, method="stars", price=1)
            post_entry(pk, 1, Entry.Kind.DAILY, f"test:{pk}")

    def count_queries(self, page):
        with CaptureQueriesContext(connection) as queries:
            self.client.get(reverse(page))
        return len(queries)

    def test_lists_cost_the_same_with_more_rows(self):
        pages = ("admin:shop_order_changelist", "admin:ledger_entry_changelist")
        self.add_rows(100)
        before = [self.count_queries(page) for page in pages]
        self.add_rows(200)
        self.assertEqual([self.count_queries(page) for page in pages], before)

    def test_refund_action_returns_the_coins_and_explains_failures(self):
        paid, unpaid = (self.buy("coins-100", "stars").json()["order"]["code"] for _ in range(2))
        self.client.post(f"/api/dev/invoices/{paid}/")
        self.assertEqual(self.balance(), 100)

        data = {
            "action": "refund_stars",
            "_selected_action": list(Order.objects.values_list("pk", flat=True)),
        }
        page = self.client.post(reverse("admin:shop_order_changelist"), data, follow=True)
        self.assertContains(page, f"{paid}: refunded")
        self.assertContains(page, f"{unpaid}: Only paid Stars orders can be refunded.")
        self.assertEqual(self.balance(), 0)
