# Tasks: Redis-кэш обращений к LLM и STT

## 1. Конфигурация и зависимости

- [x] 1.1 Добавить зависимость `redis` в `[tool.poetry.dependencies]` (`pyproject.toml`) и обновить `poetry.lock`
- [x] 1.2 Добавить `REDIS_URL` и TTL-настройки (`REDIS_LLM_TTL_SECONDS`, `REDIS_TRANSLATION_TTL_SECONDS`, `REDIS_STT_TTL_SECONDS`) в `Settings` (`app/core/config.py`) с дефолтами из D4
- [x] 1.3 Добавить `REDIS_URL` в корневой `.env_example` и `BACKEND_REDIS_URL` в `infrastructure/environments/.env_example`

## 2. Клиент Redis и кэш-слой

- [x] 2.1 Создать `app/core/redis.py`: ленивый async-клиент `redis.asyncio` с пулом соединений из `SETTINGS.REDIS_URL`; пустой URL → `None`
- [x] 2.2 Создать `app/core/cache.py`: протокол `Cache` (`get_json`/`set_json`/`get_text`/`set_text`), реализацию `RedisCache` с TTL и `NullCache`
- [x] 2.3 Реализовать деградацию в `RedisCache`: ошибки подключения к Redis трактуются как miss (возврат `None`) без проброса исключения
- [x] 2.4 Добавить DI-провайдер `get_cache()` в `app/core/dependecies/`

## 3. Интеграция sentence grading

- [x] 3.1 Переключить `services/exercises/service.py` с `ai_economy_repository.get_cache/set_cache` на `Cache` (ключ `llm:grade:` + существующий `sentence_grade_cache_key`)
- [x] 3.2 Сохранить семантику расхода: cache-hit не вызывает `increment_daily_count`, промах — обычный вызов и инкремент
- [x] 3.3 Удалить модель `LlmResponseCache` (`domain/ai_economy/model.py`) и методы `get_cache`/`set_cache` (`repositories/ai_economy_repository.py`)

## 4. Интеграция перевода

- [x] 4.1 Добавить кэш перевода в `OpenRouterWordTranslator.translate_batch` (`services/decks/translation/openrouter_translator.py`): ключ `llm:translate:<sha256(source_language|target_language|model|word)>`, проверка до и запись после вызова
- [x] 4.2 Не кэшировать пустые/ошибочные результаты перевода

## 5. Интеграция STT

- [x] 5.1 Добавить кэш STT в `GroqTranscriber.transcribe` (`ai_language_tutor/transcriber/groq_transcriber.py`): ключ `stt:<sha256(audio)>:<language>:<model>`, хранить только текст транскрипта
- [x] 5.2 Не кэшировать пустые/ошибочные результаты STT

## 6. Docker Compose и окружение

- [x] 6.1 Добавить сервис `redis` (image `redis:7-alpine`, healthcheck `redis-cli ping`, volume `redis_data`, `maxmemory` + `allkeys-lru`) в `docker-compose.yml`
- [x] 6.2 Добавить сервис `redis` в `docker-compose.dev.yml` (placement/restart по образцу `db`)
- [x] 6.3 Добавить `depends_on: redis: condition: service_healthy` и env-маппинг `REDIS_URL: ${BACKEND_REDIS_URL}` для сервиса `app` в обоих compose-файлах

## 7. Миграция БД

- [x] 7.1 Создать Alembic-миграцию на удаление таблицы `llm_response_cache`
- [x] 7.2 Прогнать `alembic upgrade head` локально и убедиться, что таблица удалена

## 8. Тесты и качество

- [x] 8.1 Добавить юнит-тесты `RedisCache`/`NullCache` (get/set с TTL, деградация при недоступном Redis)
- [x] 8.2 Добавить тесты кэша sentence grading (hit без вызова LLM и без инкремента `ai_usage`, промах с инкрементом, TTL, смена версии промпта, неуспешный ответ не кэшируется)
- [x] 8.3 Добавить тесты кэша перевода и STT (hit/miss, короткий TTL STT)
- [x] 8.4 Прогнать `ruff check --fix . && ruff format .`, `mypy .`, `pytest -x -q` — всё зелёное
