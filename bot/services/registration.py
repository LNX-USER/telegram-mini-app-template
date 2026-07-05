import logging

import aiohttp

from config import BACKEND_REGISTER_PATH, BACKEND_URL

logger = logging.getLogger(__name__)

# Process-local cache avoids repeated registration calls during one bot run.
_registered_users: set[int] = set()


def _build_url(path: str) -> str:
    return f"{BACKEND_URL}{path if path.startswith('/') else f'/{path}'}"


async def ensure_registered(
    telegram_id: int,
    username: str,
    referral_code: str | None = None,
) -> dict | None:
    """Register or update a Telegram user in the backend."""
    if telegram_id in _registered_users and not referral_code:
        logger.debug("User %d already registered in this process", telegram_id)
        return None

    payload = {
        "telegram_id": telegram_id,
        "username": username,
        "referral_code": referral_code or "",
    }

    try:
        async with aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=15)
        ) as session:
            async with session.post(_build_url(BACKEND_REGISTER_PATH), json=payload) as resp:
                data = await resp.json(content_type=None)
                if resp.status in (200, 201):
                    _registered_users.add(telegram_id)
                    logger.info(
                        "User %d registered/updated (status=%d)",
                        telegram_id,
                        resp.status,
                    )
                    return data

                logger.error(
                    "Registration failed for %d: status=%d body=%s",
                    telegram_id,
                    resp.status,
                    data,
                )
    except aiohttp.ClientError as exc:
        logger.error("Network error during registration for %d: %s", telegram_id, exc)
    except Exception:
        logger.exception("Unexpected registration error for %d", telegram_id)

    return None


def mark_registered(telegram_id: int) -> None:
    """Mark a user as registered after another successful auth flow."""
    _registered_users.add(telegram_id)


def is_cached(telegram_id: int) -> bool:
    return telegram_id in _registered_users
