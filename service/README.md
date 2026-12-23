# Прогноз выручки Mars

Сервис берёт выручку по всем магазинам за 56 дней и даёт прогноз на следующие 28 дней.

## Запуск

Запускаю Docker. В папке с `compose.yaml` копирую `.env.example` в `.env`. Задаю разные значения для `POSTGRES_PASSWORD`, `ADMIN_PASSWORD` (от 12 символов) и `JWT_SECRET` (от 32 символов).

```bash
docker compose up -d --build
```

Сначала запускается PostgreSQL, затем Alembic применяет миграции. После этого поднимается API и можно открыть [Swagger на порту 8000](http://127.0.0.1:8000/docs).

Останавливаю сервис командой `docker compose down`. Данные остаются в томе `db_data`.

## Запросы

Прогноз запрашиваю из той же папки.

```bash
curl http://127.0.0.1:8000/forward --json "@examples/request.json"
```

В `revenue` передаю 56 сумм по дням от старых к новым. В `last_date` указываю дату последней суммы. Прогноз начинается со следующего дня.

- `GET /info` — описание модели.
- `GET /health` — готовность сервиса и базы.
- `GET /stats` — число запросов, ошибки и время ответа.
- `GET /history` — история прогнозов, `DELETE /history` — её очистка.

Для истории нужен токен. В Swagger передаю логин и пароль из `.env` через `POST /token`. Копирую `access_token` в **Authorize**. Токен действует 30 минут.

## Модель

На [данных за 2023–2024 годы](https://www.kaggle.com/datasets/ssssws/chocolate-sales-dataset-2023-2024) сравнил LSTM и GRU. По результатам валидации выбрал LSTM с 16 скрытыми нейронами. Веса лежат в `models/lstm.npz`.

На тесте дневной WAPE у LSTM составил 6,64%, у прогноза по среднему за 28 дней — 6,70%. Разница небольшая.

## Локальная проверка

Проверяю в виртуальном окружении с Python 3.13. Команды запускаю из папки сервиса.

```bash
python -m pip install -e ".[dev]"
ruff check .
mypy
python -m pytest -q
```

Без Docker оставляю тот же `.env`. По умолчанию база локальная — SQLite в `forecast.db`.

```bash
python -m alembic upgrade head
python -m uvicorn app.main:app --port 8000
```
