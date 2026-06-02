"""Команди та кнопки меню: /start, /today, /stats, /help і їхні кнопкові еквіваленти."""

from __future__ import annotations

import asyncio

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

from app.bot import formatting
from app.bot.keyboards import (
    BTN_HELP,
    BTN_STATS,
    BTN_TODAY,
    main_menu_keyboard,
    overdue_keyboard,
)
from app.container import Container
from app.core.domain.models import Manager, Tenant

router = Router()

_NOT_LINKED = (
    "👋 Вітаю в <b>ReorderRadar</b>!\n\n"
    "Ваш chat_id ще не прив'язаний до жодного дистриб'ютора. "
    "Передайте власнику цей ID, щоб вас додали в аркуш <code>managers</code>:\n"
    "<code>{chat_id}</code>"
)

_HELP = (
    "ℹ️ <b>ReorderRadar</b>\n\n"
    f"• <b>{BTN_TODAY}</b> або /today — клієнти, яким сьогодні варто передзвонити\n"
    f"• <b>{BTN_STATS}</b> або /stats — зведення активності за сьогодні\n\n"
    "Під кожним клієнтом: «📝 Скрипт дзвінка» та кнопки результату контакту."
)


async def _resolve(message: Message, container: Container) -> tuple[Tenant, Manager] | None:
    """Знаходить tenant+менеджера; якщо не прив'язаний — відповідає підказкою і повертає None."""
    resolved = await asyncio.to_thread(container.resolve_manager, message.chat.id)
    if resolved is None:
        await message.answer(_NOT_LINKED.format(chat_id=message.chat.id))
    return resolved


async def _send_today(message: Message, container: Container, tenant: Tenant, manager: Manager) -> None:
    overdue = await asyncio.to_thread(
        container.reorder.overdue_for_manager, tenant.tenant_id, manager.manager_id
    )
    await message.answer(formatting.today_header(len(overdue)))
    for item in overdue:
        await message.answer(
            formatting.overdue_card(item),
            reply_markup=overdue_keyboard(tenant.tenant_id, item),
        )


async def _send_stats(message: Message, container: Container, tenant: Tenant) -> None:
    stats = await asyncio.to_thread(container.analytics.daily_stats, tenant.tenant_id)
    summary = await container.outreach.daily_summary(stats)
    await message.answer(formatting.daily_summary_block(stats, summary))


# --- /start ---


@router.message(CommandStart())
async def cmd_start(message: Message, container: Container) -> None:
    resolved = await _resolve(message, container)
    if resolved is None:
        return
    _, manager = resolved
    await message.answer(
        f"Вітаю, <b>{manager.name}</b>! 👋\n\nОберіть дію в меню нижче або скористайтесь командами.",
        reply_markup=main_menu_keyboard(),
    )


# --- /today та кнопка «📋 Сьогодні» ---


@router.message(Command("today"))
@router.message(F.text == BTN_TODAY)
async def cmd_today(message: Message, container: Container) -> None:
    resolved = await _resolve(message, container)
    if resolved is None:
        return
    tenant, manager = resolved
    await _send_today(message, container, tenant, manager)


# --- /stats та кнопка «📊 Статистика» ---


@router.message(Command("stats"))
@router.message(F.text == BTN_STATS)
async def cmd_stats(message: Message, container: Container) -> None:
    resolved = await _resolve(message, container)
    if resolved is None:
        return
    tenant, _ = resolved
    await _send_stats(message, container, tenant)


# --- /help та кнопка «ℹ️ Допомога» ---


@router.message(Command("help"))
@router.message(F.text == BTN_HELP)
async def cmd_help(message: Message) -> None:
    await message.answer(_HELP, reply_markup=main_menu_keyboard())
