from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query
from fastapi import Path as fastapi_Path

from src.async_utils import get_repos_info, read_repos_from_csv
from src.params import REPOS
from src.repo_types import RepoStats
from src.utils import write_to_csv, write_to_readme

BASE_DIR = Path(__file__).resolve().parent   # корень проекта
DATA_PATH = BASE_DIR / "data" / "repos_raw.csv"


app = FastAPI()


##### Эндпоинты #####
@app.get("/repos")
async def get_repos(
    sort_by: str = Query(default='info_date desc', description='Строка вида (<поле> <asc|desc>[, <поле> <asc|desc>]) - через запятую перечисляются поля с порядком сортировки'),
    limit: int = Query(default=20, ge=1, description='Кол-во выводимых записей'),
    offset: Annotated[int, Query(ge=0, description='Смещение относительно начала списка')] = 0,    
) -> dict:

    rows = await read_repos_from_csv(DATA_PATH, sort_by, limit, offset)
            
    return {'content': rows} 


@app.get("/repos/{owner}/{repo}")
async def get_one_repo(
    owner: str = fastapi_Path(..., description="Владелец репозитория"),
    repo: str = fastapi_Path(..., description="Наименование репозитория")
    ) -> dict:

    all_repos = await get_repos(sort_by='info_date')
    needed_repo = [r for r in all_repos['content'] if r.full_name == f'{owner}/{repo}']

    try:
        raw = needed_repo.pop()

    except IndexError:
        raise HTTPException(
            status_code=404,
            detail=f"Репозиторий {owner}/{repo} не найден"
        )
   
    return {'content': raw} 


@app.post("/refresh")
async def refresh_stats() -> None:
    stats = await get_repos_info(REPOS)
        
    # печать таблицы в CSV
    write_to_csv(stats)  

    sorted_stats = sorted(stats, key=lambda x: x.stars_per_month, reverse=True)       

    # печать аналитического вывода в файл
    write_to_readme(sorted_stats)