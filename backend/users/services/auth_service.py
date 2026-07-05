import hashlib
import hmac
import json
import logging
import time
import urllib.parse

from django.conf import settings
from django.db import IntegrityError
from rest_framework_simplejwt.tokens import RefreshToken

from users.models import CustomUser

logger = logging.getLogger(__name__)


def validate_telegram_init_data(init_data: str, bot_token: str | None = None):
    """Verify Telegram Mini App initData signature."""
    bot_token = bot_token or settings.TELEGRAM_BOT_TOKEN

    try:
        values = dict(urllib.parse.parse_qsl(init_data))
        received_hash = values.pop("hash", "")

        if not bot_token:
            if settings.DEBUG and settings.TELEGRAM_AUTH_ALLOW_INSECURE_DEV:
                return json.loads(values["user"]) if "user" in values else None
            logger.warning("TELEGRAM_BOT_TOKEN is required for initData validation")
            return None

        data_check_string = "\n".join(
            f"{key}={value}" for key, value in sorted(values.items())
        )
        secret_key = hmac.new(
            b"WebAppData",
            bot_token.encode(),
            hashlib.sha256,
        ).digest()
        expected_hash = hmac.new(
            secret_key,
            data_check_string.encode(),
            hashlib.sha256,
        ).hexdigest()

        if not hmac.compare_digest(expected_hash, received_hash):
            return None

        if not settings.DEBUG:
            auth_date = int(values.get("auth_date", 0))
            if abs(time.time() - auth_date) > settings.TELEGRAM_AUTH_MAX_AGE_SECONDS:
                logger.warning("Telegram initData expired: auth_date=%s", auth_date)
                return None

        return json.loads(values["user"]) if "user" in values else None

    except Exception as exc:
        logger.warning("Telegram initData validation error: %s", exc)
        return None


def authenticate_telegram_user(init_data: str) -> dict | None:
    user_data = validate_telegram_init_data(init_data)
    if not user_data:
        return None

    telegram_id = user_data["id"]
    username = user_data.get("username") or f"user_{telegram_id}"
    avatar_url = user_data.get("photo_url")

    defaults = {"username": username}
    if avatar_url:
        defaults["avatar"] = avatar_url

    try:
        user, created = CustomUser.objects.get_or_create(
            telegram_id=telegram_id,
            defaults=defaults,
        )
    except IntegrityError:
        user, created = CustomUser.objects.get_or_create(
            telegram_id=telegram_id,
            defaults={"username": f"user_{telegram_id}"},
        )

    if created:
        logger.info("New user via Telegram: %s (%s)", username, telegram_id)
    else:
        _update_avatar_if_changed(user, avatar_url)
        _update_username_if_changed(user, username)

    refresh = RefreshToken.for_user(user)

    return {
        "access_token": str(refresh.access_token),
        "refresh_token": str(refresh),
        "user": {
            "telegram_id": user.telegram_id,
            "username": user.username,
            "avatar": user.avatar,
            "balance": str(user.balance),
            "wallet": user.wallet,
            "referral_code": user.referral_code,
        },
    }


def _update_username_if_changed(user: CustomUser, username: str | None):
    if not username or user.username == username:
        return
    try:
        user.username = username
        user.save(update_fields=["username"])
    except IntegrityError:
        logger.warning(
            "Username '%s' already taken, keeping old for user %s",
            username,
            user.telegram_id,
        )
    except Exception:
        logger.exception(
            "Unexpected error updating username for user %s",
            user.telegram_id,
        )


def _update_avatar_if_changed(user: CustomUser, avatar_url: str | None):
    if not avatar_url or user.avatar == avatar_url:
        return
    try:
        user.avatar = avatar_url
        user.save(update_fields=["avatar"])
    except IntegrityError:
        logger.warning("Failed to update avatar for user %s", user.telegram_id)
    except Exception:
        logger.exception("Unexpected error updating avatar for user %s", user.telegram_id)
