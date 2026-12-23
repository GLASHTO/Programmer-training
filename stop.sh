#!/usr/bin/env bash
# Останавливает бэкенд и фронтенд. С ключом --db останавливает и базу (данные сохраняются).
set -euo pipefail
cd "$(dirname "$0")"
root=$(pwd -P)

case "${1:-}" in
  "" | --db) ;;
  *) echo "Использование: ./stop.sh [--db]" >&2; exit 2 ;;
esac

# Берём только процессы, запущенные из папок этого проекта: чужие серверы не трогаем
find_pids() { # папка, шаблон команды
  local pid
  for pid in $(pgrep -u "$(id -u)" -f -- "$2" || true); do
    if [ "$(readlink "/proc/$pid/cwd" 2>/dev/null)" = "$root/$1" ]; then echo "$pid"; fi
  done
}

stop() { # название, папка, шаблон команды
  local pids
  pids=$(find_pids "$2" "$3")
  if [ -z "$pids" ]; then echo "$1: не запущен"; return; fi

  kill $pids 2>/dev/null || true
  for _ in {1..50}; do
    pids=$(find_pids "$2" "$3")
    if [ -z "$pids" ]; then echo "$1: остановлен"; return; fi
    sleep 0.2
  done
  kill -9 $pids 2>/dev/null || true
  echo "$1: не ответил за 10 секунд, остановлен принудительно"
}

# multiprocessing — рабочий процесс, который создаёт uvicorn --reload
stop "Бэкенд" backend 'uvicorn app\.main:app|multiprocessing\.(spawn|resource_tracker)'
stop "Фронтенд" frontend 'node_modules/\.bin/vite|npm run dev'

if [ "${1:-}" = --db ]; then
  if [ -n "$(docker ps -q --filter name='^game_db_cont$')" ]; then
    docker stop game_db_cont >/dev/null
    echo "База: остановлена"
  else
    echo "База: не запущена"
  fi
fi
