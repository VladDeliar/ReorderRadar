# ReorderRadar

Telegram-бот + backend для **контролю повторних замовлень** у B2B-дистрибуції.
Бот щодня визначає, які клієнти «прострочили» очікуване повторне замовлення, надсилає
менеджеру список на сьогодні з персоналізованим (OpenAI) скриптом дзвінка, фіксує результати
контактів і ввечері шле власнику коротку аналітику. Multi-tenant з першого дня.

> Pet-проєкт під стек: **Python · aiogram · FastAPI · OpenAI · Google Sheets · APScheduler · Docker**.

## Архітектура

Головний принцип: **бізнес-логіка (`app/core`) не знає ні про Sheets, ні про Telegram, ні про
OpenAI** — вона працює лише через інтерфейси репозиторіїв. Конкретне сховище обирається в одному
місці (`app/container.py`), тож перехід Sheets → PostgreSQL = заміна реалізації без зміни логіки.

```
Telegram (aiogram)  ─┐
FastAPI (webhook/REST)├─►  Container  ─►  Services (core)  ─►  Repositories (interface)
APScheduler          ─┘     (DI root)      reorder/outreach/      │
                                           analytics              ├─ Sheets (зараз)
                                                                  └─ Postgres (потім)
```

| Шар | Де | Що |
|-----|----|----|
| Домен | `app/core/domain` | моделі + чистий детектор прострочень (`reorder.py`) |
| Сервіси | `app/core/services` | reorder / outreach (OpenAI) / analytics |
| Інтерфейси даних | `app/repositories/base.py` | абстрактні репозиторії |
| Sheets-адаптери | `app/repositories/sheets` | реалізація на gspread |
| Postgres-адаптери | `app/repositories/postgres` | та сама реалізація на SQLAlchemy |
| DI root | `app/container.py` | **єдина** точка вибору сховища |
| Бот | `app/bot` | `/start`, `/today`, інлайн-кнопки |
| API | `app/api/main.py` | health, webhook, REST під дашборд |
| Scheduler | `app/scheduler` | ранкова розсилка, вечірнє summary |

## Структура Google-таблиці (на tenant)

| Аркуш | Колонки |
|-------|---------|
| `customers` | customer_id, name, phone, manager_id, typical_product, notes |
| `orders` | order_id, customer_id, order_date (YYYY-MM-DD), product, amount |
| `managers` | manager_id, name, chat_id, role (owner\|manager) |
| `outcomes` | created_at, customer_id, manager_id, outcome, note |

## Запуск (dev)

```bash
python -m venv .venv && .venv\Scripts\activate     # Windows
pip install -r requirements.txt

copy .env.example .env                              # заповни BOT_TOKEN, OPENAI_API_KEY, ...
copy tenants.example.yaml tenants.yaml             # вкажи spreadsheet_id і chat_id
# поклади credentials.json (сервісний акаунт GCP) у корінь і розшар таблицю на його email

pytest                                              # юніт-тести ядра
python -m scripts.inspect_tenant demo               # перевірка читання з реального Sheets
python -m app.bot.main                              # бот у режимі long polling
python -m app.scheduler.runner --run-now            # форсований прогін розсилок (для перевірки)
```

## Запуск (Docker)

```bash
docker compose up --build      # bot (polling) + api (:8000) + scheduler
curl http://localhost:8000/health
```

Для prod-webhook: у `.env` постав `USE_WEBHOOK=true` і `WEBHOOK_BASE_URL`, вимкни сервіс `bot`
(webhook і polling несумісні), апдейти йтимуть на `POST /telegram/webhook`.

## Verification (end-to-end)

1. `pytest` — детектор прострочень зелений (логіка ізольована від I/O).
2. `python -m scripts.inspect_tenant demo` — читає клієнтів/замовлення/прострочених з реального Sheets.
3. Бот: `/start` і `/today`; кнопка результату пише `outcome` у Sheets; кнопка «Скрипт дзвінка» — текст OpenAI (або fallback без ключа).
4. `python -m app.scheduler.runner --run-now` — менеджер отримує список, власник — summary.
5. `docker compose up` — `GET /health` = 200.

## Перемикання сховища Sheets ↔ Postgres

Обидві реалізації задовольняють однакові інтерфейси (`app/repositories/base.py`). Перехід —
це **один рядок** у `.env`; жоден сервіс, бот чи scheduler не змінюються (див. `app/container.py`).

```bash
# .env
STORAGE_BACKEND=postgres
DATABASE_URL=postgresql+psycopg://reorder:reorder@localhost:5432/reorderradar

docker compose up -d db                 # підняти Postgres
python -m scripts.init_db --seed        # створити таблиці + demo-дані
python -m app.bot.main                  # той самий бот, тепер поверх Postgres
```

Доведено тестами на in-memory SQLite (`tests/test_postgres_repos.py`): та сама
`ReorderService`/`AnalyticsService` працює поверх Postgres-репозиторіїв без змін.

## Roadmap

MVP побудовано фазами (Тиждень 0–6) + Postgres-адаптер як демонстрація того, що бізнес-логіка
не залежить від сховища. Далі: веб-дашборд поверх готових REST-ендпоінтів (`/tenants/{id}/...`).
