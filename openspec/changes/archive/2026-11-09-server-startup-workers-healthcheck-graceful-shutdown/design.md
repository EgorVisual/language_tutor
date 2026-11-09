## Context

Текущее состояние запуска (детали и мотивация — в `proposal.md`):

- `app/main.py:48-56` — `uvicorn.run("main:app", …, workers=1)`: число воркеров зашито, `timeout_graceful_shutdown` не задан, lifespan отсутствует.
- `startup.sh` — единый entrypoint: `cd app && alembic upgrade head && poetry run python main.py`.
- `Makefile:54-55` — цель `run` вызывает `poetry run python run.py`; файла `run.py` в репозитории нет.
- `infrastructure/docker_composes/docker-compose.yml` и `docker-compose.dev.yml` — entrypoint запускает `startup.sh`; healthcheck есть только у `db` (`pg_isready`), у `app` нет.
- `app/core/config.py:41-76` — `Settings(BaseSettings)` (pydantic v1 API), есть `PORT` (`:45`) и `HOSTNAME` (`:46`), настройки воркеров нет.
- `app/core/database.py:8-9` — `engine = create_engine(SETTINGS.DB.database_url, pool_pre_ping=True)`, `SessionLocal = sessionmaker(...)`. Явного закрытия пула (`engine.dispose()`) при остановке нет.
- Зависимости: `uvicorn = "0.35.0"` без `[standard]` (`pyproject.toml:14`); `gunicorn` не установлен.
- Существующая спека `openspec/specs/deployment/spec.md` покрывает только хранение образов и откат — runtime-запуск в неё не входит, поэтому вводится новый capability `server-startup`.

## Goals / Non-Goals

**Goals:**

- Конфигурируемое число воркеров через ENV с дефолтом 1, одинаково локально и в Docker.
- Liveness-эндпоинт `/healthz` (HTTP 200 без аутентификации).
- Graceful shutdown: in-flight запросы завершаются, пул соединений БД закрывается, настраиваемый таймаут.
- Единый рабочий путь запуска: `make run` ссылается на существующий entrypoint.
- Healthcheck контейнера `app` в обоих compose-файлах.

**Non-Goals:**

- Изменение бизнес-эндпоинтов и логики API.
- Автоскейлинг и оркестрация контейнеров.
- Async-рефакторинг (INF-02/INF-03).
- Readiness-проверка (проверка БД) в `/healthz` — только liveness.
- Переход на gunicorn.

## Decisions

### D1. Остаёмся на uvicorn multiprocess, gunicorn не вводим

`uvicorn.run` уже запускается через import-строку `"main:app"`, которая совместима с `workers > 1`. Заменяем `workers=1` на `workers=SETTINGS.WORKERS` и добавляем `timeout_graceful_shutdown`.

- **Альтернатива**: `gunicorn` + `uvicorn.workers.UvicornWorker` — отклонена: новая зависимость и усложнение без необходимости на текущей нагрузке.
- **Примечание**: при `workers > 1` uvicorn использует `multiprocessing` (spawn), поэтому запуск уже корректно обёрнут в `if __name__ == "__main__"` (`app/main.py:47`). `reload` с несколькими воркерами несовместим — в dev остаётся один воркер.

### D2. Конфиг: `WORKERS` и таймаут graceful shutdown

В `Settings` добавляются:

- `WORKERS: int = Field(1, env="WORKERS")`
- `GRACEFUL_SHUTDOWN_TIMEOUT: int = Field(30, env="GRACEFUL_SHUTDOWN_TIMEOUT")`

Локально — в `.env`/`.env_example` (без префикса, `WORKERS=1`). В Docker по конвенции проекта используются переменные с префиксом `BACKEND_`; в compose пробрасываются в контейнер как `WORKERS: ${BACKEND_WORKERS:-1}` и `GRACEFUL_SHUTDOWN_TIMEOUT: ${BACKEND_GRACEFUL_SHUTDOWN_TIMEOUT:-30}` (по аналогии с существующим `HOSTNAME: ${BACKEND_HOSTNAME}` в `docker-compose.yml:41`).

### D3. Liveness-эндпоинт `/healthz`

Добавляется `GET /healthz`, возвращающий HTTP 200 с телом `{"status": "ok"}`, без аутентификации и без обращения к БД. Размещается в `app/main.py` рядом с существующим `GET /` (`:38-40`).

- **Альтернатива**: readiness-проверка с `SELECT 1` к БД — отклонена: стори требует «проверку живости» процесса; зависимость от БД сделала бы healthcheck хрупким и смешала liveness с readiness. Readiness можно добавить отдельной задачей позже.

### D4. Graceful shutdown: uvicorn + lifespan

uvicorn нативно обрабатывает SIGTERM/SIGINT и даёт in-flight запросам завершиться в пределах таймаута; явно задаём `timeout_graceful_shutdown=SETTINGS.GRACEFUL_SHUTDOWN_TIMEOUT`. Для закрытия соединений БД добавляется lifespan (или `@app.on_event("shutdown")`), который вызывает `engine.dispose()` из `core.database`.

- **Альтернатива**: полагаться только на дефолт uvicorn без явного `dispose()` — отклонена: AC требует «соединения БД закрываются», а пул `create_engine` без `dispose()` не освобождает соединения штатно.

### D5. Единый entrypoint и исправление `make run`

`startup.sh` остаётся единым entrypoint (миграции + запуск) для локального и Docker-путей. Цель `make run` меняется с несуществующего `python run.py` на `sh startup.sh`, чтобы локальный запуск совпадал с Docker-путём.

- **Альтернатива**: `make run` → `cd app && poetry run python main.py` (без миграций) — отклонена: расходится с Docker-путём и не даёт «единого запуска».

### D6. Healthcheck контейнера `app`

В `docker-compose.yml` и `docker-compose.dev.yml` добавляется healthcheck для сервиса `app`, проверяющий `GET /healthz` внутри контейнера. Команда проверки выбирается из доступных в образе инструментов (`curl`/`wget`/`python -c urllib.request`) — конкретный вариант фиксируется при реализации по наличию в образе. Параметры (interval/timeout/retries/start_period) задаются аналогично существующему healthcheck `db` (`docker-compose.yml:82-86`), с учётом времени на `alembic upgrade head` при старте.

## Risks / Trade-offs

- **Рост потребления памяти при `workers > 1`** → каждый воркер — отдельный процесс; дефолт остаётся 1, увеличение — осознанный выбор оператора.
- **Параллельный `alembic upgrade head` при нескольких воркерах/репликах** → миграции остаются в `startup.sh`; при scale out риск гонки миграций известен (ранее зафиксирован в archive-спеке `2026-09-03-switch-to-alembic`) и вынесен за рамки этой задачи.
- **`/healthz` не проверяет БД** → «здоровый» по liveness контейнер может не иметь доступа к БД; осознанный выбор liveness ≠ readiness.
- **`engine.dispose()` в lifespan** → минимальный lifespan (только dispose на shutdown) снижает риск побочных эффектов; при spawn каждый воркер управляет своим engine.

## Migration Plan

1. Обновить `app/core/config.py` и `.env_example` (новые поля `WORKERS`, `GRACEFUL_SHUTDOWN_TIMEOUT`).
2. Обновить `app/main.py`: `workers=SETTINGS.WORKERS`, `timeout_graceful_shutdown`, lifespan с `engine.dispose()`, эндпоинт `/healthz`.
3. Обновить `Makefile`: цель `run` → `sh startup.sh`.
4. Обновить `docker-compose.yml` и `docker-compose.dev.yml`: healthcheck для `app`, проброс `WORKERS`/`GRACEFUL_SHUTDOWN_TIMEOUT`.
5. Проверить локальный запуск (`make run`) и Docker-запуск (`make run-dev`): сервер поднимается, `/healthz` отвечает 200, SIGTERM завершает процесс штатно.

Схема БД не меняется — миграций Alembic не требуется. Откат — revert изменений кода и compose-конфигов, без операций с БД.

## Open Questions

- Нужен ли отдельный readiness-эндпоинт (проверка БД) — вне рамок этой задачи.
- Оптимальное число воркеров для продакшена зависит от ресурсов контейнера и определяется при деплое.
