"""Збірка та запуск Telegram-бота.

dev: long polling (`python -m app.bot.main`).
prod: webhook через FastAPI (див. app/api/main.py) — там використовується build_bot/build_dispatcher.
"""

from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand

from app.bot.handlers import callbacks, commands
from app.container import Container
from app.core.config import get_settings


def build_bot(token: str) -> Bot:
    return Bot(token=token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))


async def setup_bot_commands(bot: Bot) -> None:
    """Наповнює меню команд (синя кнопка Menu / список «/»)."""
    await bot.set_my_commands(
        [
            BotCommand(command="today", description="📋 Клієнти на сьогодні"),
            BotCommand(command="stats", description="📊 Зведення дня"),
            BotCommand(command="help", description="ℹ️ Допомога"),
            BotCommand(command="start", description="Головне меню"),
        ]
    )


def build_dispatcher(container: Container) -> Dispatcher:
    dp = Dispatcher()
    dp["container"] = container  # інжектиться в хендлери за іменем параметра
    dp.include_router(commands.router)
    dp.include_router(callbacks.router)
    return dp


async def run_polling() -> None:
    logging.basicConfig(level=logging.INFO)
    settings = get_settings()
    if not settings.bot_token:
        raise RuntimeError("BOT_TOKEN не заданий у .env")

    container = Container(settings)
    bot = build_bot(settings.bot_token)
    dp = build_dispatcher(container)

    await bot.delete_webhook(drop_pending_updates=True)
    await setup_bot_commands(bot)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(run_polling())
