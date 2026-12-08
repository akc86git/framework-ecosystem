import asyncio
import csv
import io

import aiofiles
import httpx
from fastapi import HTTPException

from src.github_client import fetch_with_retry
from src.repo_types import RepoStats
from src.utils import build_stats


async def get_repos_info(repos: list[str]) -> list[RepoStats]:
    async with httpx.AsyncClient(timeout=10.0) as client:
        # gather по REPOS -> stats -> CSV + таблица
        tasks = [fetch_with_retry(client, repo) for repo in repos]
        async with asyncio.Semaphore(5):
            results = await asyncio.gather(*tasks)

    return [build_stats(result) for result in results]


async def read_repos_from_csv(path_csv: str, sort_by: str, limit: int, offset: int) -> list[RepoStats]:
    async with aiofiles.open(path_csv, 'r', newline='', encoding='utf-8-sig') as f:
        lines = await f.readlines()

    # Пропускаем пустые строки (и строки из одних пробелов) в начале
    header_idx = None
    for i, line in enumerate(lines):
        if line.strip():
            header_idx = i
            break

    rows: list[RepoStats] = []

    if header_idx is not None:
        # Берём всё начиная с заголовков
        data_lines = lines[header_idx:]

        sort_options = sort_by.split()
        reader = csv.DictReader(io.StringIO(''.join(data_lines))) # формируем файлоподобный объект

        if (
            len(sort_options) > 2 
            or 
            (len(sort_options) == 2 and sort_options[1].lower() not in ('asc','desc')
        )):
            raise HTTPException(
                    status_code=422,
                    detail='Некорректные параметры сортировки в запросе'
                )

        sort_reader = sorted(reader, key=lambda r: r[sort_options[0]], reverse=(len(sort_options) == 2 and sort_options[1].lower() == 'desc'))
        for line_no, raw in enumerate(sort_reader, start=header_idx + offset + 2):
            # Пропускаем пустые строки внутри данных
            if not any(v and v.strip() for v in raw.values()):
                continue
            try:
                rows.append(RepoStats(**raw))
            except Exception as e:
                raise HTTPException(
                    status_code=400,
                    detail=f"Ошибка при чтении отчета repos_raw в строке {line_no}: {raw}"
                ) from e
            if len(rows) == limit:
                break    

    return rows