"""Активність менеджера: фіксація результату контакту.

Для результату «відновив» окрім запису в журнал створює свіже замовлення сьогодні —
тоді клієнт автоматично виходить зі списку прострочених (цикл замикається). Цю логіку
використовують і бот, і дашборд, тож поведінка скрізь однакова.
"""

from __future__ import annotations

from datetime import date, datetime

from app.core.domain.models import ContactOutcome, Order, OutcomeType
from app.repositories.base import CustomerRepository, OrderRepository, OutcomeRepository


class ActivityService:
    def __init__(
        self,
        customers: CustomerRepository,
        orders: OrderRepository,
        outcomes: OutcomeRepository,
    ) -> None:
        self._customers = customers
        self._orders = orders
        self._outcomes = outcomes

    def record_outcome(
        self,
        tenant_id: str,
        customer_id: str,
        manager_id: str,
        outcome: OutcomeType,
        note: str | None = None,
        today: date | None = None,
    ) -> None:
        self._outcomes.add_outcome(
            ContactOutcome(
                tenant_id=tenant_id,
                customer_id=customer_id,
                manager_id=manager_id,
                outcome=outcome,
                created_at=datetime.now(),
                note=note,
            )
        )
        if outcome is OutcomeType.REORDERED:
            self._create_reorder(tenant_id, customer_id, today or date.today())

    def _create_reorder(self, tenant_id: str, customer_id: str, when: date) -> None:
        customer = self._customers.get_customer(tenant_id, customer_id)
        self._orders.add_order(
            Order(
                tenant_id=tenant_id,
                order_id=f"{customer_id}-{datetime.now():%Y%m%d%H%M%S}",
                customer_id=customer_id,
                order_date=when,
                product=customer.typical_product if customer else None,
                amount=None,
            )
        )
