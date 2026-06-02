"""Обробка інлайн-кнопок: генерація скрипта дзвінка та фіксація результату контакту."""

from __future__ import annotations

import asyncio

from aiogram import Router
from aiogram.types import CallbackQuery

from app.bot import formatting
from app.bot.callbacks import OutcomeCallback
from app.container import Container
from app.core.domain.models import OutcomeType

router = Router()


@router.callback_query(OutcomeCallback.filter())
async def on_outcome(
    query: CallbackQuery, callback_data: OutcomeCallback, container: Container
) -> None:
    resolved = await asyncio.to_thread(container.resolve_manager, query.message.chat.id)
    if resolved is None:
        await query.answer("Ваш акаунт не прив'язаний до дистриб'ютора.", show_alert=True)
        return
    tenant, manager = resolved

    if callback_data.action == "script":
        await _send_call_script(query, callback_data, container, tenant.tenant_id, manager.manager_id)
        return

    try:
        outcome_type = OutcomeType(callback_data.action)
    except ValueError:
        await query.answer("Невідома дія.", show_alert=True)
        return

    await asyncio.to_thread(
        container.activity.record_outcome,
        tenant.tenant_id,
        callback_data.customer_id,
        manager.manager_id,
        outcome_type,
    )

    await query.answer(formatting.outcome_recorded(outcome_type))
    # Прибираємо кнопки й позначаємо картку як опрацьовану.
    base = query.message.html_text if query.message else ""
    await query.message.edit_text(
        f"{base}\n\n<i>{formatting.outcome_recorded(outcome_type)}</i>",
        parse_mode="HTML",
    )


async def _send_call_script(
    query: CallbackQuery,
    callback_data: OutcomeCallback,
    container: Container,
    tenant_id: str,
    manager_id: str,
) -> None:
    overdue = await asyncio.to_thread(
        container.reorder.overdue_for_manager, tenant_id, manager_id
    )
    target = next(
        (oc for oc in overdue if oc.customer.customer_id == callback_data.customer_id), None
    )
    if target is None:
        await query.answer("Клієнт уже не в списку прострочених.", show_alert=True)
        return

    await query.answer("Генерую скрипт…")
    script = await container.outreach.call_script(target)
    await query.message.answer(f"📝 <b>Скрипт дзвінка</b>\n\n{script}", parse_mode="HTML")
