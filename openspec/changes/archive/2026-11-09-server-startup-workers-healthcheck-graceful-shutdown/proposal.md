**Issue:** #44 (INF-01)

## Why

Запуск сервера сейчас не готов к надёжной продакшн-эксплуатации: uvicorn жёстко ограничен одним воркером (`app/main.py:55`, `workers=1`), healthcheck-эндпоинта `/healthz` нет ни в коде, ни в docker-compose для контейнера `app`, graceful shutdown не настроен, а цель `make run` ссылается на несуществующий `run.py`. Оператору нужен стандартный, конфигурируемый и одинаковый локально/в Docker путь запуска с проверкой живости и корректным завершением без обрыва активных запросов.

## What Changes

- Единый запуск uvicorn с конфигурируемым числом воркеров (ENV `WORKERS`, по умолчанию 1) вместо жёстко зашитого `workers=1`.
- Новый healthcheck-эндпоинт `GET /healthz`, возвращающий 200 при живом приложении.
- Graceful shutdown: обработка SIGTERM/SIGINT — активные запросы завершаются, соединения БД закрываются; настраиваемый таймаут завершения.
- Устранение расхождения `run.py`/`Makefile`: цель `make run` ссылается на существующий entrypoint.
- Healthcheck контейнера `app` в docker-compose (аналогично существующему healthcheck для `db`).
- Согласование локального и Docker-путей запуска через общий `startup.sh`.

## Capabilities

### New Capabilities

- `server-startup`: запуск сервера — конфигурируемые воркеры, healthcheck `/healthz`, graceful shutdown и согласованный локальный/Docker запуск.

### Modified Capabilities

<!-- Изменений существующих capability на уровне требований нет: `deployment` покрывает только хранение образов и откат, runtime-запуск в него не входит. -->

## Impact

- **Конфиг**: `app/core/config.py` — новое поле `WORKERS` (и при необходимости таймаут graceful shutdown) в `Settings`.
- **Запуск**: `app/main.py` — `uvicorn.run(..., workers=SETTINGS.WORKERS)`, настройка graceful shutdown.
- **API**: новый эндпоинт `GET /healthz`.
- **Docker**: `infrastructure/docker_composes/docker-compose.yml` и `docker-compose.dev.yml` — healthcheck для `app`, проброс `WORKERS`.
- **Makefile**: цель `run` ссылается на существующий entrypoint вместо `run.py`.
- **Зависимости**: без новых зависимостей (uvicorn уже установлен); gunicorn не обязателен.
