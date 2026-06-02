"""Серце продукту: детектор прострочених повторних замовлень.

ЧИСТА логіка — без I/O, без Sheets, без мережі. Через це її легко покрити юніт-тестами
(див. tests/test_reorder.py), а інтерв'юеру можна показати, що бізнес-правило ізольоване
від інфраструктури.

Правило: для клієнта з ≥2 замовленнями обчислюємо середній інтервал між замовленнями.
Клієнт "прострочив", якщо днів з останнього замовлення СУВОРО більше за `factor * середній_інтервал`.
Клієнти з <2 замовленнями не мають усталеного циклу — їх детектор пропускає.
"""

from __future__ import annotations

from datetime import date
from statistics import mean

from app.core.domain.models import Customer, Order, OverdueCustomer


def _intervals(order_dates: list[date]) -> list[int]:
    """Інтервали (у днях) між послідовними замовленнями. Дублі за один день ігноруються."""
    ordered = sorted(order_dates)
    return [(later - earlier).days for earlier, later in zip(ordered, ordered[1:]) if later > earlier]


def average_interval(order_dates: list[date]) -> float | None:
    """Середній цикл замовлень. None, якщо історії недостатньо для оцінки."""
    intervals = _intervals(order_dates)
    if not intervals:
        return None
    return mean(intervals)


def detect_overdue(
    customer: Customer,
    orders: list[Order],
    today: date,
    factor: float,
) -> OverdueCustomer | None:
    """Повертає OverdueCustomer, якщо клієнт прострочив очікуване замовлення, інакше None.

    `orders` може містити замовлення будь-яких клієнтів — фільтруємо за customer_id всередині.
    """
    dates = [o.order_date for o in orders if o.customer_id == customer.customer_id]
    if len(dates) < 2:
        return None  # немає усталеного циклу

    avg = average_interval(dates)
    if avg is None:
        return None

    last = max(dates)
    days_since = (today - last).days
    threshold = avg * factor

    if days_since > threshold:
        return OverdueCustomer(
            customer=customer,
            last_order_date=last,
            avg_interval_days=round(avg, 1),
            days_since_last=days_since,
            overdue_by_days=days_since - round(threshold),
        )
    return None
