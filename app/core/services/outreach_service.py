"""OpenAI-фічі: персоналізований скрипт дзвінка та денне summary природною мовою.

Кожен метод має детермінований fallback на випадок, коли OpenAI вимкнено/недоступний,
тож продукт лишається робочим без ключа.
"""

from __future__ import annotations

from app.core.domain.models import OverdueCustomer
from app.core.services.analytics_service import DailyStats
from app.integrations.openai_client import OpenAIClient

_SCRIPT_SYSTEM = (
    "Ти — асистент менеджера з продажів у B2B-дистрибуції. Пишеш короткі, ввічливі, "
    "природні українські привітання-приводи зателефонувати клієнту щодо повторного "
    "замовлення. Без надмірного тиску, 2-3 речення."
)
_SUMMARY_SYSTEM = (
    "Ти готуєш власнику бізнесу коротке щоденне зведення активності відділу продажів "
    "українською мовою. Дружній діловий тон, 1-2 речення, без вигаданих цифр."
)


class OutreachService:
    def __init__(self, openai_client: OpenAIClient) -> None:
        self._openai = openai_client

    async def call_script(self, overdue: OverdueCustomer) -> str:
        c = overdue.customer
        product = c.typical_product or "звичне замовлення"
        user = (
            f"Клієнт: {c.name}. Зазвичай замовляє: {product}. "
            f"Останнє замовлення було {overdue.days_since_last} днів тому, "
            f"типовий цикл — кожні {overdue.avg_interval_days:.0f} днів. "
            f"Згенеруй ввічливий привід зателефонувати."
        )
        generated = await self._openai.complete(_SCRIPT_SYSTEM, user, max_tokens=200)
        return generated or self._fallback_script(overdue)

    async def daily_summary(self, stats: DailyStats) -> str:
        user = (
            f"Дата: {stats.day.isoformat()}. Контактів: {stats.contacts}, "
            f"відновлено замовлень: {stats.reordered}, відмов: {stats.declined}, "
            f"конверсія: {stats.conversion:.0%}. Сформулюй коротке зведення для власника."
        )
        generated = await self._openai.complete(_SUMMARY_SYSTEM, user, max_tokens=160)
        return generated or self._fallback_summary(stats)

    @staticmethod
    def _fallback_script(overdue: OverdueCustomer) -> str:
        c = overdue.customer
        product = c.typical_product or "ваше звичне замовлення"
        return (
            f"Доброго дня, {c.name}! Звертаюсь щодо повторного замовлення ({product}). "
            f"Минуло вже {overdue.days_since_last} днів від останньої поставки — "
            f"підкажіть, чи актуально оформити нову?"
        )

    @staticmethod
    def _fallback_summary(stats: DailyStats) -> str:
        return (
            f"Зведення за {stats.day.isoformat()}: контактів — {stats.contacts}, "
            f"відновлено замовлень — {stats.reordered}, відмов — {stats.declined}, "
            f"конверсія — {stats.conversion:.0%}."
        )
