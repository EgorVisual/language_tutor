## Why

Пользователи хотят делиться своими деками с другими участниками сервиса. Сейчас импорт существует только для форматов Anki (APKG, TXT), а экспорта нет вовсе: поделиться колодой, собранной в системе, невозможно. Нужен самодостаточный нативный формат файла, который открывается в текстовом редакторе для ручных правок, и обратный импорт, встроенный в существующий UX импорта.

## What Changes

- Экспорт дека в нативный JSON-файл (`<имя-дека>.deck.json`) с выбором экспортируемых полей.
- В файл НИКОГДА не попадает личный прогресс (SRS-состояние: `ease_factor`, `interval_minutes`, `repetitions`, `due_at`, `review_count`, `lapses`, `daily_goal_counted_on`) и личные настройки (`decks.daily_goal`, `id`, `user_id`).
- Опциональные поля контента: `example`, `transcription`, `part_of_speech`, `translation` (по умолчанию включены) и AI-оценка сложности `difficulty` (по умолчанию выключена, только по выбору пользователя).
- Импорт файла в существующую колоду через тот же Unified Import, что и APKG/TXT: прогресс, отчёт и стратегия «строго skip» при дубликатах идентичны Anki-импорту.
- Импортируемые карточки создаются всегда «свежими» (SRS-состояние не восстанавливается): `ease_factor=2.5`, `interval=0`, `repetitions=0`, `due_at=now`.
- Ограничение размера файла — 50 MB (и на экспорт, и на импорт).
- Новый пункт формата в модальном окне Unified Import.

## Capabilities

### New Capabilities

- `decks/export-import`: экспорт дека в нативный JSON-файл с поле-селекцией и импорт такого файла в существующую колоду (формат, валидация, отчёт, дедупликация, UI).

### Modified Capabilities

- `decks`: пункт «Import» в группе «Manage» меню колоды — модальное окно выбора формата расширяется третьим вариантом (нативный JSON); в группу «Manage» добавляется пункт «Export».

## Impact

- **API**: новый `POST /api/v1/decks/{deck_id}/export` (JSON-тело с набором полей, ответ — файл `Content-Disposition: attachment`), новый `POST /api/v1/decks/{deck_id}/import-deck` (multipart, лимит 50 MB).
- **Backend**: `DeckService` (новые методы экспорта/импорта), новый парсер нативного формата в `services/decks/utils/`, Pydantic-схемы в `api/v1/scheme/decks.py`, роуты в `api/v1/routes/decks.py`.
- **Frontend**: `app/templates/index.html` — модалка экспорта с чекбоксами полей, расширение модалки Unified Import третьим форматом, экспорт в меню `⋮` дека.
- **БД**: без изменений (новых таблиц/колонок нет).
- **Спеки**: новая `openspec/specs/decks/export-import/spec.md`, дельта к `openspec/specs/decks/spec.md`.
