import json
from time import monotonic, sleep
from urllib.error import URLError
from urllib.request import urlopen

from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect

from app.config import ROOT, database_url


def get_json(path: str) -> object:
    with urlopen(f"http://127.0.0.1:8000{path}", timeout=3) as response:
        return json.load(response)


def main() -> None:
    deadline = monotonic() + 120
    last_error = "нет ответа"

    while monotonic() < deadline:
        try:
            if get_json("/health") == {"status": "ok"}:
                break
            last_error = "неожиданный ответ /health"
        except (URLError, TimeoutError, OSError, ValueError) as exc:
            last_error = str(exc)
        sleep(2)
    else:
        raise RuntimeError(f"API не готов за 120 секунд: {last_error}")

    print("OK: /health — API и таблицы базы доступны", flush=True)

    info = get_json("/info")
    if not isinstance(info, dict):
        raise RuntimeError("/info вернул не объект")

    if (info.get("history_days"), info.get("horizon_days")) != (56, 28):
        raise RuntimeError(f"Неожиданные параметры модели: {info}")

    print("OK: /info — история 56 дней, прогноз 28 дней", flush=True)

    config = Config(str(ROOT / "alembic.ini"))
    expected = set(ScriptDirectory.from_config(config).get_heads())
    if not expected:
        raise RuntimeError("Не найдены файлы миграций")

    engine = create_engine(
        database_url(),
        connect_args={"connect_timeout": 5},
    )
    try:
        if engine.dialect.name != "postgresql":
            raise RuntimeError("В Docker ожидалась PostgreSQL")

        with engine.connect() as connection:
            current = set(
                MigrationContext.configure(connection).get_current_heads()
            )
            if current != expected:
                raise RuntimeError(
                    f"Миграции не актуальны: применены {sorted(current)}, "
                    f"ожидаются {sorted(expected)}"
                )

            tables = set(inspect(connection).get_table_names())
            missing = {"predictions", "calls", "alembic_version"} - tables
            if missing:
                raise RuntimeError(f"Отсутствуют таблицы: {sorted(missing)}")
    finally:
        engine.dispose()

    print(
        f"OK: PostgreSQL, таблицы и миграции {sorted(current)}",
        flush=True,
    )


if __name__ == "__main__":
    main()
