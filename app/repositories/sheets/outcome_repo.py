"""OutcomeRepository на Google Sheets (append-only журнал контактів)."""

from __future__ import annotations

from datetime import datetime

from app.core.domain.models import ContactOutcome, OutcomeType
from app.repositories.base import OutcomeRepository
from app.repositories.sheets.client import SheetsClient
from app.repositories.tenant_registry import TenantRegistry

_SHEET = "outcomes"


class SheetsOutcomeRepository(OutcomeRepository):
    def __init__(self, client: SheetsClient, registry: TenantRegistry) -> None:
        self._client = client
        self._registry = registry

    def _spreadsheet_id(self, tenant_id: str) -> str:
        tenant = self._registry.get(tenant_id)
        if tenant is None:
            raise KeyError(f"Невідомий tenant_id: {tenant_id!r}")
        return tenant.spreadsheet_id

    def add_outcome(self, outcome: ContactOutcome) -> None:
        self._client.append_row(
            self._spreadsheet_id(outcome.tenant_id),
            _SHEET,
            [
                outcome.created_at.isoformat(),
                outcome.customer_id,
                outcome.manager_id,
                outcome.outcome.value,
                outcome.note or "",
            ],
        )

    def list_outcomes(
        self, tenant_id: str, since: datetime | None = None
    ) -> list[ContactOutcome]:
        rows = self._client.read_records(self._spreadsheet_id(tenant_id), _SHEET)
        result: list[ContactOutcome] = []
        for row in rows:
            if not row.get("created_at"):
                continue
            created_at = datetime.fromisoformat(str(row["created_at"]))
            if since is not None and created_at < since:
                continue
            result.append(
                ContactOutcome(
                    tenant_id=tenant_id,
                    customer_id=str(row["customer_id"]),
                    manager_id=str(row["manager_id"]),
                    outcome=OutcomeType(str(row["outcome"]).strip().lower()),
                    created_at=created_at,
                    note=str(row["note"]) if row.get("note") else None,
                )
            )
        return result
