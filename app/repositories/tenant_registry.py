"""Реєстр tenant'ів: tenant_id -> таблиця, власник, часовий пояс.

На старті — простий YAML-файл. Це теж "репозиторій", тож згодом легко замінити на БД.
"""

from __future__ import annotations

from pathlib import Path

import yaml

from app.core.domain.models import Tenant


class TenantRegistry:
    def __init__(self, tenants: list[Tenant]) -> None:
        self._by_id = {t.tenant_id: t for t in tenants}

    @classmethod
    def from_yaml(cls, path: str | Path) -> "TenantRegistry":
        raw = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
        tenants = [Tenant(**item) for item in raw.get("tenants", [])]
        return cls(tenants)

    def all(self) -> list[Tenant]:
        return list(self._by_id.values())

    def get(self, tenant_id: str) -> Tenant | None:
        return self._by_id.get(tenant_id)

    def get_by_spreadsheet(self, spreadsheet_id: str) -> Tenant | None:
        return next(
            (t for t in self._by_id.values() if t.spreadsheet_id == spreadsheet_id), None
        )
