## Why

Управление схемой БД сейчас размазано по рантайм-коду: каждый репозиторий в
`__init__` зовёт `Base.metadata.create_all()` и вручную выполняет `ALTER TABLE
... IF NOT EXISTS` для добавления колонок. Это не даёт версионирования схемы,
истории миграций и единой точки применения — состояние БД восстанавливается
только из кода, а не из управляемых миграций. Переход на Alembic даёт
версионируемые, идемпотентные миграции, запускаемые одним шагом перед стартом
приложения.

## What Changes

- **Добавить Alembic** в зависимости и настроить его (`alembic.ini`,
  `app/migrations/`) с `target_metadata = Base.metadata` через реэкспорт моделей.
- **Создать baseline-ревизию** `0001_*` от текущих моделей: таблицы
  `conversations`, `messages`, `decks`, `cards` со всеми колонками и ограничениями.
- **Запускать миграции в `startup.sh`**: `alembic upgrade head` перед
  `poetry run python main.py`.
- **BREAKING**: удалить `create_all()` и все ручные `ALTER TABLE ... IF NOT
  EXISTS`-блоки из `__init__` репозиториев `ConversationRepository`,
  `CardRepository`, `DeckRepository`.
- **BREAKING**: удалить миграционную логику `CardRepository._init__`
  (конвертация `interval_days → interval_minutes`, `DROP CONSTRAINT
  cards_front_key`) — она переносится в baseline-ревизию.
- **BREAKING**: удалить метод `DeckRepository._assign_orphan_cards()` — легаси
  логика привязки сиротских карточек к дефолтной деке больше не нужна, так как
  база полностью пересоздаётся.
- **Данные ПРОДА можно потерять** (подтверждено): прод-БД пересоздаётся
  заново, без сохранения переноса данных и без `stamp`-акробатики.
- Обновить конфигурацию: убрать первичную установку `created_at`/`updated_at`
  через Python-дефолты из scope миграций — вступают в силу дефолты приложения
  (иначе отличие останется на уровне `server_default`).

## Capabilities

### New Capabilities

Нет новых capabilities — это чисто инструментальное изменение (tooling/refactor)
управления схемой БД. Поведение системы не меняется: сущности, API-контракты и
схема таблиц остаются прежними, меняется только механика их применения.
Поэтому в `.openspec.yaml` установлен `skip_specs: true`.

### Modified Capabilities

Нет: требования к поведению системы не меняются.

## Impact

- **Код**:
  - `app/ai_language_tutor/domain/repositories/conversation_repository.py` —
    убрать `create_all` и `ALTER`-блоки из `__init__`.
  - `app/ai_language_tutor/domain/repositories/card_repository.py` — убрать
    `create_all`, `ALTER`-блоки и DO-конвертацию `interval_days`.
  - `app/ai_language_tutor/domain/repositories/deck_repository.py` — убрать
    `create_all`, `ALTER cards.deck_id` и `_assign_orphan_cards`.
  - `app/core/database.py` — без изменений (engine/Base остаются единой точкой).
- **Новые файлы**: `alembic.ini`, `app/migrations/env.py`,
  `app/migrations/versions/0001_*.py`.
- **Зависимости**: `pyproject.toml` += `alembic` (runtime, т.к. запуск из
  `startup.sh`).
- **Деплой**: `startup.sh` — добавить `alembic upgrade head`.
- **БД**: схема пересоздаётся; прод-данные теряются (приемлемо).
- **Документация**: `AGENTS.md` — актуализировать раздел про миграции БД.
