import pytest
import asyncio
from collections import deque

import httpx

from src.github_client import RateLimitError, fetch_repo, fetch_with_retry

from src.params import RETRYABLE_STATUSES

REPO_JSON = {"full_name": "langchain-ai/langgraph", "stargazers_count": 17_000,
             "open_issues_count": 312}


def make_transport(*responses):
    """Fake-сервер: отдаёт ответы по очереди, последний повторяет бесконечно.

    Исключения (например httpx.ConnectError) тоже можно поднимать —
    MockTransport пробрасывает их наружу как реальные сетевые ошибки.
    """
    queue = deque(responses)
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        item = queue.popleft() if len(queue) > 1 else queue[0]
        if isinstance(item, httpx.TransportError):
            raise item
        return item

    return httpx.MockTransport(handler), calls


def ok() -> httpx.Response:
    return httpx.Response(200, json=REPO_JSON)


def limited() -> httpx.Response:
    return httpx.Response(200, json=REPO_JSON,
                          headers={"X-RateLimit-Remaining": "0"})


@pytest.fixture
def no_wait(monkeypatch):
    """Заглушка сна: ждём 0 секунд, но запоминаем каждую паузу."""
    waits: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        waits.append(seconds)

    monkeypatch.setattr(asyncio, "sleep", fake_sleep)
    return waits


###################### Тесты fetch_repo — контракт одной попытки ######################
async def test_fetch_repo_returns_json_and_sends_proper_request():
    transport, calls = make_transport(ok())
    async with httpx.AsyncClient(transport=transport) as client:
        data = await fetch_repo(client, "langchain-ai/langgraph")

    assert data["full_name"] == "langchain-ai/langgraph"
    assert len(calls) == 1
    req = calls[0]
    assert req.url == "https://api.github.com/repos/langchain-ai/langgraph"
    assert req.headers["Accept"] == "application/vnd.github+json"


async def test_fetch_repo_raises_rate_limit_after_response():
    transport, calls = make_transport(limited())
    async with httpx.AsyncClient(transport=transport) as client:
        with pytest.raises(RateLimitError):
            await fetch_repo(client, "langchain-ai/langgraph")
    assert len(calls) == 1  # одна попытка - никаких повторов внутри fetch_repo


async def test_fetch_repo_404_propagates():
    transport, _ = make_transport(httpx.Response(404, json={"message": "Not Found"}))
    async with httpx.AsyncClient(transport=transport) as client:
        with pytest.raises(httpx.HTTPStatusError) as exc_info:
            await fetch_repo(client, "no-such/repo")
    assert exc_info.value.response.status_code == 404


###################### Тесты fetch_with_retry — политика повторов ######################    
async def test_retry_500_then_ok(no_wait):
    transport, calls = make_transport(httpx.Response(500), ok())
    async with httpx.AsyncClient(transport=transport) as client:
        data = await fetch_with_retry(client, "langchain-ai/langgraph")

    assert data["stargazers_count"] > 0
    assert len(calls) == 2        # одна повторная попытка
    assert no_wait == [1.0]       # экспоненциальный backoff: 2**0


async def test_retry_after_header_wins_over_backoff(no_wait):
    transport, calls = make_transport(
        httpx.Response(503, headers={"Retry-After": "17"}), ok())
    async with httpx.AsyncClient(transport=transport) as client:
        await fetch_with_retry(client, "langchain-ai/langgraph")

    assert len(calls) == 2
    assert no_wait == [17.0]      # сервер знает лучше, чем наша формула


async def test_404_is_never_retried(no_wait):
    transport, calls = make_transport(httpx.Response(404))
    async with httpx.AsyncClient(transport=transport) as client:
        with pytest.raises(httpx.HTTPStatusError):
            await fetch_with_retry(client, "no-such/repo")

    assert len(calls) == 1        # навсегда-падающее не ретраим
    assert no_wait == []          # и на него не тратим ни секунды сна


async def test_retries_exhausted(no_wait):
    transport, calls = make_transport(httpx.Response(500))
    async with httpx.AsyncClient(transport=transport) as client:
        with pytest.raises(httpx.HTTPStatusError):
            await fetch_with_retry(client, "langchain-ai/langgraph", retries=2)

    assert len(calls) == 3        # 1 исходная + 2 повтора
    assert no_wait == [1.0, 2.0]  # 2**0, 2**1


async def test_rate_limit_falls_back_to_60_seconds(no_wait):
    transport, calls = make_transport(limited(), ok())
    async with httpx.AsyncClient(transport=transport) as client:
        data = await fetch_with_retry(client, "langchain-ai/langgraph")

    assert data["full_name"] == "langchain-ai/langgraph"
    assert no_wait == [60.0]      # fallback из RateLimitError(retry_after=None)


async def test_transport_error_then_ok(no_wait):
    transport, calls = make_transport(httpx.TransportError("boom"), ok())
    async with httpx.AsyncClient(transport=transport) as client:
        data = await fetch_with_retry(client, "langchain-ai/langgraph")

    assert len(calls) == 2
    assert no_wait == [1.0]


@pytest.mark.parametrize("status", RETRYABLE_STATUSES)
async def test_retryable_statuses(no_wait, status):
    transport, calls = make_transport(httpx.Response(status), ok())
    async with httpx.AsyncClient(transport=transport) as client:
        await fetch_with_retry(client, "langchain-ai/langgraph")
    assert len(calls) == 2