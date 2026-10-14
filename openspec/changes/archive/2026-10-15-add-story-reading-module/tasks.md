## 1. Данные и миграция

- [x] 1.1 Добавить в `Card` колонки `lapses` (Integer, not null, default 0) и `review_count` (Integer, not null, default 0)
- [x] 1.2 Создать ORM-модель `Story` (id UUID str PK, deck_id FK→decks c CASCADE и index, title, size, level, sentences JSONB, target_words JSONB, created_at, updated_at)
- [x] 1.3 Экспортировать `Story` из `ai_language_tutor/domain/models/__init__.py`
- [x] 1.4 Сгенерировать Alembic-ревизию поверх HEAD `677d79293606`: таблица `stories` + колонки `cards.lapses`, `cards.review_count`
- [x] 1.5 Добавить в миграцию data-backfill `UPDATE cards SET review_count = repetitions` и корректный downgrade
- [x] 1.6 Прогнать `alembic upgrade head` и убедиться, что схема применяется на чистой БД

## 2. Счётчики пользовательской сложности

- [x] 2.1 Обновлять `review_count += 1` при каждой тренировке и `lapses += 1` при оценке `again` в `CardService.review_card` (`services/cards/service.py`)
- [x] 2.2 Добавить `lapses` и `review_count` в `card_to_dict` / `CardMapper` (`services/cards/mappers/card_mapper.py`)
- [x] 2.3 Обновить unit/integration-тесты тренировки карты под новые счётчики

## 3. Generator и промпты историй

- [x] 3.1 Описать `StoryGenerator` (ABC) и DTO `GeneratedStory` (`title`, `sentences: list[(en, ru)]`) по образцу `DifficultyScorer`
- [x] 3.2 Реализовать `OpenRouterStoryGenerator`: прямой вызов `openrouter_client.chat.completions.create`, `temperature≈0.9`, без явного `max_tokens`, парсинг JSON-объекта
- [x] 3.3 Добавить `parse_json_object` рядом с `parse_json_array` в `services/decks/utils/llm_json.py`
- [x] 3.4 Написать промпт истории (`story_generation/prompt.py`): уровень (+таблица размеров), целевые слова дословно, требование завершённой сюжетной дуги, формат JSON, заголовок 2–6 слов
- [x] 3.5 Добавить валидацию результата (непустые title и пары en/ru) и повторные запросы при невалидном ответе (до 3 попыток)
- [x] 3.6 Реализовать пул `(жанр, место, тон)` и выбор случайной комбинации для разнообразия

## 4. StoryService, репозиторий, подбор слов

- [x] 4.1 Создать `StoryRepository` (create, fetch_by_id, fetch_by_deck, delete)
- [x] 4.2 Реализовать `StoryService.generate(deck_id, size, level)`: проверка деки, подбор целевых слов бакетами (Ошибки → Новые → Тяжёлые), жребий, анти-повтор по последним заголовкам, вызов генератора, сохранение
- [x] 4.3 Реализовать методы `list_stories`, `get_story`, `delete_story`
- [x] 4.4 Реализовать подбор целевых слов: квоты по размеру (6/12/20) и границы бакетов (`lapses>0`, `review_count==0`, `ease_factor<2.3`)
- [x] 4.5 Добавить маппер/dict-сериализацию истории (лёгкая для списка, полная для просмотра)
- [x] 4.6 Добавить DI-фабрики `get_story_service()` (и генератор) в `core/dependecies/`
- [x] 4.7 Написать тесты подбора целевых слов (приоритеты бакетов, пустая дека, квоты)

## 5. Story API

- [x] 5.1 Добавить схемы запросов/ответов в `api/v1/scheme/stories.py` (генерация, список, полная история, save-card)
- [x] 5.2 Реализовать роуты `POST /api/v1/stories/`, `GET /api/v1/stories/?deck_id=`, `GET /api/v1/stories/{id}`, `DELETE /api/v1/stories/{id}`
- [x] 5.3 Реализовать `POST /api/v1/stories/{id}/save-card`: перевод выделенного текста, создание карточки в деке истории (`front`/`back`/`translation`/`example`), дедуп → 409
- [x] 5.4 Реализовать `POST /api/v1/translate/` (`{text}` → `{translation}`) на базе `WordTranslator`
- [x] 5.5 Зарегистрировать роуты в `api/v1/router.py`
- [x] 5.6 Написать integration-тесты роутов (успех, 404 дека/история, 409 дубликат, 422 параметры)

## 6. Frontend: генерация и список историй

- [x] 6.1 Добавить кнопку `📖 Story` в шапку деки (`app/templates/index.html`)
- [x] 6.2 Реализовать модалку параметров: сегменты размера (small/medium/large, дефолт medium) и уровня (1–5, дефолт 3)
- [x] 6.3 Реализовать вызов `POST /api/v1/stories/` с индикатором загрузки и обработкой ошибок
- [x] 6.4 Отобразить в модалке список последних историй деки (`GET /api/v1/stories/?deck_id=`), открытие и удаление истории

## 7. Frontend: режим чтения

- [x] 7.1 Реализовать полноэкранный reading view: заголовок, метаданные, предложения с переводом в blur
- [x] 7.2 Реализовать per-sentence раскрытие/скрытие перевода по клику (независимо для каждого предложения)
- [x] 7.3 Реализовать всплывающую панель по выделению (`window.getSelection` + позиционирование по `Range.getBoundingClientRect`)
- [x] 7.4 Действие «Перевести» через `POST /api/v1/translate/` с показом результата в панели
- [x] 7.5 Действие «В деку» через `POST /api/v1/stories/{id}/save-card` с подтверждением и обработкой 409
- [ ] 7.6 Проверить работу выделения и blur на мобильном размере экрана

## 8. Проверка и качество

- [x] 8.1 Прогнать `poetry run ruff check .` и `poetry run mypy app/`, устранить замечания
- [x] 8.2 Прогнать тесты (`pytest`), убедиться в зелёном прогоне
- [ ] 8.3 Ручная проверка end-to-end: генерация small/medium/large, уровни 1–5, чтение, перевод, добавление в деку, повторное открытие сохранённой истории
- [ ] 8.4 Проверить разнообразие: несколько подряд генераций для одной деки дают разные истории
