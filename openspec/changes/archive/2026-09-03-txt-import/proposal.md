## Why

Существует экспорт Anki в формате TXT (таб-разделённый файл с заголовком `#separator:tab`). Это основной формат обмена между деками Anki. Система поддерживает только импорт APKG (ZIP-архивов), но не TXT. Импорт TXT позволит загружать карточки из любого экспорта Anki без конвертации.

Кроме того, текущая модель Card не хранит транскрипцию (IPA) — она теряется при импорте. Это критичная информация для карточек английского языка.

## What Changes

- **Новый эндпоинт импорта TXT**: `POST /api/v1/decks/{deck_id}/import-txt` — приём TXT-файла, парсинг, импорт карточек в указанную колоду
- **Парсер TXT-файлов**: динамическое определение полей (слово, транскрипция, описание/пример) по паттернам контента, независимо от формата конкретной деки
- **Новое поле Card.transcription**: опциональная IPA-транскрипция (nullable String), отображается на лицевой стороне карточки
- **Авто-миграция БД**: `ALTER TABLE cards ADD COLUMN IF NOT EXISTS transcription`
- **Фронтенд**: обновление UI карточек — показ транскрипции на лицевой стороне, two-block layout на обороте (description + example), кнопка импорта TXT

## Capabilities

### New Capabilities
- `txt-import`: Импорт карточек из TXT-файлов Anki. Включает парсинг заголовка (`#separator`, `#guid column`, `#notetype column`, `#tags column`), динамическую классификацию полей (слово, транскрипция, описание), фильтрацию медиа (звук, картинки) и метаданных (guid, notetype, tags), обработку ошибок с отчётом.

### Modified Capabilities
- `cards/spec.md`: Добавление опционального поля `transcription` в модель Card и API-ответы. Изменение отображения карточки при тренировке (лицевая сторона: front + transcription).

## Impact

- **Backend**: новый модуль `txt_parser.py` в `app/ai_language_tutor/services/decks/utils/`, новый route в `routes/decks.py`, миграция `CardRepository`
- **Frontend**: обновление `index.html` — отображение transcription на карточке, кнопка TXT-импорта, progress bar
- **DB**: новая колонка `transcription` в таблице `cards` (nullable, обратно совместима)
- **API**: новый endpoint `POST /api/v1/decks/{deck_id}/import-txt`, расширение ответа карточек полем `transcription`
