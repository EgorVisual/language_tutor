# Tasks: Тип «Составь предложение» с LLM-оценкой и лимитом токенов (sentence-composition-llm-grading)

## 1. Домен учёта расхода ИИ (ai-economy)

- [x] 1.1 Создать домен `app/ai_language_tutor/domain/ai_economy/` с моделями `AiUsage` (user_id, date, call_count), `LlmResponseCache` (cache_key, payload, created_at) и `AiSetting` (key/value) по образцу `domain/story/`
- [x] 1.2 Реализовать репозитории: атомарный инкремент дневного счётчика (upsert по `(user_id, date)`), `get`/`set` кэша по `cache_key`, чтение настроек `ai_settings`
- [x] 1.3 Создать Alembic-миграцию для трёх таблиц и сид дефолтных настроек (`sentence_grading_enabled`, `sentence_grading_daily_limit`, `sentence_grading_session_limit`)
- [x] 1.4 Добавить admin-вью для настроек ИИ (флаг и лимиты) по образцу `domain/story/admin.py`

## 2. Сервис LLM-оценки предложений

- [x] 2.1 Добавить `SENTENCE_COMPOSITION = "sentence_composition"` в `ExerciseType` (`services/exercises/model.py`)
- [x] 2.2 Создать сервис `services/exercises/sentence_grading/` с интерфейсом `SentenceGradingService` и реализацией через `openrouter_client` + `parse_json_object`
- [x] 2.3 Зафиксировать промпт с версией (`prompt_version`) и разбор вердикта `correct`/`partial`/`incorrect` + `hint`

## 3. Интеграция в движок упражнений

- [x] 3.1 Реализовать построитель задания `sentence_composition` в `build_task_for_card` (`services/exercises/service.py`): `prompt` = слово (`front`), ввод — предложение
- [x] 3.2 Реализовать проверку `sentence_composition` в `check_answer`: флаг включения → лимиты (сессия/день) → кэш → LLM-оценка → вердикт + подсказка; вычисление `correct` из вердикта
- [x] 3.3 Обработать сбой LLM: перехват исключения, возврат ошибки без падения, без записи в кэш и без инкремента счётчика

## 4. API-контракт

- [x] 4.1 Расширить `ExerciseSubmitResponse` полями `verdict` и `hint` (`api/v1/scheme/exercises.py`)
- [x] 4.2 Обновить маршрут `POST /{deck_id}/exercises/{session_id}/submit` (`api/v1/routes/exercises.py`) для передачи вердикта/подсказки
- [x] 4.3 Обеспечить признак недоступности типа `sentence_composition` при выключенном флаге или превышении лимита (клиент скрывает/отключает тип)

## 5. Тесты бэкенда

- [x] 5.1 Юнит-тесты домена ai-economy: атомарный инкремент дня, проверка лимитов, кэш get/set, флаг
- [x] 5.2 Юнит-тесты сервиса оценки: разбор JSON, все три вердикта, сбой LLM
- [x] 5.3 Юнит-тесты `check_answer` для `sentence_composition`: вердикт/подсказка, недоступность при флаге/лимите, повтор из кэша
- [x] 5.4 Интеграционные тесты API: submit с вердиктом/подсказкой, недоступность типа при выключенном флаге и при превышении лимита

## 6. Фронтенд

- [x] 6.1 Добавить тип «Составь предложение» в селектор типов (`index.html:4821-4846`), скрывая его при выключенном флаге
- [x] 6.2 Реализовать рендер задания (текстовая область) и сбор `answer` (`index.html:9672-9692`, `9759-9771`)
- [x] 6.3 Реализовать фидбэк вердикта и подсказки (`index.html:9791-9808`), кнопку повтора при сбое LLM и сообщение при превышении лимита

## 7. i18n

- [x] 7.1 Добавить ключи `exercise.type.sentence_composition`, `exercise.verdict.*`, подсказку, сообщение о сбое LLM и о превышении лимита во все 7 пакетов `languages/*/ui.json` (паритет относительно `en`)

## 8. Проверка качества

- [x] 8.1 Запустить `ruff check --fix . && ruff format .`
- [x] 8.2 Запустить `mypy .`
- [x] 8.3 Запустить `pytest -x -q` — все тесты зелёные
