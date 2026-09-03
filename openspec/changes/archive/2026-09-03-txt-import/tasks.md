## 1. Card Model — поле transcription

- [x] 1.1 Добавить `transcription = Column(String, nullable=True)` в `Card` ORM model (`app/ai_language_tutor/domain/models/card.py`)
- [x] 1.2 Добавить авто-миграцию `ALTER TABLE cards ADD COLUMN IF NOT EXISTS transcription` в `CardRepository.__init__`
- [x] 1.3 Обновить `card_to_dict()` в `card_mapper.py` — добавить ключ `transcription`
- [x] 1.4 Обновить `CardDTO` в `card_schemes.py` — добавить поле `transcription: str | None`

## 2. TXT Parser

- [x] 2.1 Создать `TxtParser` в `app/ai_language_tutor/services/decks/utils/txt_parser.py`
- [x] 2.2 Реализовать парсинг заголовка: `#separator`, `#html`, `#guid column`, `#notetype column`, `#tags column`
- [x] 2.3 Реализовать фильтрацию полей: `[sound:...]`, `<img...>`, пустые
- [x] 2.4 Реализовать детекцию слова: ≤3 слова, нет `[]<>`, нет POS-префиксов
- [x] 2.5 Реализовать детекцию транскрипции: IPA-символы + word_count match
- [x] 2.6 Реализовать объединение нескольких транскрипций через ` | `
- [x] 2.7 Реализовать сбор оставшихся полей в back через `\n\n`
- [x] 2.8 Очистка HTML-тегов из полей (reuse `_clean_html` из `apkg_parser.py`)

## 3. TXT Import Service + Route

- [x] 3.1 Добавить метод `import_txt()` в `DeckService` (аналог `import_apkg`)
- [x] 3.2 Добавить эндпоинт `POST /api/v1/decks/{deck_id}/import-txt` в `routes/decks.py`
- [x] 3.3 Добавить валидацию: расширение `.txt`, размер ≤50MB, наличие `#separator:`
- [x] 3.4 Добавить response model `TxtImportResponse` в `scheme/decks.py`
- [x] 3.5 Добавить DI-зависимость `get_txt_parser()` (если нужна) — не требуется, TxtParser используется внутри DeckService

## 4. CardService — поддержка transcription

- [x] 4.1 Обновить `CardService.create_card()` — параметр `transcription: str | None = None`
- [x] 4.2 Обновить `CardService.update_card()` — параметр `transcription`
- [x] 4.3 Обновить `CardService.collect_from_exchange()` — transcription=None для авто-карт (уже работает, т.к. параметр optional)
- [x] 4.4 Обновить `CreateCardCommand` / `UpdateCardCommand` — поле `transcription`

## 5. API Routes — поддержка transcription

- [x] 5.1 Обновить `CreateCardRequest` — поле `transcription: str | None = None`
- [x] 5.2 Обновить route `POST /api/v1/cards/` — проброс transcription
- [x] 5.3 Обновить route `PUT /api/v1/cards/{card_id}` — проброс transcription

## 6. Frontend — отображение transcription + TXT импорт

- [x] 6.1 Обновить `showNextCard()` — показ transcription под front (если есть)
- [x] 6.2 Добавить CSS для стилизации transcription (мелкий шрифт, серый цвет)
- [x] 6.3 Добавить кнопку TXT-импорта 📄 рядом с кнопкой APKG-импорта 📥
- [x] 6.4 Реализовать загрузку TXT-файла через fetch + FormData
- [x] 6.5 Реализовать progress bar для TXT-импорта (reuse существующий)
- [x] 6.6 Реализовать отображение отчёта после импорта (reuse UI от APKG)
- [x] 6.7 Обновить `parseCardResponse()` — обработка transcription в ответе API — функции не существует, transcription передаётся через `card_to_dict()` напрямую; фронт уже читает поле

## 7. Тестирование

- [x] 7.1 Протестировать TxtParser на реальном файле `All Decks.txt` (8183 строки) — 8181/8183 карточек, 0 parse-errors
- [x] 7.2 Проверить корректность классификации для всех 5 типов заметок — 4000 EEW, 4000 EEW Extra, TOEFL, 1000 Basic English Words, Basic
- [ ] 7.3 Проверить импорт в Docker-окружении — требует развёртывания на сервере, не выполняется в локальной среде
- [x] 7.4 Запустить `poetry run ruff check .` и `poetry run mypy app/` — только pre-existing ошибки; новых ошибок не внесено
