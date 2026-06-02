"""Заплановані задачі: ранкова розсилка менеджерам і вечірнє зведення власнику.

Функції приймають Bot і Container явно, тож їх легко викликати вручну (форсований запуск
для перевірки) без чекання розкладу.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import date

from aiogram import Bot

from app.bot import formatting
from app.bot.keyboards import overdue_keyboard
from app.container import Container
from app.core.domain.models import Tenant

logger = logging.getLogger(__name__)


async def morning_dispatch(bot: Bot, container: Container, tenant: Tenant) -> None:
    """Кожному менеджеру tenant надсилає його список клієнтів на сьогодні."""
    managers = await asyncio.to_thread(container.managers.list_managers, tenant.tenant_id)
    for manager in managers:
        overdue = await asyncio.to_thread(
            container.reorder.overdue_for_manager, tenant.tenant_id, manager.manager_id
        )
        if not overdue:
            continue
        await bot.send_message(manager.chat_id, formatting.today_header(len(overdue)))
        for item in overdue:
            await bot.send_message(
                manager.chat_id,
                formatting.overdue_card(item),
                reply_markup=overdue_keyboard(tenant.tenant_id, item),
            )
    logger.info("morning_dispatch завершено для tenant=%s", tenant.tenant_id)


async def evening_summary(bot: Bot, container: Container, tenant: Tenant) -> None:
    """Власнику tenant надсилає денне зведення активності."""
    stats = await asyncio.to_thread(container.analytics.daily_stats, tenant.tenant_id, date.today())
    text = await container.outreach.daily_summary(stats)
    await bot.send_message(tenant.owner_chat_id, formatting.daily_summary_block(stats, text))
    logger.info("evening_summary надіслано власнику tenant=%s", tenant.tenant_id)


async def run_all_morning(bot: Bot, container: Container) -> None:
    for tenant in container.registry.all():
        await morning_dispatch(bot, container, tenant)


async def run_all_evening(bot: Bot, container: Container) -> None:
    for tenant in container.registry.all():
        await evening_summary(bot, container, tenant)
