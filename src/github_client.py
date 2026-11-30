import asyncio
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone

import httpx

from src.params import API, RETRYABLE_STATUSES

class RateLimitError(Exception):
    """Квота исчерпана; несём с собой время ожидания."""
    def __init__(self, retry_after: float | None) -> None:
        self.retry_after = retry_after
        super().__init__(f"Превышен лимит подключений к GitHub, попробуйте через {retry_after} сек")


async def fetch_repo(client: httpx.AsyncClient, repo: str) -> dict:
    headers = {'Accept': 'application/vnd.github+json'}
    dt_now = datetime.now(timezone.utc)
    resp = await client.get(API + repo, headers=headers)
    if resp.headers.get("X-RateLimit-Remaining") == "0":
        raise RateLimitError(retry_after=None)  # следующий запрос будет отклонён
    resp.raise_for_status()
    resp_with_date = resp.json()
    resp_with_date['info_date'] = dt_now
    return resp_with_date



async def fetch_with_retry(client: httpx.AsyncClient, repo: str,
                           retries: int = 3) -> dict:
    for attempt in range(retries + 1):
        try:
            return await fetch_repo(client, repo)
        except RateLimitError as exc:
            if attempt == retries:
                raise
            wait = exc.retry_after or 60.0
        except httpx.HTTPStatusError as exc:
            if attempt == retries or exc.response.status_code not in RETRYABLE_STATUSES:
                raise
            retry_after = exc.response.headers.get("Retry-After")
            wait = float(retry_after) if retry_after else 2.0 ** attempt
        except httpx.TransportError:
            if attempt == retries:
                raise
            wait = 2.0 ** attempt

        await asyncio.sleep(wait)   # именно asyncio.sleep, не time.sleep!
    raise RuntimeError("unreachable")