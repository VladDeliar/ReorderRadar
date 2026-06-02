"""Клавіатури бота: постійне меню (Reply) та інлайн-кнопки під картками клієнтів."""

from __future__ import annotations

from aiogram.types import InlineKeyboardMarkup, ReplyKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder

from app.bot.callbacks import OutcomeCallback
from app.core.domain.models import OverdueCustomer

# Тексти кнопок головного меню = тексти, які надсилає користувач (на них матчимо хендлери).
BTN_TODAY = "📋 Сьогодні"
BTN_STATS = "📊 Статистика"
BTN_HELP = "ℹ️ Допомога"


def main_menu_keyboard() -> ReplyKeyboardMarkup:
    """Постійна клавіатура під полем вводу: швидкий доступ без друку команд."""
    builder = ReplyKeyboardBuilder()
    builder.button(text=BTN_TODAY)
    builder.button(text=BTN_STATS)
    builder.button(text=BTN_HELP)
    builder.adjust(2, 1)
    return builder.as_markup(resize_keyboard=True, is_persistent=True)


def overdue_keyboard(tenant_id: str, overdue: OverdueCustomer) -> InlineKeyboardMarkup:
    """Кнопки під картку клієнта: скрипт дзвінка + три варіанти результату контакту."""
    cid = overdue.customer.customer_id
    builder = InlineKeyboardBuilder()
    builder.button(
        text="📝 Скрипт дзвінка",
        callback_data=OutcomeCallback(tenant_id=tenant_id, customer_id=cid, action="script"),
    )
    builder.button(
        text="📞 Зв'язався",
        callback_data=OutcomeCallback(tenant_id=tenant_id, customer_id=cid, action="contacted"),
    )
    builder.button(
        text="✅ Відновив",
        callback_data=OutcomeCallback(tenant_id=tenant_id, customer_id=cid, action="reordered"),
    )
    builder.button(
        text="❌ Відмовив",
        callback_data=OutcomeCallback(tenant_id=tenant_id, customer_id=cid, action="declined"),
    )
    builder.adjust(1, 3)  # скрипт окремим рядком, три результати — в ряд
    return builder.as_markup()
