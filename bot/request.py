import logging

import aiohttp

from config import WEBHOOK_SECRET


async def request_webhook(data, url):
    full_url = f"{url.rstrip('/')}/transactions/stars-webhook/"
    headers = {"Content-Type": "application/json"}
    if WEBHOOK_SECRET:
        headers["X-Webhook-Secret"] = WEBHOOK_SECRET

    logging.info("POST webhook to %s | payload: %s", full_url, data)
    try:
        timeout = aiohttp.ClientTimeout(total=10)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(full_url, json=data, headers=headers) as resp:
                body = await resp.text()
                logging.info("Webhook response status=%s body=%s", resp.status, body)
                try:
                    response_data = await resp.json(content_type=None)
                except Exception:
                    return body
                return (
                    response_data.get("text")
                    if isinstance(response_data, dict)
                    else str(response_data)
                )
    except Exception as exc:
        logging.exception("Error while calling webhook")
        return f"Webhook request failed: {exc}"
