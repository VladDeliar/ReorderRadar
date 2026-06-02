"""Підключення до БД: engine + фабрика сесій.

Параметри `connect_args`/`poolclass` винесені назовні, щоб тести могли підставити
in-memory SQLite (StaticPool) замість реального Postgres.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.repositories.postgres.models import Base


class Database:
    def __init__(
        self,
        url: str,
        *,
        echo: bool = False,
        connect_args: dict[str, Any] | None = None,
        poolclass: Any | None = None,
    ) -> None:
        kwargs: dict[str, Any] = {"echo": echo, "future": True}
        if connect_args is not None:
            kwargs["connect_args"] = connect_args
        if poolclass is not None:
            kwargs["poolclass"] = poolclass
        self.engine = create_engine(url, **kwargs)
        self.session_factory = sessionmaker(self.engine, expire_on_commit=False)

    def create_all(self) -> None:
        Base.metadata.create_all(self.engine)

    def session(self) -> Session:
        return self.session_factory()
