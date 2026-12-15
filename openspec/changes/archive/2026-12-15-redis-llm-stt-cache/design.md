# Design: Redis-кэш обращений к LLM и STT

## Context

Мотивация и scope — в `proposal.md` (Why / What Changes). Здесь — только архитектурные решения.

Текущее состояние кода:

- Клиенты LLM/STT — модульные синглтоны `AsyncOpenAI`: `app/core/openrouter.py:5-8`, `app/core/groq.py:5-8`. DI-провайдеры лежат в `app/core/dependecies/` (обычные функции, без `@lru_cache`).
- Единственный кэш — PostgreSQL: модель `LlmResponseCache` (`domain/ai_economy/model.py:48-53`) и методы `get_cache`/`set_cache` (`repositories/ai_economy_repository.py:75-89`), без TTL. Используется только для sentence grading в `services/exercises/service.py:438-454`.
- Ключ sentence grading уже детерминирован и включает версию промпта: `sentence_grade_cache_key` (`services/exercises/sentence_grading/service.py:34-36`, `PROMPT_VERSION = "sentence_grading_v2"`).
- Перевод — `OpenRouterWordTranslator.translate_batch(words, source_language, target_language)` (`services/decks/translation/openrouter_translator.py:17-40`).
- STT — `GroqTranscriber.transcribe(audio, language)` (`ai_language_tutor/transcriber/groq_transcriber.py:21-30`).
- Учёт расхода `ai_usage` — единственная точка инкремента `increment_daily_count` в `services/exercises/service.py:465`; на cache-hit счётчик не растёт. Перевод и STT в `ai_usage` не учитываются.
- Redis в проекте отсутствует (нет зависимости, сервиса в compose, `REDIS_URL` в `Settings`/env).
- Менеджер зависимостей — Poetry (`pyproject.toml`); compose — `docker-compose.yml` (dev) и `docker-compose.dev.yml` (сервер), сервисы `nginx`/`app`/`db`.

## Goals / Non-Goals

**Goals:**

- Единый Redis-кэш (LLM grading, перевод, STT) с TTL, версией промпта и деградацией без падения.
- Прозрачность для вызывающего кода: кэш-слой между сервисом и провайдером, публичные контракты не меняются.
- Сохранить семантику расхода: попадание в кэш не инкрементирует `ai_usage`.

**Non-Goals:**

- Кэш чата (недетерминирован, зависит от полного контекста диалога и стриминга).
- Кэш сессий/`current_user`, списков/статистики карт, дек и бесед, настроек AI-экономики и story-настроек.
- LRU/вытеснение по объёму на уровне приложения (только TTL); политика `maxmemory` на сервере Redis — как защита от OOM, не как фича.
- Добавление перевода и STT в `ai_usage`: они не гейтятся дневным лимитом и остаются вне счётчика расхода.

## Decisions

### D1. Redis-клиент: `redis` (встроенный `redis.asyncio`)

Добавляем зависимость `redis` в `[tool.poetry.dependencies]` (`pyproject.toml`). Используем `redis.asyncio` (async-клиент встроен в пакет `redis`), чтобы не блокировать event loop и соответствовать `async-api`.

Альтернатива: пакет `aioredis` — отвергнут (устарел, поддержка переехала в `redis`).

Создаём `app/core/redis.py` по образцу `core/openrouter.py`: ленивый клиент с пулом соединений, инициализируемый из `SETTINGS.REDIS_URL`. Если `REDIS_URL` пустой — клиент не создаётся, кэш работает в режиме no-op.

### D2. Единый слой кэша: протокол + Redis/Null-реализация

Вводим `app/core/cache.py`:

- `Cache` (Protocol): `get_json(key) -> dict | None`, `set_json(key, value, ttl) -> None`, `get_text(key) -> str | None`, `set_text(key, value, ttl) -> None`.
- `RedisCache` — реализация поверх `redis.asyncio` с JSON-сериализацией (или хранением строки для транскрипта) и TTL через `SET key value EX ttl`.
- `NullCache` — no-op (используется, когда `REDIS_URL` не задан).

Все операции кэша оборачиваются в try/except: ошибка подключения к Redis трактуется как miss и не пробрасывается наружу (деградация, см. D6).

DI-провайдер `get_cache()` добавляется в `app/core/dependecies/` по аналогии с `translation.py`/`transcriber.py`.

### D3. Ключи кэша

- Sentence grading: сохраняем существующий `sentence_grade_cache_key` (уже включает `PROMPT_VERSION`), добавляем префикс `llm:grade:`.
- Перевод: `llm:translate:<sha256(source_language|target_language|model|word)>`; кэшируем на уровне отдельного слова/фразы, проверка до и запись после `translate_batch`.
- STT: `stt:<sha256(audio)>:<language>:<model>`; хранится только текст транскрипта (не аудио).

### D4. TTL — настраиваемые, с дефолтами

TTL по типам кэша задаётся через настройки (env), чтобы не пересобирать образ:

- `REDIS_LLM_TTL_SECONDS` (grading) — дефолт `2592000` (30 дней).
- `REDIS_TRANSLATION_TTL_SECONDS` — дефолт `2592000` (30 дней).
- `REDIS_STT_TTL_SECONDS` — дефолт `86400` (24 часа, короткий — транскрипт одного аудио).

Отвечает на Q-01. Значения — разумные дефолты, оператор может переопределить.

### D5. Миграция PostgreSQL-кэша — чистый старт

Существующая таблица `llm_response_cache` не содержит TTL и хранит только временные ответы grading. Перенос записей не даёт ценности (ключ уже включает версию промпта, данные эфемерны).

Решение (Q-02): начать с чистого Redis-кэша. Миграцией Alembic удаляем таблицу `llm_response_cache`, модель `LlmResponseCache` и методы `get_cache`/`set_cache` репозитория; `services/exercises/service.py` переключается на `Cache`.

### D6. Деградация при недоступности Redis

Ошибка Redis (`ConnectionError`, таймаут и т.п.) в `RedisCache` возвращает `None` (miss), вызов уходит напрямую в провайдер. При `REDIS_URL` пустом используется `NullCache` — вызовы всегда напрямую. Поведение соответствует AC-01 и требованию «Деградация при недоступности кэша».

### D7. Сервер Redis в compose и политика памяти

Добавляем сервис `redis` (image `redis:7-alpine`) в `docker-compose.yml` и `docker-compose.dev.yml`: healthcheck `redis-cli ping`, volume `redis_data:/data`, сеть `dev`; для `app` — `depends_on: redis: condition: service_healthy` и `REDIS_URL` в `environment` (через `BACKEND_REDIS_URL`).

Политика памяти (Q-03): на сервере задаём `maxmemory` + `maxmemory-policy allkeys-lru` как защиту от OOM. Приложение остаётся TTL-only — LRU-вытеснение не является фичей приложения.

### D8. Учёт расхода ИИ

Сохраняем текущую семантику: cache-hit в sentence grading не вызывает `increment_daily_count` (уже так, `service.py:438-447`), промах — обычный вызов и инкремент (`:465`). Новых точек инкремента не добавляем; перевод и STT в `ai_usage` не заводятся (см. Non-Goals).

## Risks / Trade-offs

- **Redis недоступен на проде** → нет экономии и кэша, но и нет падения → деградация (D6) + healthcheck/depends_on + внешний алерт на сервис redis.
- **Thundering herd на промахе** (параллельные одинаковые запросы → дублированный вызов) → приемлемо для текущего масштаба; не оптимизируем в этой истории.
- **Данные в Redis** — только тексты перевода/транскрипты/грейды; аудио и ключи API не хранятся → риск утечки минимален. `REDIS_URL` с паролем не логируется.
- **Удаление `llm_response_cache`** необратимо, но данные эфемерны; чистый старт кэша безопасен.
- **Рост памяти Redis** при долгих TTL → ограничивается `maxmemory` + `allkeys-lru` (D7).

## Migration Plan

1. Добавить зависимость `redis`, `REDIS_URL` и TTL-настройки в `Settings`/`.env_example`/`infrastructure/environments/.env_example`.
2. Добавить `app/core/redis.py` и `app/core/cache.py` + DI-провайдер `get_cache()`.
3. Переключить sentence grading (`services/exercises/service.py`), перевод (`openrouter_translator.py`) и STT (`groq_transcriber.py`) на `Cache`.
4. Добавить сервис `redis` в оба compose-файла, volume, `depends_on` и env-маппинг `REDIS_URL`.
5. Alembic-миграция: удалить `llm_response_cache` (таблица, модель, методы репозитория).
6. Прогнать `ruff`, `mypy`, `pytest`.

Роллбэк: откат кода и `REDIS_URL=` (или удаление сервиса) возвращает поведение «прямой вызов»; PG-таблица уже удалена, но её данные были временными.

## Open Questions

Открытых вопросов нет: Q-01 (TTL), Q-02 (миграция PG-кэша) и Q-03 (политика памяти) закрыты в D4, D5 и D7.
