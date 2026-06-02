"""Наповнює таблицю демо-активністю, щоб бачити повний робочий процес.

Що робить:
  1. Перепризначає всіх клієнтів на вказаного менеджера (за замовчуванням m2),
     щоб /today показував список саме йому.
  2. Імітує сьогоднішні дзвінки: для частини прострочених додає outcome
     "відновив" + свіже замовлення сьогодні (клієнт зникає зі списку — цикл замкнувся),
     для інших — "зв'язався"/"відмовив".

Запуск (бот можна не перезапускати — він читає таблицю наживо):
    python -m scripts.seed_demo_activity        # менеджер m2
    python -m scripts.seed_demo_activity m1
"""

from __future__ import annotations

import sys
from datetime import date, datetime

from app.container import Container
from app.core.domain.models import ContactOutcome, OutcomeType


def main() -> None:
    target = sys.argv[1] if len(sys.argv) > 1 else "m2"
    c = Container()
    tenant = c.registry.get("demo")
    if tenant is None:
        raise SystemExit("tenant 'demo' немає в tenants.yaml")

    sp = c._sheets._spreadsheet(tenant.spreadsheet_id)

    # 1) Перепризначити всіх клієнтів на target (колонка D = manager_id)
    ws_customers = sp.worksheet("customers")
    rows = ws_customers.get_all_values()
    data_count = len(rows) - 1
    ws_customers.update(
        range_name=f"D2:D{data_count + 1}",
        values=[[target] for _ in range(data_count)],
    )
    print(f"reassigned {data_count} customers -> {target}")

    overdue = c.reorder.overdue_today("demo")
    print(f"overdue before: {len(overdue)}")

    now = datetime.now()
    today = date.today()
    ws_orders = sp.worksheet("orders")
    next_order = len(ws_orders.get_all_values())  # для унікального order_id

    reordered = overdue[:3]
    contacted = overdue[3:5]
    declined = overdue[5:6]

    # "Відновив" -> outcome + свіже замовлення сьогодні (клієнт виходить зі списку)
    for oc in reordered:
        next_order += 1
        ws_orders.append_row(
            [
                f"o{next_order:03d}",
                oc.customer.customer_id,
                today.isoformat(),
                oc.customer.typical_product or "",
                "",
            ],
            value_input_option="USER_ENTERED",
        )
        c.outcomes.add_outcome(
            ContactOutcome(
                tenant_id="demo",
                customer_id=oc.customer.customer_id,
                manager_id=target,
                outcome=OutcomeType.REORDERED,
                created_at=now,
                note="демо",
            )
        )

    for oc in contacted:
        c.outcomes.add_outcome(
            ContactOutcome(
                tenant_id="demo",
                customer_id=oc.customer.customer_id,
                manager_id=target,
                outcome=OutcomeType.CONTACTED,
                created_at=now,
                note="демо",
            )
        )

    for oc in declined:
        c.outcomes.add_outcome(
            ContactOutcome(
                tenant_id="demo",
                customer_id=oc.customer.customer_id,
                manager_id=target,
                outcome=OutcomeType.DECLINED,
                created_at=now,
                note="демо",
            )
        )

    overdue_after = c.reorder.overdue_today("demo")
    stats = c.analytics.daily_stats("demo")
    print(
        f"outcomes: reordered={len(reordered)} contacted={len(contacted)} declined={len(declined)}"
    )
    print(f"overdue after: {len(overdue_after)}")
    print(
        f"stats today -> contacts={stats.contacts} reordered={stats.reordered} "
        f"declined={stats.declined} conversion={stats.conversion}"
    )


if __name__ == "__main__":
    main()
