"""Разовий діагностичний скрипт: читає дані tenant із реального Google Sheets.

Перевірка шару даних end-to-end (крок 2 з README → Verification):
    python -m scripts.inspect_tenant demo
"""

from __future__ import annotations

import sys

from app.container import Container


def main() -> None:
    tenant_id = sys.argv[1] if len(sys.argv) > 1 else "demo"
    container = Container()

    tenant = container.registry.get(tenant_id)
    if tenant is None:
        raise SystemExit(f"tenant {tenant_id!r} немає в {container.settings.tenants_config_file}")

    customers = container.customers.list_customers(tenant_id)
    orders = container.orders.list_orders(tenant_id)
    overdue = container.reorder.overdue_today(tenant_id)

    print(f"Tenant: {tenant.name} ({tenant_id})")
    print(f"  Клієнтів: {len(customers)} | Замовлень: {len(orders)}")
    print(f"  Прострочили сьогодні: {len(overdue)}")
    for oc in overdue:
        print(
            f"   - {oc.customer.name}: {oc.days_since_last} дн. "
            f"(цикл ~{oc.avg_interval_days:.0f}, прострочено на {oc.overdue_by_days})"
        )


if __name__ == "__main__":
    main()
