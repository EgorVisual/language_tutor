**Issue:** #84 (FL-03)

## Why

Современные версии Anki (2.1.50+) пишут данные колоды в `collection.anki21b` — zstd-сжатый SQLite с нормализованной схемой, а лежащий рядом `collection.anki2` является заглушкой с единственной заметкой «Please update to the latest Anki version…». Текущий парсер читает только `collection.anki2`, поэтому импорт таких `.apkg`-колод падает с ошибкой «requires Anki update», и реальные карточки не загружаются.

## What Changes

- Добавить определение формата файла внутри `.apkg`: `collection.anki21b` против `collection.anki2`.
- Добавить распаковку zstd и чтение нормализованной схемы Anki 2.1.50+ (таблицы `notes`, `cards`, `notetypes`, `fields`, `templates`, `decks`, `tags`).
- Сохранить fallback на `collection.anki2` для старых колод.
- Распознавать заглушку `collection.anki2` и не выдавать ложную ошибку «requires Anki update» при наличии `collection.anki21b`.

## Capabilities

### New Capabilities

Нет.

### Modified Capabilities

- `decks/apkg-import`: расширение требований к импорту APKG — поддержка нового формата `collection.anki21b` с сохранением обратной совместимости со старым `collection.anki2` и распознаванием заглушки.

## Impact

- **Код**: `app/ai_language_tutor/services/decks/utils/apkg_parser.py` (определение формата, чтение `anki21b`, fallback), `app/ai_language_tutor/services/decks/service.py` (`DeckService.import_apkg`).
- **Зависимости**: добавление zstd-зависимости (лицензия/сборка) в `pyproject.toml`.
- **Спеки**: delta к `openspec/specs/decks/apkg-import/spec.md`.
- **Тесты**: новые тесты парсера на колоду `collection.anki21b` (фикстура `cards_file/4000 Essential English Words.apkg`) и регрессия на `collection.anki2`.
- **Не затрагивается**: схема БД, миграции, UI.
