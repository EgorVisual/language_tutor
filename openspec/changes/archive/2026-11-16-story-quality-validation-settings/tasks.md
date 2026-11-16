## 1. Настройки генерации историй

- [x] 1.1 Добавить модель `StoryGenerationSettings` (key/value) в `app/ai_language_tutor/domain/story/model.py` и константы `DEFAULT_*` (попытки валидации 2, `temperature` 0.9, квоты 5/10/15, `SIZE_SPECS`)
- [x] 1.2 Создать миграцию Alembic для `story_generation_settings` с seed дефолтов (голова `5d3e8a1f9b2c`), план миграции показать до правок
- [x] 1.3 Добавить репозиторий чтения настроек с fallback на дефолты (типизированный `StoryGenerationSettings`)
- [x] 1.4 Добавить sqladmin ModelView для `story_generation_settings` и зарегистрировать в `app/ai_language_tutor/domain/admin.py`

## 2. Валидатор качества

- [x] 2.1 Создать `app/ai_language_tutor/services/stories/validation/` с `ValidationResult` (типы нарушений и описание)
- [x] 2.2 Реализовать в `StoryValidator` проверку покрытия целевых слов
- [x] 2.3 Реализовать в `StoryValidator` лимит повторов по леммам (нормализация по форме слова, служебные слова освобождены)
- [x] 2.4 Реализовать в `StoryValidator` проверку повтора зачинов соседних предложений
- [x] 2.5 Реализовать в `StoryValidator` проверку завершённости и отсутствия мета-комментариев
- [x] 2.6 Реализовать в `StoryValidator` проверку длины и числа предложений по `SIZE_SPECS`

## 3. Квоты целевых слов

- [x] 3.1 Изменить `TARGET_WORD_QUOTAS` в `selection.py` на 5/10/15 и привязать к настройкам генерации

## 4. Repair-цикл и переработка промпта

- [x] 4.1 Добавить поле фидбека в `StoryRequest` (`generation/generator.py`)
- [x] 4.2 Добавить блок `_feedback_block` в `prompt.py` и включить его в `build_story_prompt`
- [x] 4.3 Переработать промпт: естественное встраивание всех целевых слов, контроль повторов, варьирование зачинов
- [x] 4.4 Реализовать repair-цикл в `StoryService.generate`: валидация → фидбек → перегенерация до `validation_attempts`, сохранение лучшего варианта
- [x] 4.5 Возвращать результат валидации в ответе API генерации и писать в лог (без сохранения в БД)
- [x] 4.6 Передавать `temperature` из настроек в генератор вместо захардкоженной `STORY_TEMPERATURE`

## 5. Тесты

- [x] 5.1 Новый `tests/unit/test_story_validation.py`: покрытие, повторы, зачины, завершённость, объём
- [x] 5.2 Обновить `tests/unit/test_story_selection.py` под квоты 5/10/15
- [x] 5.3 Обновить `tests/unit/test_story_prompt.py` (фидбек-блок, зачины, повторы)
- [x] 5.4 Обновить `tests/unit/test_story_generator.py` (repair-цикл)
- [x] 5.5 Обновить интеграционные тесты сервиса и API историй (результат валидации, настройки)

## 6. Проверка качества

- [x] 6.1 Запустить `ruff check --fix . && ruff format .`, `mypy .`, `pytest -x -q`
- [ ] 6.2 Выполнить ручную выборочную генерацию и оценить качество по AC-01–AC-08
