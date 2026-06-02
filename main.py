"""Точки входу ReorderRadar (запускай як модулі):

    python -m app.bot.main                 # бот (long polling, dev)
    uvicorn app.api.main:app               # FastAPI (health, webhook, REST)
    python -m app.scheduler.runner         # планувальник розсилок
    python -m scripts.inspect_tenant demo  # перевірка читання з Google Sheets

Див. README.md.
"""

if __name__ == "__main__":
    print(__doc__)
