"""Обгортка над OpenAI API.

Свідомо стійка до збоїв: таймаут, обмежені retry, ліміт токенів. Якщо ключа немає або
сервіс недоступний — метод повертає None, а викликач підставляє fallback-текст. Бот ніколи
не падає через OpenAI.
"""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


class OpenAIClient:
    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4o-mini",
        timeout: float = 20.0,
        max_retries: int = 2,
    ) -> None:
        self._model = model
        self._client = None
        if api_key.strip():
            from openai import AsyncOpenAI  # локальний імпорт: не потрібен, якщо ключа немає

            self._client = AsyncOpenAI(
                api_key=api_key, timeout=timeout, max_retries=max_retries
            )

    @property
    def enabled(self) -> bool:
        return self._client is not None

    async def complete(self, system: str, user: str, max_tokens: int = 300) -> str | None:
        """Повертає згенерований текст або None при будь-якій помилці/відсутності ключа."""
        if self._client is None:
            return None
        try:
            response = await self._client.chat.completions.create(
                model=self._model,
                max_tokens=max_tokens,
                temperature=0.7,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            )
            return (response.choices[0].message.content or "").strip() or None
        except Exception:  # мережа/квота/таймаут — деградуємо до fallback
            logger.exception("OpenAI запит не вдався, використовую fallback")
            return None
