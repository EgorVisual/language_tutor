**Issue:** #80 (GR-06)

## Why

Сейчас фидбек упражнения «Составь предложение» ограничен вердиктом (`correct`/`partial`/`incorrect`) и короткой подсказкой `hint`: пользователь видит «неверно», но не понимает, в чём именно ошибка и как составить предложение правильно. Для тренировки грамматики этого мало — нужен подробный разбор ошибок с пояснением правила и итоговым корректным предложением.

## What Changes

- Расширение LLM-промпта оценки предложений: структурированный разбор ошибок по пунктам (`errors[]`), пояснение правила (`rule`), итоговое корректное предложение (`corrected_sentence`) и (при наличии) более естественный вариант (`natural_variant`) — в дополнение к существующим `verdict` и `hint`.
- Расширение `ExerciseSubmitResponse` новыми полями и заполнение `correct_answer` корректным предложением (сейчас всегда `None`).
- Отрисовка подробного фидбека на фронте: разбор ошибок по пунктам, пояснение правила, корректное предложение, улучшенный вариант.
- Обновление кэша AI-экономии (хранит расширенный ответ) и `PROMPT_VERSION` (инвалидация старых закэшированных ответов).
- Обновление тестов и i18n-строк во всех 7 языковых пакетах.

## Capabilities

### New Capabilities

### Modified Capabilities

- `deck-exercises`: расширение фидбека типа «Составь предложение» — подробный разбор ошибок с пояснением правила и итоговым корректным предложением; заполнение `correct_answer` для типа с LLM-оценкой.

## Impact

- Бэкенд: `app/ai_language_tutor/services/exercises/sentence_grading/openrouter_sentence_grading.py` — расширенный промпт и разбор структурированного ответа; `services/exercises/service.py` (`sentence_grade_result`, `_check_sentence_composition`) — сборка результата.
- API: `app/api/v1/scheme/exercises.py` — новые поля `ExerciseSubmitResponse` и заполнение `correct_answer`.
- Кэш: `PROMPT_VERSION = "sentence_grading_v2"` инвалидирует ранее закэшированные ответы (v1).
- Фронтенд: `app/templates/index.html` (`showExerciseFeedback`) — рендер разбора ошибок, правила, корректного предложения и улучшенного варианта.
- i18n: `app/ai_language_tutor/languages/*/ui.json` — новые ключи фидбека во всех 7 пакетах (паритет относительно `en` обязателен).
- Тесты: `tests/unit/test_sentence_grading.py`, `tests/integration/test_exercises_sentence_grading.py`, `tests/integration/test_exercises_api_sentence.py` — парсинг расширенного ответа и фолбэк.
