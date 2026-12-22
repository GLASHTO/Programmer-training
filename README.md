# Code Battle Arena

Соревнования по программированию на Python: задачи с автопроверкой, гонки в комнатах, рейтинг и команды.

| Часть | Технологии |
| --- | --- |
| `frontend/` | React 19, Vite, CodeMirror |
| `backend/` | FastAPI, SQLAlchemy, WebSocket |
| База | PostgreSQL 15 в Docker |
| Песочница | Docker: без сети, 128 МБ памяти, 5 секунд на запуск |
| `desktop/` | Electron-приложение, с сайтом не связано |

## Запуск

Нужны Docker, Python 3.13 и Node.js 20.19+.

```bash
./start.sh
```

Сайт откроется на http://localhost:3000, документация API — на http://localhost:8000/docs.

<details>
<summary>То же самое вручную</summary>

```bash
# База
cd backend && docker compose up -d db

# Образ песочницы (один раз)
docker build -t sandbox-python -f app/services/Dockerfile.sandbox app/services

# Бэкенд
python3.13 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Фронтенд, в другом терминале
cd frontend && npm ci && npm run dev
```
</details>

## Служебные команды

Из папки `backend/` с активированным окружением:

```bash
python -m app.cli seed                    # добавить 10 стартовых задач
python -m app.cli make-admin <имя>        # открыть пользователю /admin
python -m app.cli reset-password <имя>    # задать новый пароль тому, кто его забыл
```

Задачи добавляют в админке: http://localhost:3000/admin. Время на задачу указывается в секундах,
ответ сравнивается с выводом программы без учёта пробелов в конце строк.

## Настройки

Переменные перечислены в `backend/.env.example`; скопируйте его в `backend/.env`. Если `SECRET_KEY`
не задан, он создаётся сам и хранится в `backend/.secret_key` (в git не попадает).

## Как устроены гонки

1. Организатор выбирает задачи и время, получает код комнаты.
2. Участники входят по коду или ссылке, организатор даёт старт.
3. Задачи идут по порядку. Гонка кончается, когда кто-то решил все, вышло время или её остановил организатор.

WebSocket только сообщает «состояние изменилось», само состояние клиент запрашивает по HTTP.
Соединения хранятся в памяти процесса, поэтому запускайте один воркер uvicorn.

## Проверки

```bash
cd backend && pip install -r requirements-dev.txt && pytest
cd frontend && npm run lint && npm run build
```

Тесты работают на временной SQLite и рабочую базу не трогают. Для PostgreSQL задайте `TEST_DATABASE_URL`.

## Не получается запустить

- **«Песочница недоступна»** — не запущен Docker, нет образа `sandbox-python` или нет прав (`docker ps` должен работать без sudo).
- **«Сервер не отвечает»** — не запущен бэкенд на порту 8000.
- **Бэкенд падает при старте** — проверьте, что база запущена и пароль в `DATABASE_URL` верный.
