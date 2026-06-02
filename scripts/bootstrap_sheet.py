"""Створює потрібні аркуші в Google-таблиці tenant'а і засіває демо-дані.

Ідемпотентно: якщо аркуш уже існує — пропускає його (дані не дублюються).

    python -m scripts.bootstrap_sheet demo
"""

from __future__ import annotations

import sys
from datetime import date, timedelta

from app.container import Container

TODAY = date.today()

HEADERS = {
    "customers": ["customer_id", "name", "phone", "manager_id", "typical_product", "notes"],
    "orders": ["order_id", "customer_id", "order_date", "product", "amount"],
    "managers": ["manager_id", "name", "chat_id", "role"],
    "outcomes": ["created_at", "customer_id", "manager_id", "outcome", "note"],
}

# (ім'я, типовий продукт, цикл у днях, к-ть замовлень, прострочений?)
_CUSTOMERS = [
    ("Іван Коваленко", "кава 1кг", 14, 4, True),
    ("Олена Шевченко", "вода 19л x5", 7, 6, True),
    ("ТОВ Світанок", "серветки", 30, 3, True),
    ("Андрій Бондар", "кава 1кг", 14, 5, False),
    ("Марія Ткаченко", "чай зелений", 21, 4, True),
    ("Кафе Затишок", "цукор 5кг", 10, 6, True),
    ("Петро Мельник", "вода 19л x3", 7, 5, False),
    ("Софія Кравченко", "стакани паперові", 30, 3, False),
    ("ФОП Гриценко", "кава 3кг", 14, 4, True),
    ("Наталя Бойко", "молоко 1л x12", 7, 6, True),
    ("Ресторан Лев", "серветки", 21, 4, False),
    ("Дмитро Савченко", "цукор 5кг", 30, 3, True),
    ("Юлія Поліщук", "чай чорний", 14, 5, False),
    ("Магазин Купуй", "вода 19л x10", 7, 6, True),
    ("Сергій Руденко", "кава 1кг", 21, 4, True),
]


def _seed_rows() -> tuple[list, list, list]:
    customers, orders, order_no = [], [], 0
    for i, (name, product, cycle, count, overdue) in enumerate(_CUSTOMERS, start=1):
        cid = f"c{i:02d}"
        customers.append([cid, name, f"+38050{1000000 + i}", "m1", product, ""])
        # Якщо прострочений — останнє замовлення було ~2 цикли тому; інакше — пів циклу тому.
        last_offset = cycle * 2 if overdue else cycle // 2
        for k in range(count):
            order_no += 1
            days_ago = last_offset + cycle * (count - 1 - k)
            orders.append(
                [f"o{order_no:03d}", cid, (TODAY - timedelta(days=days_ago)).isoformat(), product, ""]
            )
    managers = [["m1", "Менеджер Олег", "100000001", "manager"]]
    return customers, orders, managers


def main() -> None:
    tenant_id = sys.argv[1] if len(sys.argv) > 1 else "demo"
    container = Container()
    tenant = container.registry.get(tenant_id)
    if tenant is None:
        raise SystemExit(f"tenant {tenant_id!r} немає в tenants.yaml")

    spreadsheet = container._sheets._spreadsheet(tenant.spreadsheet_id)
    existing = {w.title for w in spreadsheet.worksheets()}
    customers, orders, managers = _seed_rows()
    seed = {"customers": customers, "orders": orders, "managers": managers, "outcomes": []}

    for name, header in HEADERS.items():
        if name in existing:
            print(f"= {name}: вже існує, пропускаю")
            continue
        ws = spreadsheet.add_worksheet(title=name, rows=200, cols=len(header))
        ws.append_row(header, value_input_option="USER_ENTERED")
        if seed[name]:
            ws.append_rows(seed[name], value_input_option="USER_ENTERED")
        print(f"+ {name}: створено, рядків даних — {len(seed[name])}")

    print("Готово. Тепер: python -m scripts.inspect_tenant", tenant_id)


if __name__ == "__main__":
    main()
