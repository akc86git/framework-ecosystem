import pandas as pd
import csv

# для печати таблицы в терминал
from rich.console import Console
from rich.table import Table

from src.repo_types import RepoStats


def build_stats(payload: dict) -> RepoStats:
    return RepoStats(
        info_date=payload['info_date'], 
        full_name=payload['full_name'], 
        created_at=payload['created_at'], 
        pushed_at=payload['pushed_at'], 
        stars=payload['stargazers_count'], 
        forks=payload['forks'], 
        open_issues_count=payload['open_issues']
    )

def print_to_console(list_repo: list[RepoStats] | pd.DataFrame) -> None:
    # печать таблицы в консоль
    console = Console()
    table = Table(title="Репозитории", show_lines=True)

    for h in list_repo[0].__dict__.keys():                     # <- одна строка на все столбцы
        table.add_column(h)

    for r in list_repo:
        table.add_row(*(str(v) for v in r.__dict__.values()))

    console.print(table) 


def write_to_readme(stats: list[RepoStats]) -> None:
    comment = f"""Результат анализа на дату {stats[0].info_date.strftime("%Y-%m-%d %H:%M:%S")}:
            Наиболее высокий рост показывает репозиторий {stats[0].full_name}:
            Среднее количество звёзд за месяц: {stats[0].stars_per_month}
            Доля открытых проблем к звездам: {stats[0].open_issues_to_stars}"""
    comment += '\n\n'
    with open("README.md", "a", encoding="utf-8") as f:
        f.write(comment) 


def write_to_csv(stats: list[RepoStats]) -> None:
    fieldnames = list(stats[0].__dict__.keys())

    with open('data\\repos_raw.csv', 'r', newline='', encoding='utf-8-sig') as f:
        has_rows = any(any(c.strip() for c in r) for r in csv.reader(f))

    with open('data\\repos_raw.csv', 'a+', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not has_rows:
            writer.writeheader()
        writer.writerows(st.model_dump() for st in stats) 