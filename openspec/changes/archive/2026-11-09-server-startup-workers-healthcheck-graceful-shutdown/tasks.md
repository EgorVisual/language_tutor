## 1. Конфигурация

- [x] 1.1 Добавить `WORKERS: int = Field(1, env="WORKERS")` и `GRACEFUL_SHUTDOWN_TIMEOUT: int = Field(30, env="GRACEFUL_SHUTDOWN_TIMEOUT")` в `Settings` (`app/core/config.py`)
- [x] 1.2 Обновить `.env_example`: добавить `WORKERS` и `GRACEFUL_SHUTDOWN_TIMEOUT` с комментариями

## 2. Запуск и graceful shutdown

- [x] 2.1 В `app/main.py` заменить `workers=1` на `workers=SETTINGS.WORKERS` и добавить `timeout_graceful_shutdown=SETTINGS.GRACEFUL_SHUTDOWN_TIMEOUT` в вызов `uvicorn.run`
- [x] 2.2 Добавить lifespan (или `@app.on_event("shutdown")`) с вызовом `engine.dispose()` для закрытия пула соединений БД при остановке

## 3. Healthcheck-эндпоинт

- [x] 3.1 Добавить эндпоинт `GET /healthz`, возвращающий HTTP 200 с телом `{"status": "ok"}`, без аутентификации и без обращения к БД (`app/main.py`)
- [x] 3.2 Добавить тест: `GET /healthz` возвращает 200

## 4. Entrypoint и Makefile

- [x] 4.1 Исправить цель `run` в `Makefile`: заменить `poetry run python run.py` на `sh startup.sh`

## 5. Docker

- [x] 5.1 Добавить healthcheck для сервиса `app` в `infrastructure/docker_composes/docker-compose.yml` (проверка `GET /healthz`)
- [x] 5.2 Добавить healthcheck для сервиса `app` в `infrastructure/docker_composes/docker-compose.dev.yml`
- [x] 5.3 Пробросить `WORKERS: ${BACKEND_WORKERS:-1}` и `GRACEFUL_SHUTDOWN_TIMEOUT: ${BACKEND_GRACEFUL_SHUTDOWN_TIMEOUT:-30}` в оба compose-файла

## 6. Тесты и проверка

- [x] 6.1 Тест конфига: `WORKERS` берётся из env, при отсутствии — значение по умолчанию 1
- [x] 6.2 Тест graceful shutdown: при SIGTERM активный запрос получает ответ, процесс завершается штатно (интеграционно/вручную)
- [x] 6.3 Проверить `make run` и `make run-dev`: сервер поднимается, `/healthz` отвечает 200, контейнер `app` становится healthy
- [x] 6.4 Запустить `ruff check --fix . && ruff format .`, `mypy .`, `pytest -x -q` — всё зелёное
