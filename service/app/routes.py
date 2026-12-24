from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app import service
from app.auth import Config, issue_token, require_admin
from app.db import Call, Prediction, get_session
from app.model import SalesModel
from app.schemas import (
    Forecast,
    ForecastInput,
    Health,
    Login,
    Removed,
    ServiceInfo,
    Statistics,
    Token,
)

router = APIRouter()
DB = Annotated[Session, Depends(get_session)]
admin = [Depends(require_admin)]
auth_errors: dict[int | str, dict[str, str]] = {
    401: {"description": "Нужен токен"},
    403: {"description": "Недостаточно прав"},
}


@router.get("/info", summary="Модель и назначение сервиса")
def info() -> ServiceInfo:
    return ServiceInfo(
        purpose="Прогноз суммарной дневной выручки Mars по всем магазинам",
        model=SalesModel.name,
        history_days=56,
        horizon_days=28,
    )


@router.get(
    "/health", summary="Готовность сервиса", responses={503: {"description": "База недоступна"}}
)
def health(session: DB) -> Health:
    try:
        session.execute(select(Prediction.id).limit(1))
        session.execute(select(Call.id).limit(1))
    except SQLAlchemyError as exc:
        raise HTTPException(503, "База или её схема недоступны") from exc
    return Health()


@router.post(
    "/token", summary="Выпуск токена на 30 минут", responses={401: {"description": "Ошибка входа"}}
)
def token(login: Login, config: Config) -> Token:
    return issue_token(login, config)


@router.post("/forward", summary="Прогноз выручки на 28 дней")
def forward(data: ForecastInput, request: Request, session: DB) -> Forecast:
    model: SalesModel = request.app.state.model
    return Forecast.model_validate(service.predict(session, model, data))


@router.get("/history", dependencies=admin, summary="Последние прогнозы", responses=auth_errors)
def history(
    session: DB,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
    date_from: date | None = None,
    date_to: date | None = None,
    sort_by: Literal["id", "created_at", "last_date"] = "id",
    order: Literal["asc", "desc"] = "desc",
) -> list[Forecast]:
    if date_from and date_to and date_from > date_to:
        raise HTTPException(status_code=400, detail="date_from must be <= date_to")
    rows = service.history(
        session, limit, offset,
        date_from=date_from, date_to=date_to,
        sort_by=sort_by, order=order,
    )
    return [Forecast.model_validate(row) for row in rows]


@router.delete("/history", dependencies=admin, summary="Очистка прогнозов", responses=auth_errors)
def clear(session: DB) -> Removed:
    return Removed(deleted=service.clear_history(session))


@router.get("/stats", summary="Статистика запросов к POST /forward")
def stats(session: DB) -> Statistics:
    return service.statistics(session)
