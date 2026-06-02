"""Ініціалізація схеми PostgreSQL (і опційно демо-дані).

    python -m scripts.init_db          # створити таблиці
    python -m scripts.init_db --seed   # створити таблиці + засіяти demo-tenant
"""

from __future__ import annotations

import sys
from datetime import date, timedelta

from app.core.config import get_settings
from app.repositories.postgres.client import Database
from app.repositories.postgres.models import CustomerRow, ManagerRow, OrderRow


def _seed_demo(db: Database) -> None:
    today = date.today()
    with db.session() as s:
        s.add(
            ManagerRow(
                tenant_id="demo",
                manager_id="m1",
                name="Олег",
                chat_id=100000001,
                role="manager",
            )
        )
        # Клієнт із циклом ~14 днів, який уже прострочив.
        s.add(
            CustomerRow(
                tenant_id="demo",
                customer_id="c1",
                name="Іван Кава",
                manager_id="m1",
                typical_product="кава 1кг",
            )
        )
        for i, days_ago in enumerate((45, 31, 17)):
            s.add(
                OrderRow(
                    tenant_id="demo",
                    order_id=f"c1-{i}",
                    customer_id="c1",
                    order_date=today - timedelta(days=days_ago),
                    product="кава 1кг",
                )
            )
        s.commit()
    print("seeded demo tenant")


def main() -> None:
    settings = get_settings()
    db = Database(settings.database_url)
    db.create_all()
    print(f"tables created in {settings.database_url}")
    if "--seed" in sys.argv:
        _seed_demo(db)


if __name__ == "__main__":
    main()
