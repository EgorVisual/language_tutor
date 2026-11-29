# Tasks: Модуль упражнений по доске (deck-exercises-module)

## 1. Бэкенд: типы заданий и движок сессии

- [x] 1.1 Ввести enum типов заданий `ExerciseType` (7 значений) и модель DTO задания (`ExerciseTask`) с полями `task_id`, `type`, `prompt`, `options`, `card_ids`, `pairs`
- [x] 1.2 Реализовать сервис сборки сессии `ExerciseSessionService.build_session(user_id, deck_id, type, limit)`: проверка владения декой, выбор карточек (≤ limit, ≤ размера деки), генерация `session_id` (UUID4) и детерминированное смешивание
- [x] 1.3 Реализовать генераторы дистракторов из карточек той же деки (до 3; при малой деке — сколько доступно), без вызова LLM
- [x] 1.4 Реализовать построитель заданий для 7 типов по таблице из design.md (D4), включая fallback `translation → back` и пропуск `fill_gap` без `example`/слова
- [x] 1.5 Реализовать детерминированную проверку ответа `check_answer(task_id, answer)` по значению (без регистра для вводимых типов; сопоставление пар для `matching`)

## 2. Геймификация: XP за сессию

- [x] 2.1 Добавить `ACTION_EXERCISE_SESSION = "exercise_session"` и ключ `XpCoefficientKey.exercise_session_xp` с дефолтом 5 в `domain/gamification/model.py`
- [x] 2.2 Добавить метод `GamificationService.award_exercise_session(user_id, session_id)` через `_award` с `dedup_key = session_id`
- [x] 2.3 Добавить подпись ключа в `_XP_COEFFICIENT_LABELS` (`domain/gamification/admin.py`)
- [x] 2.4 (опционально) data-only миграция-сид строки `exercise_session_xp` в `xp_coefficients`

## 3. API-эндпоинты упражнений

- [x] 3.1 Добавить схемы запросов/ответов в `app/api/v1/scheme/` (`ExerciseSessionResponse`, `ExerciseSubmitRequest`, `ExerciseSubmitResponse`, `ExerciseCompleteResponse`)
- [x] 3.2 Добавить `GET /api/v1/decks/{deck_id}/exercises/session` (параметры `type`, `limit` с границами 1..50; 404 при чужой/несуществующей деке)
- [x] 3.3 Добавить `POST /api/v1/decks/{deck_id}/exercises/{session_id}/submit` (`{task_id, answer}` → `{correct, correct_answer}`)
- [x] 3.4 Добавить `POST /api/v1/decks/{deck_id}/exercises/{session_id}/complete` (начисление XP, `{xp_gained}`)
- [x] 3.5 Зарегистрировать роуты в `app/api/v1/routes/` и подключить к приложению

## 4. Тесты бэкенда

- [x] 4.1 Юнит-тесты построителя заданий: 7 типов, дистракторы, малая дека (<4 карточек), лимит больше размера деки
- [x] 4.2 Юнит-тесты проверки ответов: верно/неверно, сравнение без регистра, сопоставление пар
- [x] 4.3 Юнит-тест `award_exercise_session`: начисление и дедупликация по `session_id`
- [x] 4.4 Интеграционные тесты API: сборка сессии, submit, complete, 404 для чужой деки, идемпотентность XP

## 5. Фронтенд: подмодуль упражнений

- [x] 5.1 Добавить блок `#exercises-module` в `#deck-view` и пункт «Упражнения» в `#deck-menu` (`index.html`)
- [x] 5.2 Реализовать переключение подмодулей (скрытие/показ, возврат «←»), выбор типа и лимита, запуск сессии
- [x] 5.3 Реализовать клиентскую очередь заданий: рендер 7 типов, озвучка `spelling` через `speechSynthesis`, отправка `submit`
- [x] 5.4 Реализовать итоговый отчёт по образцу `buildSessionReport`/`showSessionReport` и вызов `complete` + `loadGamification()`

## 6. i18n

- [x] 6.1 Добавить ключи `exercise.*` во все 7 пакетов `app/ai_language_tutor/languages/*/ui.json` (паритет относительно `en`)

## 7. Проверка качества

- [x] 7.1 Запустить `ruff check --fix . && ruff format .`
- [x] 7.2 Запустить `mypy .`
- [x] 7.3 Запустить `pytest -x -q` — все тесты зелёные
