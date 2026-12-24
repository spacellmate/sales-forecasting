import json
import secrets
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import jwt
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy.engine import URL

from app.config import ROOT, Settings
from app.factory import create_app


@pytest.fixture
def config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Settings:
    url = URL.create("sqlite", database=str(tmp_path / "test.db"))
    monkeypatch.setenv("DATABASE_URL", str(url))
    command.upgrade(Config(str(ROOT / "alembic.ini")), "head")
    return Settings(url, secrets.token_hex(32), secrets.token_urlsafe(18))


@pytest.fixture
def client(config: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(config)) as test_client:
        yield test_client


@pytest.fixture
def headers(client: TestClient, config: Settings) -> dict[str, str]:
    response = client.post(
        "/token", json={"username": config.admin_user, "password": config.admin_password}
    )
    assert response.status_code == 200
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def test_ready(client: TestClient) -> None:
    assert client.get("/health").json() == {"status": "ok"}
    info = client.get("/info")
    assert info.status_code == 200
    assert (info.json()["history_days"], info.json()["horizon_days"]) == (56, 28)
    assert client.get("/docs").status_code == 200
    assert client.get("/openapi.json").json()["paths"]["/history"]["delete"]["security"]
    assert client.get("/stats").json()["p50_ms"] is None


@pytest.mark.parametrize(
    ("case", "values"),
    [
        ("short_history", [1] * 55),
        ("long_history", [1] * 57),
        ("negative_revenue", [-1] * 56),
        ("bool_revenue", [True] * 56),
    ],
    ids=["short_history", "long_history", "negative_revenue", "bool_revenue"],
)
def test_validation(client: TestClient, case: str, values: list[int]) -> None:
    payload = {"last_date": "2024-12-02", "revenue": values}
    res = client.post("/forward", json=payload)
    assert res.status_code == 422, f"Кейс {case} должен возвращать 422"
    assert client.get("/stats").json()["errors"] == 1


def test_authentication(client: TestClient) -> None:
    assert client.delete("/history").status_code == 401
    assert client.get("/history", headers={"Authorization": "Bearer invalid"}).status_code == 401
    assert client.post("/token", json={"username": "admin", "password": "wrong"}).status_code == 401


@pytest.mark.parametrize("role,minutes,status", [("reader", 10, 403), ("admin", -1, 401)])
def test_permissions(
    client: TestClient, config: Settings, role: str, minutes: int, status: int
) -> None:
    now = datetime.now(UTC)
    token = jwt.encode(
        {
            "sub": config.admin_user,
            "role": role,
            "iss": "sales-forecast",
            "iat": now - timedelta(minutes=5),
            "exp": now + timedelta(minutes=minutes),
        },
        config.jwt_secret,
        algorithm="HS256",
    )
    assert (
        client.delete("/history", headers={"Authorization": "Bearer " + token}).status_code
        == status
    )


def _assert_model_forecast(values: list[float]) -> None:
    assert len(values) == 28, "Прогноз должен содержать 28 дней"
    assert values[:3] == pytest.approx([5600.62, 5685.96, 5614.74], abs=0.01)
    assert min(values) >= 0, "Прогноз содержит отрицательную выручку"


def test_forecast_history_and_stats(client: TestClient, headers: dict[str, str]) -> None:
    payload = json.loads((ROOT / "examples/request.json").read_text(encoding="utf-8"))
    result = client.post("/forward", json=payload)
    assert result.status_code == 200
    values = result.json()["forecast"]
    _assert_model_forecast(values)
    assert client.post("/forward", json={}).status_code == 422
    assert client.get("/history", headers=headers).json()[0]["forecast"] == values
    assert client.get("/history?offset=1", headers=headers).json() == []
    assert client.get("/history?limit=0", headers=headers).status_code == 422
    stats = client.get("/stats").json()
    assert (stats["calls"], stats["successful"], stats["errors"]) == (2, 1, 1)
    assert 0 <= stats["p50_ms"] <= stats["p95_ms"] <= stats["p99_ms"]
    assert client.delete("/history", headers=headers).json()["deleted"] == 1
    assert client.get("/history", headers=headers).json() == []
    assert client.get("/stats").json()["calls"] == 2



def test_history_date_filters(client: TestClient, headers: dict[str, str]) -> None:
    payload = json.loads((ROOT / "examples/request.json").read_text(encoding="utf-8"))
    assert client.post("/forward", json=payload).status_code == 200

    last_date = payload["last_date"]
    r = client.get(f"/history?date_from={last_date}&date_to={last_date}", headers=headers)
    assert r.status_code == 200
    assert len(r.json()) == 1

    r = client.get("/history?date_from=1900-01-01&date_to=1900-01-02", headers=headers)
    assert r.status_code == 200
    assert r.json() == []


def test_history_invalid_date_range(client: TestClient, headers: dict[str, str]) -> None:
    r = client.get("/history?date_from=2024-12-10&date_to=2024-12-01", headers=headers)
    assert r.status_code == 400


def test_history_invalid_date_format(client: TestClient, headers: dict[str, str]) -> None:
    r = client.get("/history?date_from=not-a-date", headers=headers)
    assert r.status_code == 422


def test_history_sorting(client: TestClient, headers: dict[str, str]) -> None:
    payload = json.loads((ROOT / "examples/request.json").read_text(encoding="utf-8"))
    assert client.post("/forward", json=payload).status_code == 200
    r = client.get("/history?sort_by=last_date&order=asc", headers=headers)
    assert r.status_code == 200
    dates = [item["last_date"] for item in r.json()]
    assert dates == sorted(dates)
