## 1. Данные и миграция

- [x] 1.1 Добавить колонку `translation = Column(Text, nullable=True)` в модель `Card` (`app/ai_language_tutor/domain/models/card.py`)
- [x] 1.2 Создать Alembic-ревизию `add_translation_to_cards` в `app/migrations/versions/` (nullable, по образцу `add_part_of_speech_to_cards.py`)
- [x] 1.3 Добавить `translation` в `CardMapper.to_dict` (`services/cards/mappers/card_mapper.py`)
- [x] 1.4 Добавить `translation` в `CardDTO` (`services/cards/schemes/card_schemes.py`) и в `CreateCardRequest`/`UpdateCardCommand` (`api/v1/scheme/cards.py`, `card_schemes.py`)

## 2. Абстракция переводчика

- [x] 2.1 Создать `services/decks/translation/translator.py`: `TranslatedWord` и ABC `WordTranslator.translate_batch(words: list[tuple[str, str]]) -> list[TranslatedWord]`
- [x] 2.2 Создать `services/decks/translation/prompt.py`: EN→RU батч-промпт, требующий JSON-массив `[{"word": ..., "translation": ...}]`
- [x] 2.3 Создать `services/decks/translation/openrouter_translator.py`: `OpenRouterWordTranslator` через `core/openrouter.py`, толерантный парсинг JSON (по образцу `OpenRouterDifficultyScorer`)
- [x] 2.4 Вынести общий парсер JSON-массива из `openrouter_scorer.py` в переиспользуемую утилиту и подключить в скорер и переводчик

## 3. On-demand перевод карты

- [x] 3.1 Добавить метод `CardService.translate_card(card_id)` (возврат существующего, иначе вызов `WordTranslator`, сохранение, возврат; `None`/404 при отсутствии карты)
- [x] 3.2 Прокинуть `translator` в `CardService.__init__` (по образцу `parser`/`scheduler`) и обновить DI `core/dependecies/cards.py`
- [x] 3.3 Добавить роут `POST /api/v1/cards/{card_id}/translate` в `api/v1/routes/cards.py` (+ схема ответа), обработать 404 и ошибку LLM
- [x] 3.4 Добавить `translation` в обработку create/update в `CardService` (`create_card`, `update_card`) и роутах

## 4. Массовая обработка деки

- [x] 4.1 Создать `services/decks/processing/service.py`: `DeckProcessingService` с операциями `score`/`translate`, `overwrite_all`, `limit`, сборкой статистики (`scored`, `translated`, `failed`, `total`, `overwrite_all`)
- [x] 4.2 Обобщить выбор карт: для `score` — карты без `difficulty`, для `translate` — без `translation`; при `overwrite_all` — все карты
- [x] 4.3 Заменить роут `POST /decks/{deck_id}/score-complexity` на `POST /decks/{deck_id}/process` в `api/v1/routes/decks.py`; валидация непустого `operations` (422) и 404 для несуществующей деки
- [x] 4.4 Обновить схемы запроса/ответа обработки в `api/v1/scheme/decks.py`
- [x] 4.5 Обновить DI `core/dependecies/decks.py`: `get_deck_processing_service` + провайдер `WordTranslator`

## 5. Фронтенд: формы карточки

- [x] 5.1 Добавить поле перевода в форму добавления карты (`app/templates/index.html`, `#add-card-form`) и в отправку `POST /cards/`
- [x] 5.2 Добавить поле перевода в форму редактирования карты (`buildCardItem`, editing) и в `PUT /cards/{card_id}`
- [x] 5.3 Очищать/сбрасывать поле перевода после добавления карты

## 6. Фронтенд: практика

- [x] 6.1 Добавить блок перевода на обратную сторону карты в `showNextCard` (скрыт до "Show answer")
- [x] 6.2 Реализовать отображение перевода читаемым текстом без размытия; при наличии перевода кнопку запроса скрывать
- [x] 6.3 При отсутствии перевода показывать кликабельную кнопку «Перевод»; по клику вызывать `POST /cards/{id}/translate`, показывать индикатор, при успехе рендерить текст и скрывать кнопку, при ошибке — сообщение и оставить кнопку

## 7. Фронтенд: меню обработки деки

- [x] 7.1 Заменить панель оценки (`#difficulty-panel`) на меню с мультивыбором операций (оценить / перевести) и ползунком `limit`
- [x] 7.2 Добавить режим «переделать всё» с подтверждением
- [x] 7.3 Обновить вызов на `POST /decks/{id}/process` с `{ operations, overwrite_all, limit }`, блокировать повторный запуск, обновлять список и сводку после завершения

## 8. Проверка и качество

- [x] 8.1 Покрыть тестами `WordTranslator` (парсинг JSON, пропуск нераспарсенных), `CardService.translate_card` (кэш, 404, ошибка LLM) и `DeckProcessingService` (операции, `overwrite_all`, статистика)
- [x] 8.2 Прогнать `poetry run ruff check .` и `poetry run mypy app/`
- [x] 8.3 Проверить миграцию: `alembic upgrade head` и `alembic downgrade -1` в `app/`
- [x] 8.4 Ручная проверка сквозного сценария: импорт/создание карты → обработка (перевод) → практика с читаемым переводом и on-demand запросом через кнопку «Перевод»
