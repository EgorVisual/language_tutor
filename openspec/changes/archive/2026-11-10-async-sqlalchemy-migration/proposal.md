**Issue:** #46 (INF-03)

## Why

Доступ к БД по-прежнему выполняется синхронным SQLAlchemy: на этапе INF-02 вызовы репозиториев offload-ятся в threadpool, но это костыль — сессии остаются sync, а асинхронность достигается ручными обёртками `anyio.to_thread.run_sync` на границе хендлеров. Полный переход на нативный async SQLAlchemy убирает threadpool-обёртки для БД, даёт честный async-стек и упрощает масштабирование под конкурентной нагрузкой.

## What Changes

- Замена sync-ядра в `app/core/database.py` на `create_async_engine` + `async_sessionmaker` с async-`get_db`.
- Перевод 7 репозиториев и 2 сервисов (`gamification`, `activity`) на `await` и `AsyncSession`.
- Перевод сервисов и хендлеров, которые сейчас offload-ят sync-вызовы БД в threadpool, на прямые `await`-вызовы; удаление `anyio.to_thread.run_sync` вокруг обращений к БД в `app/api/v1/routes/language_tutor.py`.
- Сохранение отдельного sync-engine/sessionmaker для SQLAdmin и Alembic (совместимость админки и миграций без изменения схемы БД).
- Добавление драйвера `asyncpg` (production) и `aiosqlite` (тесты).
- **БЕЗ ИЗМЕНЕНИЙ**: схема БД и миграции, бизнес-логика, форматы и HTTP-статусы API, SSE-стриминг чата.

## Capabilities

### New Capabilities

<!-- Новых capability нет: async-доступ к БД развивает существующую capability `async-api`. -->

### Modified Capabilities

- `async-api`: требование о блокирующих операциях меняется — обращения к БД переходят с offload в threadpool на нативный async SQLAlchemy; offload сохраняется только для CPU-bound/не-async операций (декодирование аудио через pydub).

## Impact

- **Ядро БД**: `app/core/database.py` — `create_async_engine` + `async_sessionmaker`, async-`get_db`; отдельный sync `SessionLocal` для SQLAdmin/Alembic.
- **Репозитории**: `app/ai_language_tutor/domain/repositories/*` (card, deck, conversation, user, story, story_preset, session) — `AsyncSession`, `await`, инъекция engine вместо глобального (особенно `conversation_repository`).
- **Сервисы**: `app/ai_language_tutor/services/gamification/service.py`, `app/ai_language_tutor/services/activity/service.py` и сервисы, работающие через репозитории, — `await`-вызовы.
- **Фабрики зависимостей**: `app/core/dependecies/*` — async-сессия/engine вместо sync.
- **Хендлеры**: `app/api/v1/routes/language_tutor.py` — убрать `anyio.to_thread.run_sync` вокруг БД, заменить на `await`.
- **Админка**: `app/ai_language_tutor/domain/admin.py`, `app/main.py` — SQLAdmin остаётся на sync-engine.
- **Миграции**: `app/migrations/env.py` — остаётся sync (psycopg2), схема не меняется.
- **Зависимости**: `pyproject.toml` — добавить `asyncpg`, `aiosqlite`; убрать/сохранить `psycopg2-binary` (нужен для Alembic).
- **Тесты**: `tests/conftest.py` и 14 интеграционных тестов — async-фикстуры и `AsyncSession`.
