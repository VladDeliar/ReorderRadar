"""Доменні моделі ReorderRadar.

Це чисті дані домену — вони не залежать ні від Sheets, ні від Telegram, ні від OpenAI.
Будь-який репозиторій (Sheets сьогодні, Postgres завтра) повертає саме ці типи.
"""

from __future__ import annotations

from datetime import date, datetime
from enum import Enum

from pydantic import BaseModel, Field


class Role(str, Enum):
    OWNER = "owner"
    MANAGER = "manager"


class OutcomeType(str, Enum):
    """Результат контакту менеджера з клієнтом."""

    CONTACTED = "contacted"   # зв'язався
    REORDERED = "reordered"   # відновив замовлення
    DECLINED = "declined"     # відмовив


class Tenant(BaseModel):
    """Окремий дистриб'ютор — ізольована одиниця даних у системі."""

    tenant_id: str
    name: str
    owner_chat_id: int
    spreadsheet_id: str = ""  # потрібен лише для Sheets-бекенду
    timezone: str = "Europe/Kyiv"


class Customer(BaseModel):
    tenant_id: str
    customer_id: str
    name: str
    phone: str | None = None
    manager_id: str | None = None
    typical_product: str | None = None
    notes: str | None = None


class Order(BaseModel):
    tenant_id: str
    order_id: str
    customer_id: str
    order_date: date
    product: str | None = None
    amount: float | None = None


class Manager(BaseModel):
    tenant_id: str
    manager_id: str
    name: str
    chat_id: int
    role: Role = Role.MANAGER


class ContactOutcome(BaseModel):
    tenant_id: str
    customer_id: str
    manager_id: str
    outcome: OutcomeType
    created_at: datetime
    note: str | None = None


class OverdueCustomer(BaseModel):
    """Результат роботи детектора: клієнт, який прострочив очікуване повторне замовлення."""

    customer: Customer
    last_order_date: date
    avg_interval_days: float = Field(..., description="Середній цикл замовлень клієнта, днів")
    days_since_last: int
    overdue_by_days: int = Field(..., description="На скільки днів перевищено очікуваний поріг")
