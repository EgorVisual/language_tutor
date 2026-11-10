## 1. Зависимости и конфигурация

- [x] 1.1 Добавить зависимости `asyncpg` (production) и `aiosqlite` (тесты) в `pyproject.toml`
- [x] 1.2 Добавить async-строку подключения (`postgresql+asyncpg://...`) в `app/core/config.py`, сохранив sync-URL для админки и Alembic

## 2. Ядро доступа к БД

- [x] 2.1 В `app/core/database.py` завести `async_engine = create_async_engine(...)` и `async_session_maker = async_sessionmaker(async_engine, expire_on_commit=False)`
- [x] 2.2 Добавить async-`get_async_db()` с корректным закрытием сессии
- [x] 2.3 Сохранить sync `engine`/`SessionLocal` для SQLAdmin и Alembic (psycopg2)

## 3. Репозитории

- [x] 3.1 Перевести `card_repository.py` на `AsyncSession` и `await`
- [x] 3.2 Перевести `deck_repository.py` на `AsyncSession` и `await`
- [x] 3.3 Перевести `conversation_repository.py` на `AsyncSession`, добавить инъекцию engine/сессии вместо глобального `engine`
- [x] 3.4 Перевести `user_repository.py` на `AsyncSession`; `pg_advisory_xact_lock` — через `await session.execute(text(...))`
- [x] 3.5 Перевести `story_repository.py` на `AsyncSession` и `await`
- [x] 3.6 Перевести `story_preset_repository.py` на `AsyncSession` и `await`
- [x] 3.7 Перевести `session_repository.py` на `AsyncSession` и `await`

## 4. Сервисы

- [x] 4.1 Перевести `services/gamification/service.py` на `await` (включая `with_for_update()`)
- [x] 4.2 Перевести `services/activity/service.py` на `await`
- [x] 4.3 Перевести сервисы, работающие через репозитории (cards, conversations, decks, stories, settings, auth), на `await`-вызовы

## 5. Фабрики зависимостей и хендлеры

- [x] 5.1 Перевести фабрики `app/core/dependecies/*` на `AsyncSession`/`Depends(get_async_db)`
- [x] 5.2 Убрать `anyio.to_thread.run_sync` вокруг обращений к БД в `app/api/v1/routes/language_tutor.py`, заменить на `await`

## 6. Админка и миграции

- [x] 6.1 Оставить SQLAdmin (`app/ai_language_tutor/domain/admin.py`) на sync `SessionLocal`
- [x] 6.2 Убедиться, что `app/main.py` передаёт sync `session_maker` в `setup_admin`
- [x] 6.3 Убедиться, что `app/migrations/env.py` продолжает использовать sync-engine (psycopg2)

## 7. Тесты

- [x] 7.1 Перевести `tests/conftest.py` на async-фикстуры (`create_async_engine("sqlite+aiosqlite://", poolclass=StaticPool)`)
- [x] 7.2 Обновить интеграционные тесты, использующие `db_engine`, на async-сессии/`httpx.AsyncClient(transport=ASGITransport(...))`
- [x] 7.3 Добавить тест, подтверждающий отсутствие threadpool-обёрток вокруг операций БД (AC-01)

## 8. Проверка и приёмка

- [x] 8.1 Прогнать `ruff check --fix . && ruff format .`, `mypy .`, `pytest -x -q`
- [x] 8.2 Прогнать `alembic upgrade head` — схема БД не меняется
- [ ] 8.3 Провести нагрузочный тест, подтверждающий отсутствие блокировок на БД-операциях (AC-04)
