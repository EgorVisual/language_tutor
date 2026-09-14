## 1. Миграция БД

- [x] 1.1 Добавить поле `difficulty = Column(Integer, nullable=True)` в модель `Card` (`app/ai_language_tutor/domain/models/card.py`)
- [x] 1.2 Сгенерировать Alembic-миграцию в `app/` (`alembic revision --autogenerate -m "add card difficulty"`) и применить `alembic upgrade head`

## 2. Backend: контракты и карты

- [x] 2.1 Добавить `difficulty: card.difficulty` в `CardMapper.to_dict` (`app/ai_language_tutor/services/cards/mappers/card_mapper.py`)
- [x] 2.2 Добавить `difficulty: int | None` в `CardDTO` (`app/ai_language_tutor/services/cards/schemes/card_schemes.py`)
- [x] 2.3 Добавить опциональное поле `difficulty: int | None = Field(default=None, ge=1, le=10)` в `CreateCardRequest` (`app/api/v1/scheme/cards.py`, применяется и для POST, и для PUT)
- [x] 2.4 Добавить параметр `difficulty` и его сохранение в `CardService.create_card` и `CardService.update_card` (`app/ai_language_tutor/services/cards/service.py`)
- [x] 2.5 Добавить `difficulty` в `CardRepository.create` и новый метод `CardRepository.update_difficulty(card_id, value)` (`app/ai_language_tutor/domain/repositories/card_repository.py`)
- [x] 2.6 Пробросить `difficulty` из тела запроса в `routes/cards.py` (POST `/cards/`, PUT `/cards/{id}`)

## 3. Backend: сводная статистика колод

- [x] 3.1 Расширить `DeckRepository.fetch_with_stats(now)` агрегатами `avg_difficulty`, `scored_count`, `unscored_count` (`app/ai_language_tutor/domain/repositories/deck_repository.py`)
- [x] 3.2 Добавить поля `avg_difficulty`, `scored_count`, `unscored_count` в `DeckMapper.to_dict` и `DeckDTO` (`app/ai_language_tutor/services/decks/mappers/deck_mapper.py`, `app/ai_language_tutor/services/decks/schemes/deck_schemes.py`)
- [x] 3.3 Пробросить новые агрегаты из `DeckService.list_decks()` в маппер

## 4. Backend: AI-скоринг сложности

- [x] 4.1 Создать пакет `app/ai_language_tutor/services/decks/difficulty_scoring/` с абстракцией `DifficultyScorer` и DTO результата (`scorer.py`, `__init__.py`)
- [x] 4.2 Реализовать `OpenRouterDifficultyScorer`: батчи (`BATCH_SIZE = 50`), промпт (front+back, шкала 1–10, JSON-массив), толерантный парсинг ответа (вырезание `[...]`, сопоставление по `word`/индексу) и нормализация оценки в `max(1, min(10, int(score)))` (`openrouter_scorer.py`, `prompt.py`)
- [x] 4.3 Реализовать `DifficultyScoringService`: выборка карт (при `rescore_all=false` — только `difficulty IS NULL`, при `true` — все), опциональный `limit` (только первые N неоценённых), ранний выход при пустой выборке, применение оценок через `CardRepository.update_difficulty`, подсчёт `{scored, failed, total, rescore_all}` (`service.py`)
- [x] 4.4 Добавить `ScoreComplexityRequest {rescore_all: bool = False, limit: int | None = Field(default=None, ge=1, le=1000)}` и `ScoreComplexityResponse` в схемах API (`app/api/v1/scheme/decks.py`)
- [x] 4.5 Добавить эндпоинт `POST /api/v1/decks/{deck_id}/score-complexity` с проверкой 404 при отсутствии колоды (`app/api/v1/routes/decks.py`)
- [x] 4.6 Добавить DI-провайдер `get_difficulty_scoring_service` (`app/core/dependecies/decks.py`)

## 5. Frontend (`app/templates/index.html`)

- [x] 5.1 Добавить кнопку запуска оценки сложности в `deck-detail-header` (иконка «⚡»), отключение кнопки на время обработки (защита от повторного клика) и повторное включение по завершении
- [x] 5.2 Реализовать панель с ползунком выбора количества оцениваемых карт (макс. — число неоценённых), запуск `POST /api/v1/decks/{deck_id}/score-complexity` с `rescore_all=false` и выбранным `limit`, индикатор прогресса (переиспользовать контейнер `import-progress`) и обновление списка карт + сводки после ответа
- [x] 5.3 Реализовать режим переоценки всех карт (`rescore_all=true`, запускается когда неоценённых карт нет) с явным `confirm()` перед запуском
- [x] 5.4 Добавить функцию цветового бейджа сложности (`N/10`) по градациям 1–2/3–4/5–6/7–8/9–10 и отобразить его на карточке в `buildCardItem` (строка фронта)
- [x] 5.5 Добавить бейдж сложности на лицевую сторону карты при тренировке в `showNextCard` (если `difficulty` не null)
- [x] 5.6 Добавить селектор сложности («no score» → `null` по умолчанию, 1–10 с подписями) в форму добавления карты (`add-card-form`) и в режим редактирования `buildCardItem(card, true)`; пробросить `difficulty` в POST и PUT
- [x] 5.7 Добавить строку сводки колоды в `deck-detail-header`: количество карт, количество к тренировке, средняя сложность и «оценено N из M» (из загруженного `decks[]`); скрытие средней сложности, если оценённых карт нет

## 6. Проверка

- [x] 6.1 Прогнать `poetry run ruff check .` и `poetry run mypy app/` (ruff/mypy из `.venv/bin/` вместо poetry)
- [x] 6.2 Проверить сценарии спецификации вручную: оценка неоценённых, переоценка всех, пустая колода (0 вызовов LLM), неуспешный парсинг (пропуск и `failed`), 404 для несуществующей колоды, отображение бейджа и сводки, защита от повторного клика