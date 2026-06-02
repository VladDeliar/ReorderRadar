"""OutcomeRepository на PostgreSQL (SQLAlchemy)."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select

from app.core.domain.models import ContactOutcome, OutcomeType
from app.repositories.base import OutcomeRepository
from app.repositories.postgres.client import Database
from app.repositories.postgres.models import OutcomeRow


def _to_domain(row: OutcomeRow) -> ContactOutcome:
    return ContactOutcome(
        tenant_id=row.tenant_id,
        customer_id=row.customer_id,
        manager_id=row.manager_id,
        outcome=OutcomeType(row.outcome),
        created_at=row.created_at,
        note=row.note,
    )


class PgOutcomeRepository(OutcomeRepository):
    def __init__(self, db: Database) -> None:
        self._db = db

    def add_outcome(self, outcome: ContactOutcome) -> None:
        with self._db.session() as session:
            session.add(
                OutcomeRow(
                    tenant_id=outcome.tenant_id,
                    customer_id=outcome.customer_id,
                    manager_id=outcome.manager_id,
                    outcome=outcome.outcome.value,
                    created_at=outcome.created_at,
                    note=outcome.note,
                )
            )
            session.commit()

    def list_outcomes(
        self, tenant_id: str, since: datetime | None = None
    ) -> list[ContactOutcome]:
        with self._db.session() as session:
            stmt = select(OutcomeRow).where(OutcomeRow.tenant_id == tenant_id)
            if since is not None:
                stmt = stmt.where(OutcomeRow.created_at >= since)
            return [_to_domain(r) for r in session.scalars(stmt).all()]
