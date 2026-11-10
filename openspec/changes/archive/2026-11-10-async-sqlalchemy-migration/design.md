## Context

Текущее состояние (после INF-02): LLM/STT-клиенты уже асинхронны (`AsyncOpenAI`), но доступ к БД — синхронный SQLAlchemy 2.0 (`create_engine` + `sessionmaker`, драйвер `psycopg2-binary`). Блокирующие вызовы БД offload-ятся точечно через `anyio.to_thread.run_sync` на границе хендлера чата (`app/api/v1/routes/language_tutor.py`). Репозитории не принимают сессию извне: каждый метод сам открывает `Session(self._engine)` (кроме `ConversationRepository`, использующего глобальный `engine`). `get_db()` в `app/core/database.py` не используется. SQLAdmin и Alembic работают с sync-engine.

Мотивация и объём — см. `proposal.md`.

## Goals / Non-Goals

**Goals:**

- Перевести приложение на нативный async-доступ к БД (`create_async_engine` + `async_sessionmaker`, драйвер `asyncpg`).
- Убрать threadpool-offload вокруг обращений к БД.
- Сохранить работающие SQLAdmin и Alembic без изменения схемы БД.
- Сохранить неизменным внешний контракт API и SSE-стриминг.

**Non-Goals:**

- Полная асинхронизация SQLAdmin (остаётся на sync-engine).
- Переход Alembic на async (`env.py` остаётся sync).
- Изменение схемы БД, миграций, бизнес-логики и форматов API.
- Полный отказ от threadpool: offload сохраняется для CPU-bound/не-async операций (pydub-декодирование).

## Decisions

### D1. Два engine: async для приложения + sync для админки и миграций

В `app/core/database.py` заводятся `async_engine = create_async_engine(SETTINGS.DB.database_url_async, ...)` и `async_session_maker = async_sessionmaker(async_engine, expire_on_commit=False)`. Для SQLAdmin и Alembic сохраняется sync `engine`/`SessionLocal` на `psycopg2-binary`.

- **Почему**: SQLAdmin синхронен по своей природе; Alembic-миграции не обязаны быть async. Разделение engine изолирует async-стек приложения от sync-инструментов и минимизирует риск регрессий админки.
- **Альтернатива**: полный переход SQLAdmin/Alembic на async — отклонена, т.к. SQLAdmin не поддерживает async SQLAlchemy из коробки, а выгода от async-миграций нулевая (схема не меняется).

URL: в `config.py` добавляется async-вариант строки подключения (`postgresql+asyncpg://...`), sync-URL (`postgresql+psycopg2://...`) сохраняется для админки/миграций.

### D2. Инъекция session/engine в репозитории вместо глобального `engine`

Репозитории переходят на `AsyncSession`, передаваемую извне (конструктор или аргумент метода), а не открывают сессию самостоятельно. `ConversationRepository` получает `__init__` с engine/сессией. Фабрики зависимостей `app/core/dependecies/*` создают `AsyncSession` на каждый запрос через `Depends(get_async_db)`.

- **Почему**: единая точка управления жизненным циклом сессии, корректное закрытие, отсутствие «сессии-синглтона» и гонок.
- **Альтернатива**: оставить самозакрывающиеся сессии внутри репозиториев — отклонена: в async это ведёт к размазанному управлению транзакциями и трудностям с `await`-границами.

### D3. `pg_advisory_xact_lock` через async-`execute`

`UserRepository` использует PostgreSQL advisory lock; в async-варианте вызов переводится на `await session.execute(text("SELECT pg_advisory_xact_lock(:key)"))` в той же транзакции.

- **Почему**: advisory lock привязан к транзакции, а не к сессии; async-`execute` сохраняет блокировку в рамках текущей транзакции `AsyncSession`.

### D4. Удаление offload вокруг БД

Вызовы `anyio.to_thread.run_sync(...)` вокруг операций БД в `language_tutor.py` удаляются и заменяются на прямые `await`-вызовы async-сервисов/репозиториев.

- **Почему**: БД становится нативно асинхронной, threadpool-обёртка больше не нужна и лишь добавляет переключение потоков.
- **Альтернатива**: оставить offload — отклонена, противоречит цели честного async-стека.

### D5. Ленивые загрузки и `expire_on_commit=False`

`async_sessionmaker` создаётся с `expire_on_commit=False`; отношения, читаемые вне сессии, подгружаются явно (`selectinload`/`joinedload`).

- **Почему**: async SQLAlchemy запрещает неявную lazy-load вне `await`; `expire_on_commit=False` плюс eager-loading исключают `MissingGreenlet`/`DetachedInstanceError`.

### D6. Тесты на `aiosqlite` + async-фикстуры

`tests/conftest.py` переводится на `create_async_engine("sqlite+aiosqlite://", poolclass=StaticPool)`, фикстуры — async; HTTP-тесты используют `httpx.AsyncClient(transport=ASGITransport(...))` вместо sync `TestClient` там, где задействована async-БД.

- **Почему**: async-сессии требуют async-цикла событий; `aiosqlite` — лёгкий async-драйвер для тестов (production — `asyncpg`).

## Risks / Trade-offs

- **R1. Регрессии из-за изменения семантики сессий** (lazy-load, транзакции) → Mitigation: eager-loading, `expire_on_commit=False`, прогон полного набора интеграционных тестов.
- **R2. Большой объём правок** (7 репозиториев, 2 сервиса, ~14 интеграционных тестов) → Mitigation: поэтапный перевод «репозитории → сервисы → зависимости → хендлеры», коммиты по слоям.
- **R3. SQLAdmin может сломаться при разделении engine** → Mitigation: сохранить sync `SessionLocal` для админки, отдельный тест админки.
- **R4. PG-специфичный advisory lock в async** → Mitigation: `await session.execute(text(...))`, интеграционный тест.
- **R5. Транзитивный `greenlet` уже в зависимостях** → не требуется новых системных пакетов; `asyncpg`/`aiosqlite` добавляются в `pyproject.toml`.

## Migration Plan

1. Добавить зависимости `asyncpg`, `aiosqlite`; обновить `config.py` (async-URL).
2. Перевести `database.py` на async-engine + сохранить sync-engine для админки/миграций.
3. Перевести репозитории и сервисы на `AsyncSession`/`await` (снизу вверх).
4. Перевести фабрики зависимостей и хендлеры; удалить threadpool-offload БД.
5. Обновить тесты на async-фикстуры.
6. Прогнать Alembic (без изменения схемы), `ruff`, `mypy`, `pytest`; нагрузочный тест (AC-04).

Rollback: изменения обратимы по коммитам по слоям; схема БД не затрагивается, поэтому откат не требует миграций данных.
