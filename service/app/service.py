import numpy as np
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from datetime import date

from app.db import Call, Prediction
from app.model import SalesModel
from app.schemas import ForecastInput, Statistics


def predict(session: Session, model: SalesModel, data: ForecastInput) -> Prediction:
    forecast = model.predict(data.revenue)
    row = Prediction(
        model=model.name,
        last_date=data.last_date,
        forecast=forecast,
    )
    session.add(row)
    session.commit()
    return row


def history(
    session: Session,
    limit: int,
    offset: int,
    date_from: date | None = None,
    date_to: date | None = None,
    sort_by: str = "id",
    order: str = "desc",
) -> list[Prediction]:
    query = select(Prediction)

    if date_from is not None:
        query = query.where(Prediction.last_date >= date_from)
    if date_to is not None:
        query = query.where(Prediction.last_date <= date_to)

    sort_column = {
        "id": Prediction.id,
        "created_at": Prediction.created_at,
        "last_date": Prediction.last_date,
    }.get(sort_by, Prediction.id)

    query = query.order_by(sort_column.asc() if order == "asc" else sort_column.desc())
    query = query.limit(limit).offset(offset)
    return list(session.scalars(query))


def clear_history(session: Session) -> int:
    deleted = session.execute(delete(Prediction).returning(Prediction.id))
    count = len(deleted.all())
    session.commit()
    return count


def statistics(session: Session) -> Statistics:
    rows = session.execute(select(Call.status, Call.elapsed_ms)).all()
    ok = sum(200 <= row.status < 300 for row in rows)
    if not rows:
        return Statistics(calls=0, successful=0, errors=0, p50_ms=None, p95_ms=None, p99_ms=None)
    latency = [row.elapsed_ms for row in rows]
    p50, p95, p99 = np.quantile(latency, [0.5, 0.95, 0.99])
    return Statistics(
        calls=len(rows),
        successful=ok,
        errors=len(rows) - ok,
        p50_ms=round(float(p50), 3),
        p95_ms=round(float(p95), 3),
        p99_ms=round(float(p99), 3),
    )
