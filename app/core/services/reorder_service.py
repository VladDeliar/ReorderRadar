"""Сервіс прострочених замовлень: оркеструє репозиторії + чисту логіку детектора."""

from __future__ import annotations

from collections import defaultdict
from datetime import date

from app.core.domain.models import OverdueCustomer
from app.core.domain.reorder import detect_overdue
from app.repositories.base import CustomerRepository, OrderRepository


class ReorderService:
    def __init__(
        self,
        customers: CustomerRepository,
        orders: OrderRepository,
        overdue_factor: float,
    ) -> None:
        self._customers = customers
        self._orders = orders
        self._factor = overdue_factor

    def overdue_today(self, tenant_id: str, today: date | None = None) -> list[OverdueCustomer]:
        """Список клієнтів tenant, яким сьогодні варто передзвонити (від найбільш прострочених)."""
        today = today or date.today()

        customers = self._customers.list_customers(tenant_id)
        orders_by_customer: dict[str, list] = defaultdict(list)
        for order in self._orders.list_orders(tenant_id):
            orders_by_customer[order.customer_id].append(order)

        overdue = [
            result
            for customer in customers
            if (
                result := detect_overdue(
                    customer,
                    orders_by_customer.get(customer.customer_id, []),
                    today,
                    self._factor,
                )
            )
            is not None
        ]
        overdue.sort(key=lambda oc: oc.overdue_by_days, reverse=True)
        return overdue

    def overdue_for_manager(
        self, tenant_id: str, manager_id: str, today: date | None = None
    ) -> list[OverdueCustomer]:
        """Лише клієнти, закріплені за конкретним менеджером."""
        return [
            oc
            for oc in self.overdue_today(tenant_id, today)
            if oc.customer.manager_id == manager_id
        ]
