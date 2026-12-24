from collections.abc import Iterator
from datetime import UTC, date, datetime

from fastapi import Request
from sqlalchemy import JSON, DateTime, String, create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker


class Base(DeclarativeBase):
    pass


class Prediction(Base):
    __tablename__ = "predictions"

    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )
    last_date: Mapped[date]
    model: Mapped[str] = mapped_column(String(64))
    forecast: Mapped[list[float]] = mapped_column(JSON)


class Call(Base):
    __tablename__ = "calls"

    id: Mapped[int] = mapped_column(primary_key=True)
    status: Mapped[int]
    elapsed_ms: Mapped[float]


class Database:
    def __init__(self, url: URL) -> None:
        self.engine = create_engine(url, pool_pre_ping=True)
        self.sessions = sessionmaker(self.engine, expire_on_commit=False)

    def record(self, status: int, elapsed_ms: float) -> None:
        with self.sessions.begin() as session:
            session.add(Call(status=status, elapsed_ms=elapsed_ms))


def get_session(request: Request) -> Iterator[Session]:
    database: Database = request.app.state.db
    with database.sessions() as session:
        yield session
