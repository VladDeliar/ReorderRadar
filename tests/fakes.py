"""In-memory реалізації репозиторіїв для тестів.

Демонструють, що бізнес-логіка залежить лише від інтерфейсів: ці фейки підставляються
замість Sheets без жодної зміни сервісів.
"""

from __future__ import annotations

from datetime import datetime

from app.core.domain.models import ContactOutcome, Customer, Manager, Order
from app.repositories.base import (
    CustomerRepository,
    ManagerRepository,
    OrderRepository,
    OutcomeRepository,
)


class InMemoryCustomerRepository(CustomerRepository):
    def __init__(self, customers: list[Customer]) -> None:
        self._customers = customers

    def list_customers(self, tenant_id: str) -> list[Customer]:
        return [c for c in self._customers if c.tenant_id == tenant_id]

    def get_customer(self, tenant_id: str, customer_id: str) -> Customer | None:
        return next(
            (c for c in self._customers if c.tenant_id == tenant_id and c.customer_id == customer_id),
            None,
        )


class InMemoryOrderRepository(OrderRepository):
    def __init__(self, orders: list[Order]) -> None:
        self._orders = orders

    def list_orders(self, tenant_id: str) -> list[Order]:
        return [o for o in self._orders if o.tenant_id == tenant_id]

    def list_orders_for_customer(self, tenant_id: str, customer_id: str) -> list[Order]:
        return [
            o for o in self._orders if o.tenant_id == tenant_id and o.customer_id == customer_id
        ]

    def add_order(self, order: Order) -> None:
        self._orders.append(order)


class InMemoryManagerRepository(ManagerRepository):
    def __init__(self, managers: list[Manager]) -> None:
        self._managers = managers

    def list_managers(self, tenant_id: str) -> list[Manager]:
        return [m for m in self._managers if m.tenant_id == tenant_id]

    def get_by_chat_id(self, tenant_id: str, chat_id: int) -> Manager | None:
        return next(
            (m for m in self._managers if m.tenant_id == tenant_id and m.chat_id == chat_id),
            None,
        )


class InMemoryOutcomeRepository(OutcomeRepository):
    def __init__(self) -> None:
        self.saved: list[ContactOutcome] = []

    def add_outcome(self, outcome: ContactOutcome) -> None:
        self.saved.append(outcome)

    def list_outcomes(self, tenant_id: str, since: datetime | None = None) -> list[ContactOutcome]:
        return [
            o
            for o in self.saved
            if o.tenant_id == tenant_id and (since is None or o.created_at >= since)
        ]
