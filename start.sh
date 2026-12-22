#!/usr/bin/env bash
# Запускает базу, бэкенд и фронтенд. Ctrl+C останавливает бэкенд и фронтенд.
set -euo pipefail
cd "$(dirname "$0")"

docker start game_db_cont >/dev/null 2>&1 || (cd backend && docker compose up -d db)
docker image inspect sandbox-python >/dev/null 2>&1 ||
  docker build -t sandbox-python -f backend/app/services/Dockerfile.sandbox backend/app/services

[ -d backend/venv ] || python3 -m venv backend/venv
backend/venv/bin/pip install -q --disable-pip-version-check -r backend/requirements.txt
[ -d frontend/node_modules ] || (cd frontend && npm ci)

until docker exec game_db_cont pg_isready -q -U postgres; do sleep 1; done

(cd backend && exec venv/bin/python -m uvicorn app.main:app --reload --reload-dir app --port 8000) &
trap 'kill $! 2>/dev/null' EXIT
cd frontend && npm run dev
