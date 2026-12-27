from django.conf import settings
from django.db import transaction

from ledger.models import Entry
from ledger.services import post_entry
from users.models import CustomUser

REFERRAL_PREFIX = "ref_"


@transaction.atomic
def sync_user(
    telegram_id: int,
    username: str = "",
    first_name: str = "",
    avatar: str = "",
    start_param: str = "",
) -> tuple[CustomUser, bool]:
    """Create the user, or refresh what Telegram knows about them."""
    profile = {
        "username": username[:64],
        "first_name": first_name[:128],
    }
    if avatar and len(avatar) <= 500:
        profile["avatar"] = avatar

    user, created = CustomUser.objects.get_or_create(
        telegram_id=telegram_id,
        # Only a new user can be invited, so nobody can switch inviters later.
        defaults=profile | {"referred_by": find_inviter(telegram_id, start_param)},
    )
    if created and user.referred_by_id and settings.REFERRAL_BONUS:
        post_entry(
            user.referred_by_id,
            settings.REFERRAL_BONUS,
            Entry.Kind.REFERRAL,
            f"referral:{telegram_id}",
        )

    changed = [name for name, value in profile.items() if getattr(user, name) != value]
    if changed:
        for name in changed:
            setattr(user, name, profile[name])
        user.save(update_fields=changed)
    return user, created


def find_inviter(telegram_id: int, start_param: str) -> CustomUser | None:
    if not start_param.startswith(REFERRAL_PREFIX):
        return None
    code = start_param.removeprefix(REFERRAL_PREFIX)
    return CustomUser.objects.filter(referral_code=code).exclude(pk=telegram_id).first()
