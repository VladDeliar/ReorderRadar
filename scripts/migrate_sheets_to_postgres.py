"""Одноразова міграція даних Google Sheets -> PostgreSQL.

Читає кожен tenant Sheets-репозиторіями і записує в Postgres через ORM. Ідемпотентно:
перед вставкою чистить рядки цього tenant у всіх таблицях, тож скрипт можна ганяти повторно.

    python -m scripts.migrate_sheets_to_postgres
"""

from __future__ import annotations

from sqlalchemy import delete

from app.core.config import get_settings
from app.repositories.postgres.client import Database
from app.repositories.postgres.models import CustomerRow, ManagerRow, OrderRow, OutcomeRow
from app.repositories.sheets.client import SheetsClient
from app.repositories.sheets.customer_repo import SheetsCustomerRepository
from app.repositories.sheets.manager_repo import SheetsManagerRepository
from app.repositories.sheets.order_repo import SheetsOrderRepository
from app.repositories.sheets.outcome_repo import SheetsOutcomeRepository
from app.repositories.tenant_registry import TenantRegistry


def main() -> None:
    settings = get_settings()
    registry = TenantRegistry.from_yaml(settings.tenants_config_file)

    sheets = SheetsClient(settings.google_credentials_file)
    src_customers = SheetsCustomerRepository(sheets, registry)
    src_orders = SheetsOrderRepository(sheets, registry)
    src_managers = SheetsManagerRepository(sheets, registry)
    src_outcomes = SheetsOutcomeRepository(sheets, registry)

    db = Database(settings.database_url)
    db.create_all()

    with db.session() as session:
        for tenant in registry.all():
            tid = tenant.tenant_id

            # Чистимо існуючі рядки tenant (щоб повторний запуск не дублював).
            for model in (CustomerRow, OrderRow, ManagerRow, OutcomeRow):
                session.execute(delete(model).where(model.tenant_id == tid))

            customers = src_customers.list_customers(tid)
            orders = src_orders.list_orders(tid)
            managers = src_managers.list_managers(tid)
            outcomes = src_outcomes.list_outcomes(tid)

            session.add_all(
                CustomerRow(
                    tenant_id=c.tenant_id,
                    customer_id=c.customer_id,
                    name=c.name,
                    phone=c.phone,
                    manager_id=c.manager_id,
                    typical_product=c.typical_product,
                    notes=c.notes,
                )
                for c in customers
            )
            session.add_all(
                OrderRow(
                    tenant_id=o.tenant_id,
                    order_id=o.order_id,
                    customer_id=o.customer_id,
                    order_date=o.order_date,
                    product=o.product,
                    amount=o.amount,
                )
                for o in orders
            )
            session.add_all(
                ManagerRow(
                    tenant_id=m.tenant_id,
                    manager_id=m.manager_id,
                    name=m.name,
                    chat_id=m.chat_id,
                    role=m.role.value,
                )
                for m in managers
            )
            session.add_all(
                OutcomeRow(
                    tenant_id=oc.tenant_id,
                    customer_id=oc.customer_id,
                    manager_id=oc.manager_id,
                    outcome=oc.outcome.value,
                    created_at=oc.created_at,
                    note=oc.note,
                )
                for oc in outcomes
            )

            print(
                f"{tid}: customers={len(customers)} orders={len(orders)} "
                f"managers={len(managers)} outcomes={len(outcomes)}"
            )

        session.commit()

    print("Міграцію завершено.")


if __name__ == "__main__":
    main()
