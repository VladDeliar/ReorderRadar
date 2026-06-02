"""Структура callback_data для інлайн-кнопок (типобезпечно через aiogram CallbackData)."""

from __future__ import annotations

from aiogram.filters.callback_data import CallbackData


class OutcomeCallback(CallbackData, prefix="oc"):
    tenant_id: str
    customer_id: str
    action: str  # "script" | "contacted" | "reordered" | "declined"
