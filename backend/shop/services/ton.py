"""Payments in TON for physical goods.

The app sends a transfer with the order code as its comment. The server never
trusts the app that it was sent: it looks for the transfer on the chain.
"""

import base64
import logging

import httpx
from django.conf import settings
from django.core.cache import cache

from config.errors import TryLater
from shop.models import Order

from .orders import mark_paid

logger = logging.getLogger(__name__)

HOSTS = {"mainnet": "https://toncenter.com", "testnet": "https://testnet.toncenter.com"}
# Transfers come from the network in order, a small overlap covers clock drift.
OVERLAP_SECONDS = 600
# The app asks about its order often, the free API of the chain allows little.
CHECK_EVERY_SECONDS = 5
PAGE = 1000
MAX_PAGES = 20


class ChainUnavailable(TryLater):
    pass


def comment_payload(text: str) -> str:
    """A transfer comment as TON Connect wants it: one cell, in a bag of cells, in base64."""
    data = b"\0\0\0\0" + text.encode()
    if len(data) > 127:
        raise ValueError("A comment must fit in one cell.")
    cell = bytes([0, len(data) * 2]) + data
    # magic, one byte sizes, 1 cell, 1 root, 0 absent, total size, root index
    header = bytes.fromhex("b5ee9c72") + bytes([1, 1, 1, 1, 0, len(cell), 0])
    return base64.b64encode(header + cell).decode()


def comment_of(message: dict) -> str:
    content = message.get("message_content") or {}
    return ((content.get("decoded") or {}).get("comment") or "").strip()


def fetch_transfers(since: int) -> list[dict]:
    """Incoming transfers to our wallet since the given time."""
    headers = {"X-API-Key": settings.TONCENTER_API_KEY} if settings.TONCENTER_API_KEY else {}
    params = {
        "destination": settings.TON_WALLET,
        "direction": "in",
        "exclude_externals": "true",
        "start_utime": since,
        "limit": PAGE,
        "sort": "desc",
    }
    messages: list[dict] = []
    try:
        for page in range(MAX_PAGES):
            response = httpx.get(
                f"{HOSTS[settings.TON_NETWORK]}/api/v3/messages",
                params=params | {"offset": page * PAGE},
                headers=headers,
                timeout=10,
            )
            response.raise_for_status()
            rows = response.json()["messages"]
            messages += rows
            if len(rows) < PAGE:
                break
    except (httpx.HTTPError, KeyError, ValueError) as error:
        logger.warning("TON check failed: %s", type(error).__name__)
        raise ChainUnavailable from error
    return messages


def refresh(order: Order) -> Order:
    """The order after a look at the chain, if there is a reason to look."""
    waiting = order.method == Order.Method.TON and order.status == Order.Status.PENDING
    if (
        waiting
        and settings.TON_WALLET
        and cache.add(f"ton-check:{order.code}", True, CHECK_EVERY_SECONDS)
    ):
        settle_orders([order])
        order.refresh_from_db()
    return order


def transfer_for(order: Order) -> dict[str, str]:
    """What TON Connect needs to send the payment."""
    return {
        "address": settings.TON_WALLET,
        "network": settings.TON_NETWORK,
        "amount": str(order.price),
        "payload": comment_payload(order.code),
    }


def settle_orders(orders: list[Order]) -> int:
    """Mark the orders whose transfer has arrived. Returns how many."""
    if not orders:
        return 0
    waiting = {order.code: order for order in orders}
    since = int(min(order.created_at for order in orders).timestamp()) - OVERLAP_SECONDS
    settled = 0
    for message in fetch_transfers(since):
        comment = comment_of(message)
        order = waiting.get(comment)
        # A transfer is final only when our wallet has a transaction for it.
        if order is None or message.get("bounced") or not message.get("in_msg_tx_hash"):
            continue
        if int(message.get("value") or 0) < order.price:
            logger.warning("Order %s: the transfer is smaller than the price", order.code)
            continue
        del waiting[comment]
        mark_paid(order.code, message["in_msg_tx_hash"])
        settled += 1
    return settled
