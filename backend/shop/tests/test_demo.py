from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from shop.models import Product


class DemoTest(TestCase):
    def demo(self):
        call_command("demo", stdout=StringIO())
        return list(Product.objects.values())

    def test_a_second_run_leaves_the_products_as_they_are(self):
        self.assertTrue(self.demo())
        Product.objects.update(title_en="Mine", is_active=False)
        changed = list(Product.objects.values())
        self.assertEqual(self.demo(), changed)
