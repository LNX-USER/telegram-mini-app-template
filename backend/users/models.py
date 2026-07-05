from decimal import Decimal

from django.contrib.auth.models import (
    AbstractBaseUser,
    Group,
    Permission,
    PermissionsMixin,
)
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models, transaction
from django.db.models import F

from .managers import CustomUserManager
from .utils import generate_referral_code


class CustomUser(AbstractBaseUser, PermissionsMixin):
    telegram_id = models.PositiveBigIntegerField(
        "Telegram ID",
        unique=True,
        primary_key=True,
    )
    username = models.CharField("Username", max_length=50, unique=True)
    avatar = models.URLField(
        "Avatar URL",
        default="https://i.pravatar.cc/300",
        blank=True,
    )
    telegram_access_hash = models.BigIntegerField(null=True, blank=True)
    wallet = models.CharField(
        "Wallet",
        max_length=48,
        null=True,
        blank=True,
        unique=True,
    )
    balance = models.DecimalField(
        "Balance",
        default=Decimal("0.00"),
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    referral_balance = models.DecimalField(
        "Referral balance",
        default=Decimal("0.00"),
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    referred_by = models.ForeignKey(
        "CustomUser",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="referrals",
        verbose_name="Referrer",
    )
    referral_code = models.CharField(
        "Referral code",
        max_length=20,
        default=generate_referral_code,
    )
    created_at = models.DateTimeField("Created at", auto_now_add=True, null=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    groups = models.ManyToManyField(
        Group,
        related_name="customuser_set",
        blank=True,
    )
    user_permissions = models.ManyToManyField(
        Permission,
        related_name="customuser_set",
        blank=True,
    )

    objects = CustomUserManager()

    USERNAME_FIELD = "username"
    REQUIRED_FIELDS = ["telegram_id"]

    class Meta:
        db_table = "user"
        verbose_name = "User"
        verbose_name_plural = "Users"
        indexes = [
            models.Index(fields=["-created_at", "-telegram_id"]),
        ]

    @property
    def id(self):
        return self.telegram_id

    def __str__(self):
        return self.username

    def increase_balance(self, amount):
        if amount is None:
            return
        if amount <= 0:
            raise ValueError("Amount must be positive.")
        CustomUser.objects.filter(pk=self.pk).update(balance=F("balance") + amount)

    def decrease_balance(self, amount):
        if amount is None or amount <= 0:
            raise ValueError("Amount must be positive.")

        with transaction.atomic():
            user = CustomUser.objects.select_for_update().get(pk=self.pk)

            if user.balance < amount:
                raise ValidationError("Insufficient balance.")

            user.balance -= amount
            user.save(update_fields=["balance"])

        self.refresh_from_db(fields=["balance"])
