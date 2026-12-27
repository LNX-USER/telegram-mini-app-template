from io import StringIO

from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from users.models import CustomUser


class ShopTestCase(TestCase):
    """The demo products and one buyer without coins."""

    @classmethod
    def setUpTestData(cls):
        with override_settings(EMULATOR=False):
            call_command("demo", stdout=StringIO())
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
