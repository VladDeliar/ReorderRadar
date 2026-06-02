"""APScheduler-раннер: ранкова розсилка о 09:00 і вечірнє summary о 18:00 у TZ кожного tenant.

Запуск як сервіс:        python -m app.scheduler.runner
Форсований прогін зараз: python -m app.scheduler.runner --run-now   (для перевірки без чекання)
"""

from __future__ import annotations

import asyncio
import logging
import sys
from zoneinfo import ZoneInfo

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from app.bot.main import build_bot
from app.container import Container
from app.core.config import get_settings
from app.scheduler.jobs import (
    evening_summary,
    morning_dispatch,
    run_all_evening,
    run_all_morning,
)

logger = logging.getLogger(__name__)

MORNING_HOUR = 9
EVENING_HOUR = 18


def build_scheduler(bot, container: Container) -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler()
    for tenant in container.registry.all():
        tz = ZoneInfo(tenant.timezone)
        scheduler.add_job(
            morning_dispatch,
            CronTrigger(hour=MORNING_HOUR, minute=0, timezone=tz),
            args=[bot, container, tenant],
            id=f"morning-{tenant.tenant_id}",
            replace_existing=True,
        )
        scheduler.add_job(
            evening_summary,
            CronTrigger(hour=EVENING_HOUR, minute=0, timezone=tz),
            args=[bot, container, tenant],
            id=f"evening-{tenant.tenant_id}",
            replace_existing=True,
        )
    return scheduler


async def run_service() -> None:
    settings = get_settings()
    container = Container(settings)
    bot = build_bot(settings.bot_token)
    scheduler = build_scheduler(bot, container)
    scheduler.start()
    logger.info("Scheduler запущено. Очікую розкладу…")
    try:
        await asyncio.Event().wait()  # тримаємо процес живим
    finally:
        await bot.session.close()


async def run_now() -> None:
    """Форсує ранкову розсилку і вечірнє summary негайно — для ручної перевірки."""
    settings = get_settings()
    container = Container(settings)
    bot = build_bot(settings.bot_token)
    try:
        await run_all_morning(bot, container)
        await run_all_evening(bot, container)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    if "--run-now" in sys.argv:
        asyncio.run(run_now())
    else:
        asyncio.run(run_service())
