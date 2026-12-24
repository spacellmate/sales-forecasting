#!/usr/bin/env bash
set -Eeuo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."

diagnostics() {
    local code=$?
    trap - ERR
    printf '\nПроверка завершилась ошибкой. Состояние контейнеров:\n' >&2
    docker compose ps -a >&2 || true
    docker compose logs --no-color --tail=80 db migrate api >&2 || true
    exit "$code"
}
trap diagnostics ERR

if [[ ! -f .env ]]; then
    echo "Нет service/.env. Создайте его по шаблону .env.example." >&2
    exit 1
fi

docker info >/dev/null
docker compose config --quiet

echo "Сборка и запуск PostgreSQL, миграций и API..."
docker compose up -d --build

echo "Проверка готовности сервиса..."
docker compose exec -T api python - < scripts/check_ready.py

echo "Проверки пройдены. Swagger: http://127.0.0.1:8000/docs"
