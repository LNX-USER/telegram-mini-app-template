from decimal import Decimal

from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

from shop.models import Product
from users.models import CustomUser


def add_products():
    """One of each kind, and a second coin pack."""
    products = (
        {
            "slug": "coins-100",
            "kind": "coins",
            "title_en": "100 coins",
            "title_ru": "100 монет",
            "coins": 100,
            "price_stars": 50,
        },
        {"slug": "coins-600", "kind": "coins", "coins": 600, "price_stars": 250},
        {"slug": "crown", "kind": "item", "price_coins": 300, "price_stars": 150, "once": True},
        {"slug": "tee", "kind": "physical", "price_ton": Decimal("4.5")},
    )
    for position, fields in enumerate(products):
        Product.objects.create(position=position, **fields)


class ShopTestCase(TestCase):
    """The products above and one buyer without coins."""

    @classmethod
    def setUpTestData(cls):
        add_products()
        cls.user = CustomUser.objects.create_user(1)

    def setUp(self):
        cache.clear()
        self.api = APIClient()
        self.api.force_authenticate(self.user)

    def buy(self, slug, method, **extra):
        return self.api.post(
            "/api/orders/", {"product": slug, "method": method, **extra}, format="json"
        )

    def balance(self):
        return CustomUser.objects.get(pk=1).balance
