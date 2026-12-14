# Tasks: Подробный фидбек с разбором ошибок в упражнении «Составь предложение» (sentence-composition-detailed-feedback)

## 1. Сервис LLM-оценки

- [x] 1.1 Расширить датакласс `SentenceGrade` (`services/exercises/sentence_grading/service.py`) полями `errors: tuple[str, ...] = ()`, `rule: str = ""`, `corrected_sentence: str = ""`, `natural_variant: str | None = None`
- [x] 1.2 Поднять `PROMPT_VERSION` до `"sentence_grading_v2"` (`service.py`)
- [x] 1.3 Расширить `_SYSTEM_PROMPT` и `build_sentence_grading_prompt` (`openrouter_sentence_grading.py`): требовать `errors` (до 3 пунктов), `rule`, `corrected_sentence`, `natural_variant` в JSON-ответе
- [x] 1.4 Расширить `OpenRouterSentenceGradingService.grade`: парсинг и нормализация расширенных полей (валидация `verdict`, список `errors`, обрезка до лимита, `rule`/`corrected_sentence`/`natural_variant`), `SentenceGradingError` при невалидном JSON/вердикте

## 2. Интеграция в движок упражнений

- [x] 2.1 Расширить `sentence_grade_result` (`services/exercises/service.py`): вернуть `errors`, `rule`, `natural_variant` и заполнить `correct_answer` значением `corrected_sentence`
- [x] 2.2 Обновить `_check_sentence_composition` (`service.py`): писать в кэш расширенный ответ (`verdict`, `hint`, `errors`, `rule`, `corrected_sentence`, `natural_variant`) и читать его при попадании в кэш

## 3. API-контракт

- [x] 3.1 Расширить `ExerciseSubmitResponse` (`api/v1/scheme/exercises.py`) необязательными полями `errors: list[str] | None = None`, `rule: str | None = None`, `natural_variant: str | None = None`
- [x] 3.2 Убедиться, что `correct_answer` для `sentence_composition` возвращается не `None` (корректное предложение), а невалидный JSON по-прежнему даёт 503 (`llm_failed`) без сырого текста

## 4. Фронтенд

- [x] 4.1 Расширить `showExerciseFeedback` (`index.html:9894-9924`) для `sentence_composition`: рендер разбора ошибок (`errors`), правила (`rule`), корректного предложения (`correct_answer`) и улучшенного варианта (`natural_variant`) после вердикта и `hint`
- [x] 4.2 Для вердикта `correct` скрывать разбор ошибок и правило, показывать «верно» и (при наличии) улучшенный вариант
- [x] 4.3 Учесть корректное предложение в отчёте по итогам сессии (`renderExerciseReport`) для ошибок `sentence_composition`

## 5. i18n

- [x] 5.1 Добавить ключи `exercise.feedback.errors`, `exercise.feedback.rule`, `exercise.feedback.corrected_sentence`, `exercise.feedback.natural_variant` во все 7 пакетов `languages/*/ui.json` (паритет относительно `en`)

## 6. Тесты

- [x] 6.1 Юнит-тесты (`tests/unit/test_sentence_grading.py`): парсинг расширенного ответа (все вердикты, `errors`/`rule`/`corrected_sentence`/`natural_variant`), отсутствие опциональных полей, невалидный JSON → `SentenceGradingError`, ошибка LLM → `SentenceGradingError`
- [x] 6.2 Интеграционные тесты (`tests/integration/test_exercises_sentence_grading.py`): `check_answer` возвращает расширенные поля и непустой `correct_answer`; кэш хранит расширенный ответ (повтор без повторного вызова LLM)
- [x] 6.3 Интеграционные тесты API (`tests/integration/test_exercises_api_sentence.py`): submit для `sentence_composition` возвращает 200 с `correct`/`verdict`/`hint`/`errors`/`rule`/`natural_variant` и непустым `correct_answer`; невалидный JSON → 503

## 7. Проверка качества

- [x] 7.1 Запустить `ruff check --fix . && ruff format .`
- [x] 7.2 Запустить `mypy .`
- [x] 7.3 Запустить `pytest -x -q` — все тесты зелёные
