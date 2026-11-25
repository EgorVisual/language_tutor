## 1. Миграция БД

- [x] 1.1 Создать ревизию Alembic, удаляющую колонку `cards.difficulty` (`op.drop_column`), с обратным `add_column` в `downgrade`
- [x] 1.2 Применить миграцию локально: `cd app && alembic upgrade head`

## 2. Бэкенд: удаление ИИ-скоринга

- [x] 2.1 Удалить пакет `services/decks/difficulty_scoring/` (scorer, openrouter_scorer, prompt, `__init__`)
- [x] 2.2 Убрать `DifficultyScorer` и операцию `score` из `services/decks/processing/service.py` (`VALID_OPERATIONS` → `["translate"]`, удалить `_score_cards` и `scored`/`score_failed`)
- [x] 2.3 Убрать инжект `OpenRouterDifficultyScorer` из `core/dependecies/decks.py`

## 3. Бэкенд: модель и репозитории

- [x] 3.1 Удалить поле `difficulty` из модели `domain/card/model.py` и колонку из `domain/card/admin.py`
- [x] 3.2 Удалить `classify_difficulty`, `difficulty_rank`, `difficulty_rank_expression`, `again_rank`, `again_rank_expression`, `FOCUS_ANY`, `VALID_FOCUSES` из `domain/difficulty.py` (сохранить `again_percent`)
- [x] 3.3 Убрать `difficulty`/`difficulty_focus` из `domain/repositories/card_repository.py` (фильтры, `_focus_order`, `update_difficulty`, параметр `difficulty`)
- [x] 3.4 Убрать `avg_difficulty`/`scored`/`unscored` из `domain/repositories/deck_repository.py`

## 4. Бэкенд: контракты API и сервисы

- [x] 4.1 Обновить `services/cards/schemes/card_schemes.py` и `services/cards/mappers/card_mapper.py` — убрать `difficulty`
- [x] 4.2 Убрать `difficulty_focus` и параметр `difficulty` из `services/cards/service.py` и `services/cards/utils/session_ordering.py`
- [x] 4.3 Обновить `api/v1/routes/cards.py` — убрать `difficulty_focus` и `difficulty` из запросов
- [x] 4.4 Обновить `api/v1/scheme/decks.py` — `ProcessDeckRequest` (только `translate`, без `limit`), `ProcessDeckResponse` (без `scored`), убрать `difficulty` из `ExportField`
- [x] 4.5 Обновить `api/v1/routes/decks.py` — убрать передачу `limit`, скорректировать валидацию операций
- [x] 4.6 Убрать `avg_difficulty`/`scored_count`/`unscored_count` из `services/decks/mappers/deck_mapper.py` и схем колоды

## 5. Фронтенд

- [x] 5.1 Убрать бейдж «Difficulty (AI): N/10» и ручную правку сложности в редакторе карты (`templates/index.html`)
- [x] 5.2 Убрать панель «Rate difficulty»/«Process cards» с операцией `score` и ползунком лимита; оставить только перевод
- [x] 5.3 Убрать фильтр «Difficulty focus» из модалки практики и запроса сессии
- [x] 5.4 Убрать поле `difficulty` из экспорта и сводку сложности колоды
- [x] 5.5 Удалить неиспользуемые i18n-ключи из `languages/*/ui.json`

## 6. Тесты и качество

- [x] 6.1 Обновить/удалить тесты, покрывающие скоринг сложности, `difficulty_focus` и поле `difficulty`
- [x] 6.2 Добавить тест: операция `translate` переводит все карточки без перевода (включая > 50 карт) за один вызов
- [x] 6.3 Прогнать `ruff check --fix . && ruff format .`, `mypy .`, `pytest -x -q`
