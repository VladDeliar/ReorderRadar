"""Юніт-тести чистого детектора прострочень (без I/O)."""

from __future__ import annotations

from datetime import date

import pytest

from app.core.domain.models import Customer, Order
from app.core.domain.reorder import average_interval, detect_overdue


def _customer(customer_id: str = "c1", manager_id: str = "m1") -> Customer:
    return Customer(tenant_id="demo", customer_id=customer_id, name="Іван", manager_id=manager_id)


def _orders(customer_id: str, dates: list[str]) -> list[Order]:
    return [
        Order(
            tenant_id="demo",
            order_id=f"o{i}",
            customer_id=customer_id,
            order_date=date.fromisoformat(d),
        )
        for i, d in enumerate(dates)
    ]


def test_average_interval_basic():
    dates = [date(2026, 1, 1), date(2026, 1, 15), date(2026, 1, 29)]
    assert average_interval(dates) == 14.0


def test_average_interval_none_when_single_date():
    assert average_interval([date(2026, 1, 1)]) is None


def test_new_customer_without_history_is_skipped():
    customer = _customer()
    orders = _orders("c1", ["2026-01-01"])  # лише одне замовлення
    assert detect_overdue(customer, orders, today=date(2026, 6, 1), factor=1.5) is None


def test_overdue_detected_when_threshold_exceeded():
    # середній цикл = 14 днів, поріг = 21 день. Минуло 30 днів -> прострочив.
    customer = _customer()
    orders = _orders("c1", ["2026-01-01", "2026-01-15", "2026-01-29"])
    today = date(2026, 2, 28)  # 30 днів після останнього (29 січня)

    result = detect_overdue(customer, orders, today, factor=1.5)

    assert result is not None
    assert result.avg_interval_days == 14.0
    assert result.days_since_last == 30
    assert result.overdue_by_days == 30 - 21  # poріг round(21.0) = 21


def test_not_overdue_when_within_cycle():
    customer = _customer()
    orders = _orders("c1", ["2026-01-01", "2026-01-15", "2026-01-29"])
    today = date(2026, 2, 5)  # лише 7 днів після останнього

    assert detect_overdue(customer, orders, today, factor=1.5) is None


def test_boundary_exactly_at_threshold_is_not_overdue():
    # середній 10 днів, factor 1.5 -> поріг 15. Рівно 15 днів -> НЕ прострочив (суворо >).
    customer = _customer()
    orders = _orders("c1", ["2026-01-01", "2026-01-11", "2026-01-21"])
    today = date(2026, 2, 5)  # 15 днів після 21 січня

    assert detect_overdue(customer, orders, today, factor=1.5) is None


def test_only_target_customers_orders_are_considered():
    customer = _customer("c1")
    mixed = _orders("c1", ["2026-01-01", "2026-01-15"]) + _orders("c2", ["2026-05-01", "2026-05-02"])
    today = date(2026, 3, 1)

    result = detect_overdue(customer, mixed, today, factor=1.5)
    assert result is not None
    assert result.customer.customer_id == "c1"
