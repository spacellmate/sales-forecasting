from datetime import date, datetime, timedelta
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr

Amount = Annotated[float, Field(strict=True, ge=0, allow_inf_nan=False)]


class ForecastInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    last_date: date = Field(
        le=date.max - timedelta(days=28),
        description="Последний день истории продаж, ГГГГ-ММ-ДД",
    )
    revenue: list[Amount] = Field(
        min_length=56,
        max_length=56,
        description="Суммарная выручка Mars за 56 последовательных дней, от ранних к поздним",
    )


class Forecast(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime
    last_date: date
    model: str
    forecast: list[float] = Field(
        min_length=28,
        max_length=28,
        description="Прогноз выручки на следующие 28 дней, начиная с дня после last_date",
    )


class ServiceInfo(BaseModel):
    purpose: str
    model: str
    history_days: int
    horizon_days: int


class Health(BaseModel):
    status: Literal["ok"] = "ok"


class Login(BaseModel):
    username: str
    password: SecretStr


class Token(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int


class Removed(BaseModel):
    deleted: int


class Statistics(BaseModel):
    calls: int
    successful: int
    errors: int
    p50_ms: float | None
    p95_ms: float | None
    p99_ms: float | None
