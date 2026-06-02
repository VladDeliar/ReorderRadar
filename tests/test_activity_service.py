"""Тести ActivityService: 'відновив' створює замовлення, інші результати — лише журнал."""

from __future__ import annotations

from datetime import date

from app.core.domain.models import Customer, OutcomeType
from app.core.services.activity_service import ActivityService
from tests.fakes import (
    InMemoryCustomerRepository,
    InMemoryOrderRepository,
    InMemoryOutcomeRepository,
)


def _service(customer: Customer):
    return ActivityService(
        InMemoryCustomerRepository([customer]),
        InMemoryOrderRepository([]),
        InMemoryOutcomeRepository(),
    )


def test_reordered_adds_order_and_outcome():
    customer = Customer(tenant_id="demo", customer_id="c1", name="A", typical_product="кава")
    svc = _service(customer)

    svc.record_outcome("demo", "c1", "m1", OutcomeType.REORDERED, today=date(2026, 6, 2))

    orders = svc._orders.list_orders_for_customer("demo", "c1")
    assert len(orders) == 1
    assert orders[0].order_date == date(2026, 6, 2)
    assert orders[0].product == "кава"
    assert len(svc._outcomes.list_outcomes("demo")) == 1


def test_declined_records_outcome_without_order():
    customer = Customer(tenant_id="demo", customer_id="c1", name="A")
    svc = _service(customer)

    svc.record_outcome("demo", "c1", "m1", OutcomeType.DECLINED)

    assert svc._orders.list_orders("demo") == []
    assert len(svc._outcomes.list_outcomes("demo")) == 1
