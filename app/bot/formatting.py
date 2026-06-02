"""Рендер повідомлень бота (HTML parse mode)."""

from __future__ import annotations

from html import escape

from app.core.domain.models import OutcomeType, OverdueCustomer
from app.core.services.analytics_service import DailyStats

_OUTCOME_LABEL = {
    OutcomeType.CONTACTED: "📞 Зафіксовано контакт",
    OutcomeType.REORDERED: "✅ Замовлення відновлено",
    OutcomeType.DECLINED: "❌ Клієнт відмовив",
}


def overdue_card(overdue: OverdueCustomer) -> str:
    c = overdue.customer
    product = c.typical_product or "—"
    phone = f"\n📱 {escape(c.phone)}" if c.phone else ""
    return (
        f"<b>{escape(c.name)}</b>{phone}\n"
        f"🛒 Зазвичай: {escape(product)}\n"
        f"⏱ Останнє замовлення {overdue.days_since_last} днів тому "
        f"(цикл ~{overdue.avg_interval_days:.0f} дн.)\n"
        f"🔴 Прострочено на {overdue.overdue_by_days} дн."
    )


def today_header(count: int) -> str:
    if count == 0:
        return "✨ На сьогодні прострочених клієнтів немає. Гарна робота!"
    return f"📋 Клієнтів на сьогодні: <b>{count}</b>. Кому передзвонити:"


def outcome_recorded(outcome: OutcomeType) -> str:
    return _OUTCOME_LABEL.get(outcome, "Збережено")


def daily_summary_block(stats: DailyStats, summary_text: str) -> str:
    return (
        f"📊 <b>Зведення за {stats.day.isoformat()}</b>\n\n"
        f"{escape(summary_text)}\n\n"
        f"• Контактів: {stats.contacts}\n"
        f"• Відновлено: {stats.reordered}\n"
        f"• Відмов: {stats.declined}\n"
        f"• Конверсія: {stats.conversion:.0%}"
    )
