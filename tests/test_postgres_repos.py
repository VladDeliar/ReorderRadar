"""Тести Postgres-репозиторіїв на in-memory SQLite.

Сенс: довести, що друга реалізація сховища задовольняє ті самі інтерфейси й та сама
бізнес-логіка (ReorderService, AnalyticsService) працює БЕЗ ЗМІН. SQLite дозволяє ганяти
це без реального Postgres.
"""

from __future__ import annotations

from datetime import date, datetime

import pytest
from sqlalchemy.pool import StaticPool

from app.core.domain.models import ContactOutcome, OutcomeType
from app.core.services.analytics_service import AnalyticsService
from app.core.services.reorder_service import ReorderService
from app.repositories.postgres.client import Database
from app.repositories.postgres.customer_repo import PgCustomerRepository
from app.repositories.postgres.models import CustomerRow, OrderRow
from app.repositories.postgres.order_repo import PgOrderRepository
from app.repositories.postgres.outcome_repo import PgOutcomeRepository


@pytest.fixture
def db() -> Database:
    database = Database(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    database.create_all()
    return database


def _seed_customer(db: Database, tenant_id: str, customer_id: str, manager_id: str = "m1") -> None:
    with db.session() as s:
        s.add(
            CustomerRow(
                tenant_id=tenant_id,
                customer_id=customer_id,
                name=f"Customer {customer_id}",
                manager_id=manager_id,
                typical_product="coffee",
            )
        )
        s.commit()


def _seed_orders(db: Database, tenant_id: str, customer_id: str, dates: list[str]) -> None:
    with db.session() as s:
        for i, d in enumerate(dates):
            s.add(
                OrderRow(
                    tenant_id=tenant_id,
                    order_id=f"{customer_id}-{i}",
                    customer_id=customer_id,
                    order_date=date.fromisoformat(d),
                )
            )
        s.commit()


def test_reorder_service_works_unchanged_over_postgres(db: Database):
    _seed_customer(db, "demo", "c1")
    _seed_orders(db, "demo", "c1", ["2026-01-01", "2026-01-15"])  # цикл 14 -> поріг 21

    service = ReorderService(
        customers=PgCustomerRepository(db),
        orders=PgOrderRepository(db),
        overdue_factor=1.5,
    )
    result = service.overdue_today("demo", today=date(2026, 2, 20))

    assert [oc.customer.customer_id for oc in result] == ["c1"]
    assert result[0].avg_interval_days == 14.0


def test_tenant_isolation_in_postgres(db: Database):
    _seed_customer(db, "A", "a1")
    _seed_customer(db, "B", "b1")
    _seed_orders(db, "A", "a1", ["2026-01-01", "2026-01-15"])
    _seed_orders(db, "B", "b1", ["2026-01-01", "2026-01-15"])

    service = ReorderService(PgCustomerRepository(db), PgOrderRepository(db), 1.5)
    result = service.overdue_today("A", today=date(2026, 3, 1))

    assert {oc.customer.tenant_id for oc in result} == {"A"}


def test_outcome_roundtrip_and_analytics(db: Database):
    repo = PgOutcomeRepository(db)
    now = datetime(2026, 6, 2, 10, 0, 0)
    for outcome in (OutcomeType.CONTACTED, OutcomeType.REORDERED, OutcomeType.DECLINED):
        repo.add_outcome(
            ContactOutcome(
                tenant_id="demo",
                customer_id="c1",
                manager_id="m1",
                outcome=outcome,
                created_at=now,
            )
        )

    stats = AnalyticsService(repo).daily_stats("demo", now.date())

    assert stats.contacts == 3
    assert stats.reordered == 1
    assert stats.declined == 1
    assert stats.conversion == round(1 / 3, 2)
