import numpy as np
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db import Call, Prediction
from app.model import SalesModel
from app.schemas import ForecastInput, Statistics


def predict(session: Session, model: SalesModel, data: ForecastInput) -> Prediction:
    row = Prediction(
        model=model.name, last_date=data.last_date, forecast=model.predict(data.revenue)
    )
    session.add(row)
    session.commit()
    return row


def history(session: Session, limit: int, offset: int) -> list[Prediction]:
    query = select(Prediction).order_by(Prediction.id.desc()).limit(limit).offset(offset)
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
