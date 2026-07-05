import logging

import aiohttp

from config import BACKEND_URL, BACKEND_WEBHOOK_PATH, WEBHOOK_SECRET

logger = logging.getLogger(__name__)


def _headers() -> dict[str, str]:
    headers = {"Content-Type": "application/json"}
    if WEBHOOK_SECRET:
        headers["X-Webhook-Secret"] = WEBHOOK_SECRET
    return headers


def _build_url(path: str) -> str:
    return f"{BACKEND_URL}{path if path.startswith('/') else f'/{path}'}"


async def _post(data: dict, timeout: int = 10) -> str:
    url = _build_url(BACKEND_WEBHOOK_PATH)
    logger.info("POST webhook to %s | payload: %s", url, data)
    try:
        async with aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=timeout)
        ) as session:
            async with session.post(url, json=data, headers=_headers()) as resp:
                body = await resp.text()
                logger.info("Webhook response status=%s body=%s", resp.status, body)
                try:
                    data = await resp.json(content_type=None)
                except Exception:
                    return body
                return data.get("text") if isinstance(data, dict) else str(data)
    except Exception as exc:
        logger.exception("Webhook call failed")
        return f"Webhook request failed: {exc}"


async def send_payment_webhook(data: dict) -> str:
    """Forward a generic Stars invoice payment to the backend."""
    return await _post(data, timeout=10)


async def send_deposit_webhook(data: dict) -> str:
    """Forward a Stars deposit payment to the backend."""
    return await _post(data, timeout=15)
