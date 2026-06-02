"""Тести FastAPI-дашборда: ендпоінти підміняються in-memory фейками (без Sheets/мережі).

container будується на етапі імпорту app.api.main із реальних налаштувань, тож тут ми
перекриваємо його сервіси фейковими репозиторіями (cached_property зберігається в __dict__
інстанса — пряме присвоєння його перекриває). Це той самий прийом ізоляції, що й у tests/fakes.py.
"""

from __future__ import annotations

from datetime import date

import pytest
from fastapi.testclient import TestClient

from app.api.main import app, container
from app.core.domain.models import Customer, Manager, Order, Tenant
from app.core.services.activity_service import ActivityService
from app.core.services.analytics_service import AnalyticsService
from app.core.services.outreach_service import OutreachService
from app.core.services.reorder_service import ReorderService
from app.integrations.openai_client import OpenAIClient
from app.repositories.tenant_registry import TenantRegistry
from tests.fakes import (
    InMemoryCustomerRepository,
    InMemoryManagerRepository,
    InMemoryOrderRepository,
    InMemoryOutcomeRepository,
)


@pytest.fixture
def client() -> TestClient:
    customers = [Customer(tenant_id="demo", customer_id="c1", name="Клієнт А", phone="+380501112233",
                          manager_id="m1", typical_product="Вода 19л")]
    orders = [
        Order(tenant_id="demo", order_id="1", customer_id="c1", order_date=date(2026, 1, 1)),
        Order(tenant_id="demo", order_id="2", customer_id="c1", order_date=date(2026, 1, 15)),
    ]

    # Повна ізоляція від бекенду: усі репозиторії/сервіси container — фейки (цикл 14 днів → c1
    # прострочений станом на сьогодні). Не залежить від STORAGE_BACKEND (sheets/postgres).
    cust_repo = InMemoryCustomerRepository(customers)
    order_repo = InMemoryOrderRepository(orders)
    outcome_repo = InMemoryOutcomeRepository()
    mgr_repo = InMemoryManagerRepository(
        [Manager(tenant_id="demo", manager_id="m1", name="Олег", chat_id=1)]
    )

    container.registry = TenantRegistry([Tenant(tenant_id="demo", name="Demo", owner_chat_id=1)])
    container.customers = cust_repo
    container.orders = order_repo
    container.outcomes = outcome_repo
    container.managers = mgr_repo
    container.reorder = ReorderService(cust_repo, order_repo, overdue_factor=1.5)
    container.analytics = AnalyticsService(outcome_repo)
    container.outreach = OutreachService(OpenAIClient(""))  # без ключа → детермінований fallback
    container.activity = ActivityService(cust_repo, order_repo, outcome_repo)

    with TestClient(app) as c:
        yield c

    # Прибираємо перекриття, щоб не текло між тестами.
    for attr in (
        "registry", "customers", "orders", "outcomes", "managers",
        "reorder", "analytics", "outreach", "activity",
    ):
        container.__dict__.pop(attr, None)


def test_index_served(client: TestClient):
    res = client.get("/")
    assert res.status_code == 200
    assert "text/html" in res.headers["content-type"]
    assert "ReorderRadar" in res.text


def test_tenants_listed(client: TestClient):
    res = client.get("/tenants")
    assert res.status_code == 200
    assert res.json() == [{"tenant_id": "demo", "name": "Demo"}]


def test_overdue_has_customer(client: TestClient):
    res = client.get("/tenants/demo/overdue")
    assert res.status_code == 200
    ids = [oc["customer"]["customer_id"] for oc in res.json()]
    assert "c1" in ids


def test_script_returns_fallback_without_key(client: TestClient):
    res = client.get("/tenants/demo/customers/c1/script")
    assert res.status_code == 200
    assert "Клієнт А" in res.json()["script"]


def test_script_404_for_unknown_customer(client: TestClient):
    res = client.get("/tenants/demo/customers/nope/script")
    assert res.status_code == 404


def test_overdue_includes_manager_name(client: TestClient):
    res = client.get("/tenants/demo/overdue")
    assert res.status_code == 200
    assert res.json()[0]["manager_name"] == "Олег"


def test_customer_detail(client: TestClient):
    res = client.get("/tenants/demo/customers/c1")
    assert res.status_code == 200
    data = res.json()
    assert data["customer"]["name"] == "Клієнт А"
    assert data["manager_name"] == "Олег"
    assert data["reorder"]["orders_count"] == 2
    assert data["reorder"]["is_overdue"] is True


def test_record_reordered_adds_order_and_drops_overdue(client: TestClient):
    # Фіксуємо "відновив" -> має додатись свіже замовлення сьогодні.
    res = client.post("/tenants/demo/customers/c1/outcome", json={"outcome": "reordered"})
    assert res.status_code == 200

    detail = client.get("/tenants/demo/customers/c1").json()
    assert detail["reorder"]["orders_count"] == 3  # було 2 + сьогоднішнє
    assert detail["reorder"]["is_overdue"] is False  # останнє замовлення сьогодні -> у графіку

    # І клієнт зникає зі списку прострочених.
    assert client.get("/tenants/demo/overdue").json() == []


def test_record_outcome_invalid_value(client: TestClient):
    res = client.post("/tenants/demo/customers/c1/outcome", json={"outcome": "bogus"})
    assert res.status_code == 400
