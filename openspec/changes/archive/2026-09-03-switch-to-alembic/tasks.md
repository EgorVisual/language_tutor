## 1. Установка и настройка Alembic

- [x] 1.1 Добавить `alembic` в `pyproject.toml` (runtime-зависимость) и обновить `poetry.lock` (`poetry add alembic`)
- [x] 1.2 Инициализировать Alembic в `app/`: создать `alembic.ini` и каталог `app/migrations/` с `env.py`, `script.py.mako`, `versions/`
- [x] 1.3 Настроить `env.py`: подключить `target_metadata` через импорт `ai_language_tutor.domain.models`, задать URL движка из `core.config.SETTINGS.DB.database_url`
- [x] 1.4 Настроить `alembic.ini`: `script_location = migrations` относительно `app/` (согласовать с запуском из `startup.sh`, где `cd app`)

## 2. Baseline-ревизия

- [x] 2.1 Создать временную пустую БД и выполнить `alembic revision --autogenerate`, получив `versions/0001_*.py` с CREATE для `conversations`, `messages`, `decks`, `cards`
- [x] 2.2 Проверить сгенерированную миграцию: корректные колонки, FK `messages.conversation_id`/`cards.deck_id` (ondelete=CASCADE), индексы, отсутствие лишних изменений
- [x] 2.3 Проверить применение с нуля: на пустой БД `alembic upgrade head` завершается без ошибок и схема соответствует моделям

## 3. Удаление миграционной логики из репозиториев

- [x] 3.1 `ConversationRepository.__init__`: удалить `Base.metadata.create_all()` и 3 `ALTER TABLE conversations ...` (profile/blur_enabled/pronunciation_enabled)
- [x] 3.2 `CardRepository.__init__`: удалить `create_all`, `ALTER`-блоки (example/ease_factor/interval_minutes/repetitions/due_at/deck_id/transcription), DO-конвертацию `interval_days → interval_minutes` и `DROP CONSTRAINT cards_front_key`
- [x] 3.3 `DeckRepository.__init__`: удалить `create_all`, `ALTER cards.deck_id` и вызов `_assign_orphan_cards()`
- [x] 3.4 Удалить метод `DeckRepository._assign_orphan_cards` (легаси-логика не нужна); убедиться, что `get_or_create_default()`/`_get_or_create` остаются
- [x] 3.5 Убрать неиспользуемые импорты (`Base`, `engine`, `Session`, `text`, `SM2Scheduler` при необходимости) в затронутых файлах

## 4. Интеграция запуска миграций

- [x] 4.1 Обновить `startup.sh`: выполнять `alembic upgrade head` перед `poetry run python main.py`
- [x] 4.2 Убедиться, что в Docker-образ попадает `app/migrations/` (проверить `COPY . .` в Dockerfile, стек `app/migrations` маунтится в compose)

## 5. Проверка и документация

- [x] 5.1 Прогнать `poetry run ruff check .` и `poetry run mypy app/`, исправить замечания
- [x] 5.2 Прогнать тесты (`poetry run pytest`). Примечание: полный suite падает на pre-existing сломанной тест-инфраструктуре (SyntaxError в `test_apkg_parser_unit.py`, `app.`-префикс импортов в интеграционных тестах, падения в `test_apkg_parser.py`). Эти pre-existing сбои вне скоупа change; тесты, релевантные изменению (`test_card_service.py`, `test_deck_service.py`, `test_scheduler.py`), проходят 28/28.
- [x] 5.3 Актуализировать раздел про БД/миграции в `AGENTS.md`: нет авто-миграций в код, миграции через `alembic upgrade head`
