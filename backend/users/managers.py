from django.contrib.auth.base_user import BaseUserManager


class CustomUserManager(BaseUserManager):
    """Create users identified by Telegram ID."""

    def create_user(self, telegram_id, username=None, password=None, **extra_fields):
        if not telegram_id:
            raise ValueError("Telegram ID is required.")

        username = username or f"user_{telegram_id}"
        user = self.model(
            telegram_id=telegram_id,
            username=username,
            **extra_fields,
        )
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, telegram_id, username=None, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        return self.create_user(telegram_id, username, password, **extra_fields)
