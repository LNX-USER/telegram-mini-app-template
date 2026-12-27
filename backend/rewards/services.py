import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta

from django.utils import timezone

from config.errors import Refusal
from ledger.models import Entry
from ledger.services import post_entry


@dataclass(frozen=True)
class Prize:
    coins: int
    rarity: str
    weight: int


# The chance of a prize is its weight divided by the sum of all weights.
PRIZES = (
    Prize(10, "common", 60),
    Prize(25, "rare", 28),
    Prize(50, "epic", 10),
    Prize(200, "legendary", 2),
)


class AlreadyClaimed(Refusal):
    default_code = "already_claimed"


def draw() -> Prize:
    ticket = secrets.randbelow(sum(prize.weight for prize in PRIZES))
    for prize in PRIZES:
        if ticket < prize.weight:
            return prize
        ticket -= prize.weight
    raise AssertionError("unreachable")


def _key(user_id: int) -> str:
    return f"daily:{user_id}:{timezone.now():%Y-%m-%d}"


def is_available(user_id: int) -> bool:
    return not Entry.objects.filter(key=_key(user_id)).exists()


def next_opening() -> datetime:
    """The chest refills at midnight UTC."""
    tomorrow = timezone.now() + timedelta(days=1)
    return tomorrow.replace(hour=0, minute=0, second=0, microsecond=0)


def claim(user_id: int) -> tuple[Prize, Entry]:
    prize = draw()
    entry, created = post_entry(user_id, prize.coins, Entry.Kind.DAILY, _key(user_id))
    if not created:
        raise AlreadyClaimed
    return prize, entry
