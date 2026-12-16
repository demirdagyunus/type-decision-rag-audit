"""Exponential backoff for transient API failures.

429 and 529 honour the Retry-After header; 5xx and transport errors use a capped
exponential delay. Every attempt is counted so the call log can record it.
"""

import asyncio
import random
from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import httpx

RETRYABLE_STATUS = frozenset({408, 409, 425, 429, 500, 502, 503, 504, 529})
MAX_BACKOFF_S = 60.0


def retry_after_seconds(response: httpx.Response) -> float | None:
    header = response.headers.get("retry-after")
    if not header:
        return None
    try:
        return float(header)
    except ValueError:
        pass
    try:
        when = parsedate_to_datetime(header)
    except (TypeError, ValueError):
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    return max(0.0, (when - datetime.now(timezone.utc)).total_seconds())


def backoff_delay(attempt: int, retry_after: float | None) -> float:
    if retry_after is not None:
        return min(retry_after, MAX_BACKOFF_S)
    base = min(2.0 ** attempt, MAX_BACKOFF_S)
    return base * (0.5 + random.random() / 2)


async def with_retries(
    send: Callable[[], Awaitable[httpx.Response]],
    max_retries: int,
) -> tuple[httpx.Response | None, int, str, str]:
    """Returns (response, retries, error_type, error_message).

    `retries` counts failed attempts before the final outcome. A transport error that
    exhausts the budget returns response=None.
    """
    attempt = 0
    while True:
        try:
            response = await send()
        except httpx.TimeoutException as exc:
            error_type, message = "timeout", str(exc)
            response = None
        except httpx.TransportError as exc:
            error_type, message = "transport", str(exc)
            response = None
        else:
            if response.status_code not in RETRYABLE_STATUS:
                return response, attempt, "", ""
            error_type, message = f"http_{response.status_code}", response.text[:500]

        if attempt >= max_retries:
            return response, attempt, error_type, message

        delay = backoff_delay(attempt, retry_after_seconds(response) if response else None)
        await asyncio.sleep(delay)
        attempt += 1
