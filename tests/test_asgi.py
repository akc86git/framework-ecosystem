import httpx

from fastapiservice import app

# Покрыть: 200 для валидных данных, 404 для неизвестного репозитория, 422 для кривых query-параметров, POST /refresh (с заглушкой HTTP — снова MockTransport).

async def test_repo_success():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://test') as client:
        resp = await client.get('/repos/langchain-ai/langgraph')
    assert resp.status_code == 200


async def test_repo_not_found():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://test') as client:
        resp = await client.get('/repos/no-such/repo')
    assert resp.status_code == 404


async def test_invalid_query_params():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://test') as client:
        resp = await client.get('/repos', params={'sort_by': 'pushed_at ascdesc'})
    assert resp.status_code == 422



async def test_refresh_repos_info():
    pass