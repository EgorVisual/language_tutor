## 1. Схемы и парсер нативного формата

- [x] 1.1 Добавить Pydantic-схемы в `app/api/v1/scheme/decks.py`: `DeckExportRequest` (allowed-набор полей), `DeckImportResponse` (отчёт: imported, failed, duplicate_skipped, total_attempted, errors, has_more_errors, error_count, processing_time_seconds, cards_per_second)
- [x] 1.2 Создать `app/ai_language_tutor/services/decks/utils/deck_file_parser.py` по образцу `apkg_parser.py`: константа `DECK_FILE_FORMAT = "language-tutor-deck"`, `SUPPORTED_VERSION = 1`, dataclass-результат `(cards, total, parse_errors)`, валидация `format`/`version`/структуры, лимиты длины полей (front ≤ 500, back ≤ 2000), лимит количества карточек ≤ 100 000, игнор неизвестных ключей
- [x] 1.3 Написать тесты парсера: валидный файл, неверный `format`, неподдерживаемая `version`, невалидный JSON, карточки без front/back, превышение лимитов, неизвестные ключи, пустой `cards`

## 2. Экспорт на бэкенде

- [x] 2.1 Реализовать `DeckService.export_deck(deck_id, user_id, fields)`: загрузка колоды и карт через существующие репозитории (404 при чужой/несуществующей колоде), фильтрация полей по белому списку (`difficulty` — только запрошенный и не `null`), сборка файла (`format`, `version`, `exported_at`, `deck.name`, `included_fields`, `cards`), без SRS-полей, `daily_goal` и идентификаторов
- [x] 2.2 Реализовать санитизацию имени файла (safe-имя из имени колоды, пусто → `deck`, расширение `.deck.json`, `filename*` по RFC 5987)
- [x] 2.3 Добавить роут `POST /api/v1/decks/{deck_id}/export` в `app/api/v1/routes/decks.py`: `current_user`, валидация `DeckExportRequest` (422 на неизвестные поля), ответ `Response` с `Content-Disposition: attachment` и `application/json; charset=utf-8`
- [x] 2.4 Написать тесты экспорта: набор полей по умолчанию, только обязательные, с `difficulty`, отсутствие личных полей в любом варианте, 404 для чужой колоды, 422 для неизвестного поля, имя файла для кириллического названия

## 3. Импорт на бэкенде

- [x] 3.1 Реализовать `DeckService.import_deck_file(deck_id, user_id, file_content, card_service)`: лимит 50 MB → парсер → создание карточек через `CardService.create_card` (свежее SRS-состояние, дедуп по `front` через `CardAlreadyExistsError` → `duplicate_skipped`, ошибки карточек → `failed` + строки ошибок с капом и `has_more_errors`), метрики времени
- [x] 3.2 Добавить роут `POST /api/v1/decks/{deck_id}/import-deck` (multipart, `file`) в `app/api/v1/routes/decks.py` с маппингом ошибок в HTTP по образцу `import-apkg` (404 — нет колоды/чужая, размер — отдельная ошибка, неверный формат — ошибка валидации)
- [x] 3.3 Написать тесты импорта: успешный импорт, строгий skip дубликатов (существующих и внутри файла), ошибки отдельных карточек без прерывания, 50 MB лимит, неверный `format`/`version`/JSON → ни одной карточки, 404 для чужой колоды, готовность карточек к тренировке (нулевой интервал)

## 4. Frontend: экспорт

- [x] 4.1 Добавить пункт «Export» в группу «Manage» меню `⋮` колоды (`app/templates/index.html`)
- [x] 4.2 Реализовать модальное окно экспорта: неотключаемые front/back (locked), чекбоксы example/transcription/part_of_speech/translation (ВКЛ по умолчанию), difficulty (ВЫКЛ по умолчанию), кнопки «Скачать»/«Отмена», закрытие по Escape/крестику
- [x] 4.3 Реализовать скачивание: `fetch POST /api/v1/decks/{id}/export` → blob → `URL.createObjectURL` → `<a download>` → `revokeObjectURL`, имя файла берётся из `Content-Disposition`
- [ ] 4.4 Проверить вёрстку модалки на ≤ 768 px (bottom sheet поведение меню и модалок не ломается)

## 5. Frontend: импорт

- [x] 5.1 Добавить третью опцию «Deck file (.deck.json)» в модалку Unified Import с `accept=".deck.json"` (рядом с «APKG (Anki)» и «TXT (tab-separated)»)
- [x] 5.2 Подключить обработчик загрузки по образцу существующих `import-apkg`/`import-txt`: прогресс (загрузка → импорт → завершение), рендер отчёта `DeckImportResponse` в модальном окне, обработка сетевых ошибок и превышения лимита

## 6. Проверка

- [x] 6.1 `poetry run ruff check .` и `poetry run mypy app/` без новых ошибок
- [x] 6.2 Прогнать существующие тесты и новые (pytest), убедиться что отчёт и UX импорта совпадают с Anki-путём
- [ ] 6.3 Ручная сквозная проверка: экспорт деки → правка файла в редакторе → импорт в другую колоду/другим пользователем → карточки свежие, личных полей в файле нет
