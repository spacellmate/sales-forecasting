#!/usr/bin/env bash
set -Eeuo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."

PROJECT="mars-migrations-$(date +%s)-$$"

compose() {
    docker compose -p "$PROJECT" -f compose.yaml "$@"
}

cleanup() {
    local code=$?
    trap - EXIT

    if [[ "$code" -ne 0 ]]; then
        printf '\nОшибка проверки миграций. Диагностика:\n' >&2
        compose ps -a >&2 || true
        compose logs --no-color --tail=80 >&2 || true
    fi

    echo "Удаление временного окружения: $PROJECT"
    if ! compose down --volumes --remove-orphans; then
        echo "Не удалось полностью удалить временное окружение $PROJECT" >&2
        code=1
    fi

    exit "$code"
}

if [[ ! -f .env ]]; then
    echo "Нет service/.env. Заполните его по шаблону .env.example." >&2
    exit 1
fi

docker info >/dev/null
compose config --quiet
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

echo "Временное окружение: $PROJECT"
echo "Сборка образа проверки..."
compose build migrate

echo "Запуск отдельного PostgreSQL..."
compose up -d --wait --wait-timeout 90 db

compose run --rm --no-deps -T migrate python - <<'PY'
from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect

from app.config import ROOT, database_url
from app.db import Base

config = Config(str(ROOT / "alembic.ini"))
heads = set(ScriptDirectory.from_config(config).get_heads())
if not heads:
    raise RuntimeError("Не найдены миграции")

engine = create_engine(
    database_url(),
    connect_args={"connect_timeout": 5},
)


def verify(upgraded: bool) -> None:
    with engine.connect() as connection:
        inspector = inspect(connection)
        tables = set(inspector.get_table_names())
        revisions = set(
            MigrationContext.configure(connection).get_current_heads()
        )

        if upgraded:
            if revisions != heads:
                raise RuntimeError(
                    f"Ревизии {sorted(revisions)} != {sorted(heads)}"
                )

            for table in Base.metadata.sorted_tables:
                if table.name not in tables:
                    raise RuntimeError(f"Нет таблицы {table.name}")

                actual = {
                    column["name"]
                    for column in inspector.get_columns(table.name)
                }
                expected = set(table.columns.keys())
                if actual != expected:
                    raise RuntimeError(
                        f"Столбцы {table.name}: "
                        f"{sorted(actual)} != {sorted(expected)}"
                    )
        else:
            remaining = set(Base.metadata.tables) & tables
            if remaining or revisions:
                raise RuntimeError(
                    f"Схема не пустая: таблицы {sorted(remaining)}, "
                    f"ревизии {sorted(revisions)}"
                )


try:
    if engine.dialect.name != "postgresql":
        raise RuntimeError("Для проверки требуется PostgreSQL")

    verify(upgraded=False)
    print("OK: исходная база пустая", flush=True)

    command.upgrade(config, "head")
    verify(upgraded=True)
    print("OK: upgrade head — ревизии, таблицы и столбцы", flush=True)

    command.upgrade(config, "head")
    verify(upgraded=True)
    print("OK: повторный upgrade head", flush=True)

    command.downgrade(config, "base")
    verify(upgraded=False)
    print("OK: downgrade base — таблицы приложения удалены", flush=True)

    command.upgrade(config, "head")
    verify(upgraded=True)
    print("OK: повторное создание схемы после отката", flush=True)
finally:
    engine.dispose()
PY

echo "Все проверки миграций пройдены."
