"""Аналітика для власника: агрегує журнал контактів у денні метрики."""

from __future__ import annotations

from datetime import date, datetime, time

from pydantic import BaseModel

from app.core.domain.models import OutcomeType
from app.repositories.base import OutcomeRepository


class DailyStats(BaseModel):
    day: date
    contacts: int          # унікальних спроб контакту
    reordered: int         # з них відновили замовлення
    declined: int          # відмовили
    conversion: float      # reordered / contacts (0..1)


class AnalyticsService:
    def __init__(self, outcomes: OutcomeRepository) -> None:
        self._outcomes = outcomes

    def daily_stats(self, tenant_id: str, day: date | None = None) -> DailyStats:
        day = day or date.today()
        start = datetime.combine(day, time.min)
        end = datetime.combine(day, time.max)

        todays = [
            o for o in self._outcomes.list_outcomes(tenant_id, since=start) if o.created_at <= end
        ]

        contacts = len(todays)
        reordered = sum(1 for o in todays if o.outcome is OutcomeType.REORDERED)
        declined = sum(1 for o in todays if o.outcome is OutcomeType.DECLINED)
        conversion = reordered / contacts if contacts else 0.0

        return DailyStats(
            day=day,
            contacts=contacts,
            reordered=reordered,
            declined=declined,
            conversion=round(conversion, 2),
        )
