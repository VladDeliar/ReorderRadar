"""OrderRepository на Google Sheets."""

from __future__ import annotations

from datetime import date

from app.core.domain.models import Order
from app.repositories.base import OrderRepository
from app.repositories.sheets.client import SheetsClient
from app.repositories.tenant_registry import TenantRegistry

_SHEET = "orders"


def _to_order(tenant_id: str, row: dict) -> Order:
    amount = row.get("amount")
    return Order(
        tenant_id=tenant_id,
        order_id=str(row["order_id"]),
        customer_id=str(row["customer_id"]),
        order_date=date.fromisoformat(str(row["order_date"]).strip()),
        product=str(row["product"]) if row.get("product") else None,
        amount=float(amount) if amount not in (None, "") else None,
    )


class SheetsOrderRepository(OrderRepository):
    def __init__(self, client: SheetsClient, registry: TenantRegistry) -> None:
        self._client = client
        self._registry = registry

    def _spreadsheet_id(self, tenant_id: str) -> str:
        tenant = self._registry.get(tenant_id)
        if tenant is None:
            raise KeyError(f"Невідомий tenant_id: {tenant_id!r}")
        return tenant.spreadsheet_id

    def list_orders(self, tenant_id: str) -> list[Order]:
        rows = self._client.read_records(self._spreadsheet_id(tenant_id), _SHEET)
        return [_to_order(tenant_id, r) for r in rows if r.get("order_id")]

    def list_orders_for_customer(self, tenant_id: str, customer_id: str) -> list[Order]:
        return [o for o in self.list_orders(tenant_id) if o.customer_id == customer_id]

    def add_order(self, order: Order) -> None:
        self._client.append_row(
            self._spreadsheet_id(order.tenant_id),
            _SHEET,
            [
                order.order_id,
                order.customer_id,
                order.order_date.isoformat(),
                order.product or "",
                order.amount if order.amount is not None else "",
            ],
        )
