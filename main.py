import asyncio

from src.params import REPOS

from src.utils import print_to_console, write_to_readme, write_to_csv
from src.async_utils import get_repos_info


async def main() -> None:

    stats = await get_repos_info(REPOS)
    
    # печать таблицы в CSV
    write_to_csv(stats) 

    sorted_stats = sorted(stats, key=lambda x: x.stars_per_month, reverse=True)       

    # печать таблицы в консоль
    print_to_console(sorted_stats)

    # печать аналитического вывода в файл
    write_to_readme(sorted_stats)


if __name__ == "__main__":
    asyncio.run(main())