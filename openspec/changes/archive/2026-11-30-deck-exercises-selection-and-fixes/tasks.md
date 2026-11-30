## 1. Модель и контракт

- [x] 1.1 Убрать `TRUE_FALSE` из `ExerciseType` и удалить `SESSION_TYPE_MIXED` / `EXERCISE_SESSION_TYPES` в `app/ai_language_tutor/services/exercises/model.py`
- [x] 1.2 Обновить публичный экспорт в `app/ai_language_tutor/services/exercises/__init__.py` (убрать лишние константы)

## 2. Движок сессии

- [x] 2.1 Изменить `ExerciseSessionService.build_session`: принимать `selected_types: list[ExerciseType]` вместо `session_type`
- [x] 2.2 Переработать `_compose_tasks`: один тип `matching` → `_compose_matching`, один тип → `_compose_single_type`, несколько → `_compose_mixed` с ротацией только по выбранным типам
- [x] 2.3 Удалить `build_true_false_task` и ветки `true_false` в `parse_task_id`, `correct_answer_value`, `is_answer_correct`
- [x] 2.4 Исправить `_anagram`: гарантировать отличную от исходной анаграмму; в `build_task_for_card` возвращать `None` для `WORD_BUILDER`, если отличная анаграмма невозможна
- [x] 2.5 Исправить `fill_gap_prompt`/`build_task_for_card`: fallback-промпт «___ — <перевод>», когда `example` пуст или `front` не найден

## 3. API

- [x] 3.1 Изменить `GET /decks/{deck_id}/exercises/session`: параметр `types` (список) вместо `type`, `limit` с диапазоном 1..25 (default 10)
- [x] 3.2 Убрать приём `mixed`/`true_false` в валидации эндпоинта (422 на неизвестный тип)

## 4. Frontend

- [x] 4.1 Добавить модалку запуска практики по образцу «Start practice»: чекбоксы 6 типов (все включены по умолчанию) + ползунок 1..25
- [x] 4.2 Убрать `#exercises-type-select` и `#exercises-limit-input`; формировать запрос `?types=...&types=...&limit=...`
- [x] 4.3 Исправить селекторы `matching`: в каждом ровно 4 варианта, выбранный исключается из остальных
- [x] 4.4 Убрать UI-ветку `true_false` (рендер задания и обработку ответа)

## 5. i18n

- [x] 5.1 Удалить ключи `exercise.mixed`, `exercise.type.true_false`, `exercise.true`, `exercise.false` во всех 7 пакетах (`app/ai_language_tutor/languages/*/ui.json`) с сохранением паритета

## 6. Тесты и качество

- [x] 6.1 Обновить тесты сервиса: выбор типов, удаление `true_false`, анаграмма ≠ исходная, fallback `fill_gap`
- [x] 6.2 Обновить тесты API: `types` (список), `limit` 1..25, 422 на неизвестный тип
- [x] 6.3 Запустить `ruff check --fix . && ruff format .`, `mypy .`, `pytest -x -q`; проверить паритет i18n-ключей

## 7. Уточнения UX

- [x] 7.1 Переименовать кнопку входа в упражнения «Упражнения» → «Выполнить упражнение» (ключ `exercise.do_exercise`)
- [x] 7.2 Открывать модалку запуска практики сразу при нажатии на кнопку «Выполнить упражнение» (убрать промежуточный экран `#exercises-start`)
- [x] 7.3 В «правописании на слух» не показывать слово — выводить подсказку `exercise.spelling_hint` (озвучка через кнопку ♪)

