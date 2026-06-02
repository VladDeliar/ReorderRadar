"""OrderRepository на PostgreSQL (SQLAlchemy)."""

from __future__ import annotations

from sqlalchemy import select

from app.core.domain.models import Order
from app.repositories.base import OrderRepository
from app.repositories.postgres.client import Database
from app.repositories.postgres.models import OrderRow


def _to_domain(row: OrderRow) -> Order:
    return Order(
        tenant_id=row.tenant_id,
        order_id=row.order_id,
        customer_id=row.customer_id,
        order_date=row.order_date,
        product=row.product,
        amount=row.amount,
    )


class PgOrderRepository(OrderRepository):
    def __init__(self, db: Database) -> None:
        self._db = db

    def list_orders(self, tenant_id: str) -> list[Order]:
        with self._db.session() as session:
            rows = session.scalars(
                select(OrderRow).where(OrderRow.tenant_id == tenant_id)
            ).all()
            return [_to_domain(r) for r in rows]

    def list_orders_for_customer(self, tenant_id: str, customer_id: str) -> list[Order]:
        with self._db.session() as session:
            rows = session.scalars(
                select(OrderRow).where(
                    OrderRow.tenant_id == tenant_id,
                    OrderRow.customer_id == customer_id,
                )
            ).all()
            return [_to_domain(r) for r in rows]

    def add_order(self, order: Order) -> None:
        with self._db.session() as session:
            session.add(
                OrderRow(
                    tenant_id=order.tenant_id,
                    order_id=order.order_id,
                    customer_id=order.customer_id,
                    order_date=order.order_date,
                    product=order.product,
                    amount=order.amount,
                )
            )
            session.commit()
