from decimal import Decimal

from django.conf import settings
from django.core.management.base import BaseCommand

from shop.models import Product
from users.models import CustomUser

PRODUCTS = [
    {
        "slug": "coins-100",
        "kind": "coins",
        "title_en": "100 coins",
        "title_ru": "100 монет",
        "text_en": "A handful to get going",
        "text_ru": "Горсть для начала",
        "coins": 100,
        "price_stars": 50,
    },
    {
        "slug": "coins-600",
        "kind": "coins",
        "title_en": "600 coins",
        "title_ru": "600 монет",
        "text_en": "A full bag, 100 coins on us",
        "text_ru": "Полный мешок, 100 монет в подарок",
        "coins": 600,
        "price_stars": 250,
    },
    {
        "slug": "crown",
        "kind": "item",
        "title_en": "Crown",
        "title_ru": "Корона",
        "text_en": "Sits on your profile picture for good",
        "text_ru": "Останется на твоём фото навсегда",
        "price_coins": 300,
        "price_stars": 150,
        "once": True,
    },
    {
        "slug": "tee",
        "kind": "physical",
        "title_en": "T-shirt",
        "title_ru": "Футболка",
        "text_en": "Heavy cotton, sent by post",
        "text_ru": "Плотный хлопок, отправим почтой",
        "price_ton": Decimal("4.5"),
    },
]


class Command(BaseCommand):
    help = "Adds the demo products. Products you have changed stay as they are."

    def handle(self, **options):
        self.add_products()
        if settings.EMULATOR:
            self.add_admin()

    def add_products(self):
        for position, fields in enumerate(PRODUCTS):
            product = Product(**fields, position=position, image=f"/products/{fields['slug']}.webp")
            if Product.objects.filter(slug=product.slug).exists():
                continue
            product.full_clean()
            product.save()
            self.stdout.write(f"Added {product}")

    def add_admin(self):
        """The first user of the emulator can open the admin too. Never exists on a server."""
        if CustomUser.objects.filter(is_superuser=True).exists():
            return
        admin, _ = CustomUser.objects.get_or_create(pk=1)
        admin.is_staff = admin.is_superuser = True
        admin.set_password("admin")
        admin.save(update_fields=["is_staff", "is_superuser", "password"])
        self.stdout.write("Added an administrator, ID 1, password admin")
