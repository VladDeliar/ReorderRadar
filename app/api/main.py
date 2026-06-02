"""FastAPI: health-check, Telegram webhook (prod) і REST-заготовки під майбутній дашборд.

Бот будується лише якщо заданий BOT_TOKEN — інакше API все одно піднімається (health + REST),
а webhook повертає 503. Так сервіс не падає в dev без токена.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.container import Container
from app.core.config import get_settings
from app.core.domain.models import OutcomeType
from app.core.domain.reorder import average_interval, detect_overdue


class OutcomeIn(BaseModel):
    outcome: str  # contacted | reordered | declined

logger = logging.getLogger(__name__)

WEBHOOK_PATH = "/telegram/webhook"

settings = get_settings()
container = Container(settings)

# Бот/диспетчер опціональні: без токена лишаємо None.
_bot = None
_dp = None
if settings.bot_token:
    from app.bot.main import build_bot, build_dispatcher

    _bot = build_bot(settings.bot_token)
    _dp = build_dispatcher(container)


@asynccontextmanager
async def lifespan(_: FastAPI):
    if _bot and settings.use_webhook and settings.webhook_base_url:
        await _bot.set_webhook(
            settings.webhook_base_url.rstrip("/") + WEBHOOK_PATH,
            secret_token=settings.webhook_secret,
            drop_pending_updates=True,
        )
        logger.info("Webhook встановлено: %s", settings.webhook_base_url + WEBHOOK_PATH)
    yield
    if _bot:
        await _bot.session.close()


app = FastAPI(title="ReorderRadar API", lifespan=lifespan)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post(WEBHOOK_PATH)
async def telegram_webhook(request: Request) -> Response:
    if _bot is None or _dp is None:
        return Response(status_code=503)
    if request.headers.get("X-Telegram-Bot-Api-Secret-Token") != settings.webhook_secret:
        return Response(status_code=403)

    from aiogram.types import Update

    update = Update.model_validate(await request.json(), context={"bot": _bot})
    await _dp.feed_update(_bot, update)
    return Response(status_code=200)


# --- REST під веб-дашборд (read-only) ---


@app.get("/tenants")
async def tenants() -> list[dict]:
    """Список tenant'ів для випадайки дашборда."""
    return [{"tenant_id": t.tenant_id, "name": t.name} for t in container.registry.all()]


@app.get("/tenants/{tenant_id}/managers")
async def managers(tenant_id: str) -> list[dict]:
    """Список менеджерів tenant'а для фільтра на дашборді."""
    return [
        {"manager_id": m.manager_id, "name": m.name}
        for m in container.managers.list_managers(tenant_id)
    ]


@app.get("/tenants/{tenant_id}/overdue")
async def overdue(tenant_id: str, manager_id: str | None = None) -> list[dict]:
    # Резолв manager_id -> реальне ім'я з аркуша managers (дашборд показує ім'я, не id).
    names = {m.manager_id: m.name for m in container.managers.list_managers(tenant_id)}
    # Якщо передано manager_id — лише його клієнти (мірорить ReorderService.overdue_for_manager).
    items = (
        container.reorder.overdue_for_manager(tenant_id, manager_id)
        if manager_id
        else container.reorder.overdue_today(tenant_id)
    )
    rows: list[dict] = []
    for oc in items:
        row = oc.model_dump(mode="json")
        mid = oc.customer.manager_id
        row["manager_name"] = names.get(mid) or mid or ""
        rows.append(row)
    return rows


@app.get("/tenants/{tenant_id}/stats")
async def stats(tenant_id: str) -> dict:
    return container.analytics.daily_stats(tenant_id).model_dump(mode="json")


@app.get("/tenants/{tenant_id}/customers/{customer_id}/script")
async def call_script(tenant_id: str, customer_id: str) -> Response:
    """Персоналізований скрипт дзвінка (OpenAI або детермінований fallback без ключа)."""
    oc = next(
        (x for x in container.reorder.overdue_today(tenant_id) if x.customer.customer_id == customer_id),
        None,
    )
    if oc is None:
        return JSONResponse(status_code=404, content={"detail": "overdue customer not found"})
    return JSONResponse(content={"script": await container.outreach.call_script(oc)})


@app.get("/tenants/{tenant_id}/customers/{customer_id}")
async def customer_detail(tenant_id: str, customer_id: str) -> Response:
    """Картка клієнта: профіль, історія замовлень, цикл/прострочення, журнал контактів."""
    customer = container.customers.get_customer(tenant_id, customer_id)
    if customer is None:
        return JSONResponse(status_code=404, content={"detail": "customer not found"})

    orders = sorted(
        container.orders.list_orders_for_customer(tenant_id, customer_id),
        key=lambda o: o.order_date,
        reverse=True,
    )
    names = {m.manager_id: m.name for m in container.managers.list_managers(tenant_id)}
    outcomes = sorted(
        (o for o in container.outcomes.list_outcomes(tenant_id) if o.customer_id == customer_id),
        key=lambda o: o.created_at,
        reverse=True,
    )

    today = date.today()
    dates = [o.order_date for o in orders]
    last = max(dates) if dates else None
    avg = average_interval(dates)
    overdue = detect_overdue(customer, orders, today, container.settings.overdue_factor)

    return JSONResponse(
        content={
            "customer": customer.model_dump(mode="json"),
            "manager_name": names.get(customer.manager_id) or customer.manager_id or "",
            "orders": [o.model_dump(mode="json") for o in orders],
            "reorder": {
                "avg_interval_days": round(avg, 1) if avg is not None else None,
                "last_order_date": last.isoformat() if last else None,
                "days_since_last": (today - last).days if last else None,
                "is_overdue": overdue is not None,
                "overdue_by_days": overdue.overdue_by_days if overdue else None,
                "orders_count": len(orders),
            },
            "outcomes": [
                {
                    "created_at": o.created_at.isoformat(),
                    "outcome": o.outcome.value,
                    "note": o.note,
                }
                for o in outcomes
            ],
        }
    )


@app.post("/tenants/{tenant_id}/customers/{customer_id}/outcome")
async def record_outcome(tenant_id: str, customer_id: str, body: OutcomeIn) -> Response:
    """Фіксує результат контакту з дашборда. Для 'reordered' додасться свіже замовлення."""
    customer = container.customers.get_customer(tenant_id, customer_id)
    if customer is None:
        return JSONResponse(status_code=404, content={"detail": "customer not found"})
    try:
        outcome = OutcomeType(body.outcome)
    except ValueError:
        return JSONResponse(status_code=400, content={"detail": "invalid outcome"})

    # Менеджер на дашборді не автентифікований — приписуємо дію закріпленому за клієнтом.
    manager_id = customer.manager_id or "dashboard"
    container.activity.record_outcome(tenant_id, customer_id, manager_id, outcome)
    return JSONResponse(content={"ok": True})


# --- Статичний дашборд (той самий origin → CORS не потрібен) ---

STATIC_DIR = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")
