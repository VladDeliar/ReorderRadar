"""ManagerRepository на Google Sheets."""

from __future__ import annotations

from app.core.domain.models import Manager, Role
from app.repositories.base import ManagerRepository
from app.repositories.sheets.client import SheetsClient
from app.repositories.tenant_registry import TenantRegistry

_SHEET = "managers"


def _to_manager(tenant_id: str, row: dict) -> Manager:
    role = str(row.get("role", "manager")).strip().lower()
    return Manager(
        tenant_id=tenant_id,
        manager_id=str(row["manager_id"]),
        name=str(row.get("name", "")),
        chat_id=int(row["chat_id"]),
        role=Role(role) if role in (Role.OWNER.value, Role.MANAGER.value) else Role.MANAGER,
    )


class SheetsManagerRepository(ManagerRepository):
    def __init__(self, client: SheetsClient, registry: TenantRegistry) -> None:
        self._client = client
        self._registry = registry

    def _spreadsheet_id(self, tenant_id: str) -> str:
        tenant = self._registry.get(tenant_id)
        if tenant is None:
            raise KeyError(f"Невідомий tenant_id: {tenant_id!r}")
        return tenant.spreadsheet_id

    def list_managers(self, tenant_id: str) -> list[Manager]:
        rows = self._client.read_records(self._spreadsheet_id(tenant_id), _SHEET)
        return [_to_manager(tenant_id, r) for r in rows if r.get("manager_id")]

    def get_by_chat_id(self, tenant_id: str, chat_id: int) -> Manager | None:
        return next(
            (m for m in self.list_managers(tenant_id) if m.chat_id == chat_id), None
        )
