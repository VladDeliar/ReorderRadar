"""Composition root: тут і ТІЛЬКИ тут обирається конкретна реалізація сховища.

Перемикач `settings.storage_backend` ("sheets" | "postgres") вирішує, які класи створити.
Зверни увагу: змінюється лише цей файл — типи репозиторіїв оголошені як інтерфейси
(`CustomerRepository`, ...), тож сервіси, бот і scheduler не знають, що під ними. Це і є
"заміна реалізації без зміни бізнес-логіки".
"""

from __future__ import annotations

from functools import cached_property

from app.core.config import Settings, get_settings
from app.core.domain.models import Manager, Tenant
from app.core.services.activity_service import ActivityService
from app.core.services.analytics_service import AnalyticsService
from app.core.services.outreach_service import OutreachService
from app.core.services.reorder_service import ReorderService
from app.integrations.openai_client import OpenAIClient
from app.repositories.base import (
    CustomerRepository,
    ManagerRepository,
    OrderRepository,
    OutcomeRepository,
)
from app.repositories.tenant_registry import TenantRegistry


class Container:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    @cached_property
    def registry(self) -> TenantRegistry:
        return TenantRegistry.from_yaml(self.settings.tenants_config_file)

    # --- з'єднання зі сховищами (ліниві: створюється лише потрібне) ---
    @cached_property
    def _sheets(self):
        from app.repositories.sheets.client import SheetsClient

        return SheetsClient(self.settings.google_credentials_file)

    @cached_property
    def _db(self):
        from app.repositories.postgres.client import Database

        return Database(self.settings.database_url)

    # --- репозиторії: ЄДИНА точка вибору Sheets vs Postgres ---
    @cached_property
    def customers(self) -> CustomerRepository:
        if self.settings.use_postgres:
            from app.repositories.postgres.customer_repo import PgCustomerRepository

            return PgCustomerRepository(self._db)
        from app.repositories.sheets.customer_repo import SheetsCustomerRepository

        return SheetsCustomerRepository(self._sheets, self.registry)

    @cached_property
    def orders(self) -> OrderRepository:
        if self.settings.use_postgres:
            from app.repositories.postgres.order_repo import PgOrderRepository

            return PgOrderRepository(self._db)
        from app.repositories.sheets.order_repo import SheetsOrderRepository

        return SheetsOrderRepository(self._sheets, self.registry)

    @cached_property
    def managers(self) -> ManagerRepository:
        if self.settings.use_postgres:
            from app.repositories.postgres.manager_repo import PgManagerRepository

            return PgManagerRepository(self._db)
        from app.repositories.sheets.manager_repo import SheetsManagerRepository

        return SheetsManagerRepository(self._sheets, self.registry)

    @cached_property
    def outcomes(self) -> OutcomeRepository:
        if self.settings.use_postgres:
            from app.repositories.postgres.outcome_repo import PgOutcomeRepository

            return PgOutcomeRepository(self._db)
        from app.repositories.sheets.outcome_repo import SheetsOutcomeRepository

        return SheetsOutcomeRepository(self._sheets, self.registry)

    # --- сервіси (однакові для будь-якого бекенду) ---
    @cached_property
    def reorder(self) -> ReorderService:
        return ReorderService(self.customers, self.orders, self.settings.overdue_factor)

    @cached_property
    def analytics(self) -> AnalyticsService:
        return AnalyticsService(self.outcomes)

    @cached_property
    def activity(self) -> ActivityService:
        return ActivityService(self.customers, self.orders, self.outcomes)

    @cached_property
    def _openai(self) -> OpenAIClient:
        return OpenAIClient(self.settings.openai_api_key, self.settings.openai_model)

    @cached_property
    def outreach(self) -> OutreachService:
        return OutreachService(self._openai)

    def resolve_manager(self, chat_id: int) -> tuple[Tenant, Manager] | None:
        """Знаходить tenant і менеджера за Telegram chat_id (наскрізно по всіх tenant'ах)."""
        for tenant in self.registry.all():
            manager = self.managers.get_by_chat_id(tenant.tenant_id, chat_id)
            if manager is not None:
                return tenant, manager
        return None
