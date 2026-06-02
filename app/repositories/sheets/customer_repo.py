"""CustomerRepository на Google Sheets."""

from __future__ import annotations

from app.core.domain.models import Customer
from app.repositories.base import CustomerRepository
from app.repositories.sheets.client import SheetsClient
from app.repositories.tenant_registry import TenantRegistry

_SHEET = "customers"


def _to_customer(tenant_id: str, row: dict) -> Customer:
    return Customer(
        tenant_id=tenant_id,
        customer_id=str(row["customer_id"]),
        name=str(row.get("name", "")),
        phone=str(row["phone"]) if row.get("phone") else None,
        manager_id=str(row["manager_id"]) if row.get("manager_id") else None,
        typical_product=str(row["typical_product"]) if row.get("typical_product") else None,
        notes=str(row["notes"]) if row.get("notes") else None,
    )


class SheetsCustomerRepository(CustomerRepository):
    def __init__(self, client: SheetsClient, registry: TenantRegistry) -> None:
        self._client = client
        self._registry = registry

    def _spreadsheet_id(self, tenant_id: str) -> str:
        tenant = self._registry.get(tenant_id)
        if tenant is None:
            raise KeyError(f"Невідомий tenant_id: {tenant_id!r}")
        return tenant.spreadsheet_id

    def list_customers(self, tenant_id: str) -> list[Customer]:
        rows = self._client.read_records(self._spreadsheet_id(tenant_id), _SHEET)
        return [_to_customer(tenant_id, r) for r in rows if r.get("customer_id")]

    def get_customer(self, tenant_id: str, customer_id: str) -> Customer | None:
        return next(
            (c for c in self.list_customers(tenant_id) if c.customer_id == customer_id), None
        )
