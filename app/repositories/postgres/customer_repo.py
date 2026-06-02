"""CustomerRepository на PostgreSQL (SQLAlchemy)."""

from __future__ import annotations

from sqlalchemy import select

from app.core.domain.models import Customer
from app.repositories.base import CustomerRepository
from app.repositories.postgres.client import Database
from app.repositories.postgres.models import CustomerRow


def _to_domain(row: CustomerRow) -> Customer:
    return Customer(
        tenant_id=row.tenant_id,
        customer_id=row.customer_id,
        name=row.name,
        phone=row.phone,
        manager_id=row.manager_id,
        typical_product=row.typical_product,
        notes=row.notes,
    )


class PgCustomerRepository(CustomerRepository):
    def __init__(self, db: Database) -> None:
        self._db = db

    def list_customers(self, tenant_id: str) -> list[Customer]:
        with self._db.session() as session:
            rows = session.scalars(
                select(CustomerRow).where(CustomerRow.tenant_id == tenant_id)
            ).all()
            return [_to_domain(r) for r in rows]

    def get_customer(self, tenant_id: str, customer_id: str) -> Customer | None:
        with self._db.session() as session:
            row = session.scalars(
                select(CustomerRow).where(
                    CustomerRow.tenant_id == tenant_id,
                    CustomerRow.customer_id == customer_id,
                )
            ).first()
            return _to_domain(row) if row else None
