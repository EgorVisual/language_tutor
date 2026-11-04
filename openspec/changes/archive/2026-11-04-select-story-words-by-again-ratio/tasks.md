## 1. Логика отбора целевых слов

- [x] 1.1 В `app/ai_language_tutor/services/stories/selection.py` заменить бакет «Ошибки» (`lapses > 0` по абсолютному `lapses`) на бакет «Сложные по доле `again`»: карточки с `review_count > 0`, отсортированные по убыванию `lapses / review_count`, при равной доле — по убыванию `lapses`, затем по убыванию `created_at`
- [x] 1.2 Сохранить бакеты «Новые» (`review_count == 0`, по убыванию `created_at`) и «Тяжёлые» (`ease_factor < 2.3`, по возрастанию `ease_factor`) и последовательный добор до квоты с дедупликацией по `card.id`
- [x] 1.3 Убедиться, что квоты `TARGET_WORD_QUOTAS`, константа `HARD_EASE_THRESHOLD` и сигнатура `select_target_words(cards, size)` не изменились

## 2. Тесты

- [x] 2.1 Актуализировать `tests/unit/test_story_selection.py`: приоритет по убыванию доли `again`, tie-break по `lapses`, добор новыми после слов с долей, добор тяжёлыми, пустая дека, отсутствие дублирования, лимит квоты
- [x] 2.2 Пересмотреть `test_cards_above_ease_threshold_are_excluded` под новое поведение (стабильная карточка с `review_count > 0` теперь может попадать в `target_words` при нехватке карточек)
- [x] 2.3 Убедиться, что остальные тесты историй (`test_story_prompt.py`, интеграционные `test_story_service.py`, `test_stories_api.py`, `test_story_genre_persistence.py`) остаются зелёными

## 3. Проверка

- [x] 3.1 Запустить `ruff check --fix . && ruff format .`
- [x] 3.2 Запустить `mypy .`
- [x] 3.3 Запустить `pytest -x -q`
