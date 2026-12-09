import asyncio
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from openai import AsyncOpenAI, APIError, APIConnectionError, RateLimitError

env_path = Path(__file__).resolve().parent.parent / "secrets" / ".env"


# Загружаем переменные из .env в os.environ
load_dotenv(dotenv_path=env_path)

async def main() -> int:
    # 1. Вопрос из argv
    if len(sys.argv) < 2:
        print('Использование: ask.py "ваш вопрос"', file=sys.stderr)
        return 2
    question = " ".join(sys.argv[1:]).strip()
    if not question:
        print("Ошибка: пустой вопрос", file=sys.stderr)
        return 2

    # 2. Ключ
    api_key = os.getenv("API_KEY")
    folder_id = os.getenv("FOLDER_ID")
    if not api_key:
        # raise RuntimeError("API_KEY не задан. Проверьте .env или переменные окружения.")
        print('API_KEY не задан. Проверьте .env или переменные окружения.', file=sys.stderr)

    # client = AsyncOpenAI(
    #     api_key=api_key,
    #     base_url=os.getenv("BASE_URL"),
    #     project=folder_id
    # )

    # 3. Один запрос: без истории, без стриминга

    try:
        async with AsyncOpenAI(
                api_key=api_key,
                base_url=os.getenv("BASE_URL"),
                project=folder_id
            ) as client:
            
            reqs = [
                client.chat.completions.create(
                    model=f"gpt://{folder_id}/glm-5.4/latest",
                    messages=[{"role": "user", "content": question}],
                    temperature=temp,
                    max_tokens=200,
                    #top_p=
                    stream=False
                ) for temp in [0, 0.5, 1, 1.5]
            ]
            results = await asyncio.gather(*reqs)


        # response = await client.chat.completions.create(
        #     model=f"gpt://{folder_id}/glm-5.4/latest",
        #     messages=[{"role": "user", "content": question}],
        #     temperature=0,
        #     max_tokens=1024,
        #     #top_p=
        #     stream=False
        # )
    except RateLimitError as e:
        print(f"Ошибка: превышен лимит запросов: {e}", file=sys.stderr)
        return 1
    except APIConnectionError as e:
        print(f"Ошибка сети: {e}", file=sys.stderr)
        return 1
    except APIError as e:
        print(f"Ошибка API: {e}", file=sys.stderr)
        return 1

    answer = [resp.choices[0].message.content for resp in results]

    if not answer:
        print("Ошибка: пустой ответ модели", file=sys.stderr)
        return 1

    # 4. Ответ в stdout
    print(answer)
    return 0

# asyncio.run(main())
if __name__ == "__main__":
    sys.exit(asyncio.run( main()))
