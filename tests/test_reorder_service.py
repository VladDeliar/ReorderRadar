"""Тести ReorderService на in-memory репозиторіях, включно з ізоляцією між tenant."""

from __future__ import annotations

from datetime import date

from app.core.domain.models import Customer, Order
from app.core.services.reorder_service import ReorderService
from tests.fakes import InMemoryCustomerRepository, InMemoryOrderRepository


def _build_service(customers: list[Customer], orders: list[Order]) -> ReorderService:
    return ReorderService(
        customers=InMemoryCustomerRepository(customers),
        orders=InMemoryOrderRepository(orders),
        overdue_factor=1.5,
    )


def test_overdue_today_sorted_by_most_overdue_first():
    customers = [
        Customer(tenant_id="demo", customer_id="c1", name="A", manager_id="m1"),
        Customer(tenant_id="demo", customer_id="c2", name="B", manager_id="m1"),
    ]
    orders = [
        # c1: цикл 14, прострочив на ~9 днів
        Order(tenant_id="demo", order_id="1", customer_id="c1", order_date=date(2026, 1, 1)),
        Order(tenant_id="demo", order_id="2", customer_id="c1", order_date=date(2026, 1, 15)),
        # c2: цикл 7, прострочив сильніше
        Order(tenant_id="demo", order_id="3", customer_id="c2", order_date=date(2026, 1, 1)),
        Order(tenant_id="demo", order_id="4", customer_id="c2", order_date=date(2026, 1, 8)),
    ]
    service = _build_service(customers, orders)

    result = service.overdue_today("demo", today=date(2026, 2, 20))

    assert [oc.customer.customer_id for oc in result] == ["c2", "c1"]


def test_tenant_isolation_data_does_not_leak():
    customers = [
        Customer(tenant_id="A", customer_id="a1", name="Tenant A", manager_id="m1"),
        Customer(tenant_id="B", customer_id="b1", name="Tenant B", manager_id="m1"),
    ]
    orders = [
        Order(tenant_id="A", order_id="1", customer_id="a1", order_date=date(2026, 1, 1)),
        Order(tenant_id="A", order_id="2", customer_id="a1", order_date=date(2026, 1, 15)),
        Order(tenant_id="B", order_id="3", customer_id="b1", order_date=date(2026, 1, 1)),
        Order(tenant_id="B", order_id="4", customer_id="b1", order_date=date(2026, 1, 15)),
    ]
    service = _build_service(customers, orders)

    result_a = service.overdue_today("A", today=date(2026, 3, 1))

    assert {oc.customer.customer_id for oc in result_a} == {"a1"}
    assert all(oc.customer.tenant_id == "A" for oc in result_a)


def test_overdue_for_manager_filters_by_assignment():
    customers = [
        Customer(tenant_id="demo", customer_id="c1", name="A", manager_id="m1"),
        Customer(tenant_id="demo", customer_id="c2", name="B", manager_id="m2"),
    ]
    orders = [
        Order(tenant_id="demo", order_id="1", customer_id="c1", order_date=date(2026, 1, 1)),
        Order(tenant_id="demo", order_id="2", customer_id="c1", order_date=date(2026, 1, 15)),
        Order(tenant_id="demo", order_id="3", customer_id="c2", order_date=date(2026, 1, 1)),
        Order(tenant_id="demo", order_id="4", customer_id="c2", order_date=date(2026, 1, 15)),
    ]
    service = _build_service(customers, orders)

    result = service.overdue_for_manager("demo", "m1", today=date(2026, 3, 1))

    assert {oc.customer.customer_id for oc in result} == {"c1"}
