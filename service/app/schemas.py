from datetime import date, datetime, timedelta
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr

HISTORY_DAYS = 56
HORIZON_DAYS = 28

Amount = Annotated[float, Field(strict=True, ge=0, allow_inf_nan=False)]


class ForecastInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    last_date: date = Field(
        le=date.max - timedelta(days=HORIZON_DAYS),
        description="Последний день истории продаж, ГГГГ-ММ-ДД",
    )
    revenue: list[Amount] = Field(
        min_length=HISTORY_DAYS,
        max_length=HISTORY_DAYS,
        description=f"Суммарная выручка Mars за {HISTORY_DAYS} последовательных дней, от ранних к поздним",
    )


class Forecast(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    last_date: date
    model: str
    forecast: list[float] = Field(
        min_length=HORIZON_DAYS,
        max_length=HORIZON_DAYS,
        description=f"Прогноз выручки на следующие {HORIZON_DAYS} дней, начиная с дня после last_date",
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
