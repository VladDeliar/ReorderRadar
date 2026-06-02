"""ManagerRepository на PostgreSQL (SQLAlchemy)."""

from __future__ import annotations

from sqlalchemy import select

from app.core.domain.models import Manager, Role
from app.repositories.base import ManagerRepository
from app.repositories.postgres.client import Database
from app.repositories.postgres.models import ManagerRow


def _to_domain(row: ManagerRow) -> Manager:
    role = (row.role or "manager").strip().lower()
    return Manager(
        tenant_id=row.tenant_id,
        manager_id=row.manager_id,
        name=row.name,
        chat_id=row.chat_id,
        role=Role(role) if role in (Role.OWNER.value, Role.MANAGER.value) else Role.MANAGER,
    )


class PgManagerRepository(ManagerRepository):
    def __init__(self, db: Database) -> None:
        self._db = db

    def list_managers(self, tenant_id: str) -> list[Manager]:
        with self._db.session() as session:
            rows = session.scalars(
                select(ManagerRow).where(ManagerRow.tenant_id == tenant_id)
            ).all()
            return [_to_domain(r) for r in rows]

    def get_by_chat_id(self, tenant_id: str, chat_id: int) -> Manager | None:
        with self._db.session() as session:
            row = session.scalars(
                select(ManagerRow).where(
                    ManagerRow.tenant_id == tenant_id,
                    ManagerRow.chat_id == chat_id,
                )
            ).first()
            return _to_domain(row) if row else None
