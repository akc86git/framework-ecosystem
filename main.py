import asyncio
import csv
from dataclasses import asdict

import httpx

# для печати таблицы в терминал
from rich.console import Console
from rich.table import Table

from src.params import REPOS
from src.types import RepoStats
from src.github_client import fetch_with_retry


def build_stats(payload: dict) -> RepoStats:
    return RepoStats(
        payload['info_date'], 
        payload['full_name'], 
        payload['created_at'], 
        payload['pushed_at'], 
        payload['stargazers_count'], 
        payload['forks'], 
        payload['open_issues']
    )


async def main() -> None:
    async with httpx.AsyncClient(timeout=10.0) as client:
        # gather по REPOS -> stats -> CSV + таблица
        tasks = [fetch_with_retry(client, repo) for repo in REPOS]
        async with asyncio.Semaphore(5) as semaphore:
            results = await asyncio.gather(*tasks)

    stats = [build_stats(result) for result in results]
    fieldnames = list(stats[0].__dict__.keys())

    with open('repos_raw.csv', 'r', newline='', encoding='utf-8-sig') as f:
        has_rows = any(any(c.strip() for c in r) for r in csv.reader(f))

    with open('repos_raw.csv', 'a+', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not has_rows:
            writer.writeheader()
        writer.writerows(asdict(st) for st in stats)   

    sorted_stats = sorted(stats, key=lambda x: x.stars_per_month, reverse=True)       

    # печать таблицы в консоль
    console = Console()
    table = Table(title="Репозитории", show_lines=True)

    for h in sorted_stats[0].__dict__.keys():                     # <- одна строка на все столбцы
        table.add_column(h)

    for r in sorted_stats:
        table.add_row(*(str(v) for v in r.__dict__.values()))

    console.print(table) 

    # печать аналитического вывода в файл
    comment = f"""Результат анализа на дату {sorted_stats[0].info_date.strftime("%Y-%m-%d %H:%M:%S")}:
            Наиболее высокий рост показывает репозиторий {sorted_stats[0].full_name}:
            Среднее количество звёзд за месяц: {sorted_stats[0].stars_per_month}
            Доля открытых проблем к звездам: {sorted_stats[0].open_issues_to_stars}"""
    comment += '\n\n'
    with open("README.md", "a", encoding="utf-8") as f:
        f.write(comment) 


if __name__ == "__main__":
    asyncio.run(main())