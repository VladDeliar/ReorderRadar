"""Абстрактні інтерфейси шару даних.

Бізнес-логіка (core/services) залежить ТІЛЬКИ від цих інтерфейсів, а не від конкретного
сховища. Сьогодні їх реалізує Google Sheets (repositories/sheets), завтра — PostgreSQL,
і жоден сервіс при цьому не зміниться.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime

from app.core.domain.models import ContactOutcome, Customer, Manager, Order


class CustomerRepository(ABC):
    @abstractmethod
    def list_customers(self, tenant_id: str) -> list[Customer]: ...

    @abstractmethod
    def get_customer(self, tenant_id: str, customer_id: str) -> Customer | None: ...


class OrderRepository(ABC):
    @abstractmethod
    def list_orders(self, tenant_id: str) -> list[Order]: ...

    @abstractmethod
    def list_orders_for_customer(self, tenant_id: str, customer_id: str) -> list[Order]: ...

    @abstractmethod
    def add_order(self, order: Order) -> None: ...


class ManagerRepository(ABC):
    @abstractmethod
    def list_managers(self, tenant_id: str) -> list[Manager]: ...

    @abstractmethod
    def get_by_chat_id(self, tenant_id: str, chat_id: int) -> Manager | None: ...


class OutcomeRepository(ABC):
    @abstractmethod
    def add_outcome(self, outcome: ContactOutcome) -> None: ...

    @abstractmethod
    def list_outcomes(self, tenant_id: str, since: datetime | None = None) -> list[ContactOutcome]: ...
