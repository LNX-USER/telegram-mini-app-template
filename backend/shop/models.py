import secrets

from django.conf import settings
from django.db import models
from django.db.models import Q


class Product(models.Model):
    class Kind(models.TextChoices):
        COINS = "coins", "Coins (digital)"
        ITEM = "item", "Item in the app (digital)"
        PHYSICAL = "physical", "Physical goods"

    slug = models.SlugField(unique=True)
    kind = models.CharField(max_length=16, choices=Kind)
    title_en = models.CharField(max_length=32)
    title_ru = models.CharField(max_length=32)
    text_en = models.CharField(max_length=255)
    text_ru = models.CharField(max_length=255)
    image = models.CharField(max_length=500, help_text="A path like /products/tee.webp or a URL.")
    coins = models.PositiveIntegerField(default=0, help_text="How many coins the buyer gets.")
    price_stars = models.PositiveIntegerField(null=True, blank=True)
    price_coins = models.PositiveIntegerField(null=True, blank=True)
    price_ton = models.DecimalField(max_digits=18, decimal_places=9, null=True, blank=True)
    once = models.BooleanField(default=False, help_text="One per person.")
    position = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["position", "id"]
        constraints = [
            # Telegram allows only Stars for digital goods, and a bot can be
            # banned for anything else: https://core.telegram.org/bots/payments-stars
            models.CheckConstraint(
                name="ton_is_for_physical_goods",
                condition=Q(kind="physical", price_stars=None, price_coins=None)
                | (~Q(kind="physical") & Q(price_ton=None)),
                violation_error_message="Physical goods are sold for TON, digital goods "
                "for Stars or coins.",
            ),
            models.CheckConstraint(
                name="only_coin_packs_give_coins",
                condition=Q(kind="coins", coins__gt=0) | (~Q(kind="coins") & Q(coins=0)),
                violation_error_message="Fill in the number of coins for coin packs only.",
            ),
            models.CheckConstraint(
                name="coins_are_not_sold_for_coins",
                condition=~Q(kind="coins") | Q(price_coins=None),
                violation_error_message="Coins are not sold for coins.",
            ),
        ]

    def __str__(self):
        return self.title_en

    def words(self, language: str) -> tuple[str, str]:
        """The title and the text."""
        if language == "ru":
            return self.title_ru, self.text_ru
        return self.title_en, self.text_en


def order_code() -> str:
    return secrets.token_hex(8)


class Order(models.Model):
    class Method(models.TextChoices):
        STARS = "stars"
        COINS = "coins"
        TON = "ton"

    class Status(models.TextChoices):
        PENDING = "pending"
        PAID = "paid"
        REFUNDING = "refunding"
        REFUNDED = "refunded"

    # Goes out as the Stars invoice payload and as the comment of a TON transfer.
    code = models.CharField(max_length=32, unique=True, default=order_code, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="orders"
    )
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="orders")
    method = models.CharField(max_length=8, choices=Method)
    status = models.CharField(max_length=16, choices=Status, default=Status.PENDING)
    # What was agreed at checkout, so a later price change does not touch the order.
    price = models.PositiveBigIntegerField(help_text="Stars, coins or nanotons, by method.")
    coins = models.PositiveIntegerField(default=0)
    delivery = models.CharField(max_length=500, blank=True, help_text="Address and contact.")
    # Telegram charge id or TON transaction hash.
    external_id = models.CharField(max_length=255, unique=True, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-id"]
        indexes = [models.Index(fields=["method", "status"])]

    def __str__(self):
        return f"{self.code} {self.product}"
