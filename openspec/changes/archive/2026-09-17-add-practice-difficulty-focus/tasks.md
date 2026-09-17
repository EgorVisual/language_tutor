## 1. Backend: ранжирование и отбор

- [x] 1.1 Добавить единый источник полос и таблицы рангов: `Hard=8–10`, `Medium=4–7`, `Low=1–3`, `null` — отдельный слой; функция ранга по `(difficulty, focus)` для `any|hard|medium|low` (`any` → 0 у всех).
- [x] 1.2 Вынести helper, строящий SQL-выражение `case` для ранга (паттерн из `get_any`, `card_repository.py:166`), чтобы не дублировать его в четырёх запросах.
- [x] 1.3 Добавить ранжирование первым ключом `ORDER BY` в `get_due_new`, `get_due_learning`, `get_due_review`, `get_any`; при `any` выражение не влияет на порядок.
- [x] 1.4 Обновить сигнатуры методов репозитория, добавив `difficulty_focus` (с дефолтом `any`), чтобы существующие вызовы не ломались.

## 2. Backend: слой order_session и сервис

- [x] 2.1 Реализовать `order_session(cards, focus)`: при `any` сохраняет порядок как есть; иначе сортирует по возрастанию ранга, внутри ранга чередует категории `New → Learning → Review`, затем по `due_at`.
- [x] 2.2 Прокинуть `difficulty_focus` в `CardService.build_session` и применить `order_session` к итоговому списку (включая добор).
- [x] 2.3 Убедиться, что приоритет не исключает карты: длина сессии остаётся `limit`, правила `due_at <= now` не меняются.

## 3. Backend: API

- [x] 3.1 Добавить query-параметр `difficulty_focus` в `GET /api/v1/cards/session` (`app/api/v1/routes/cards.py:24`) со значением по умолчанию `any`.
- [x] 3.2 Вернуть `422` на недопустимое значение `difficulty_focus` (не из набора `any|hard|medium|low`).

## 4. Frontend

- [x] 4.1 Добавить в модалку практики (`index.html:2057`) сегментированный контрол `Any · Hard · Medium · Low` после блока composition, со стилями в духе существующих элементов.
- [x] 4.2 Добавить `difficultyFocus` в `loadSessionSettings` / `saveSessionSettings` с дефолтом `any` и валидацией значения.
- [x] 4.3 Проставлять активный сегмент при открытии модалки (`openSessionSettings`) и обрабатывать выбор пользователя.
- [x] 4.4 Передавать `difficulty_focus` в запрос сессии (`startReview`, `index.html:3970`).

## 5. Тесты

- [x] 5.1 Юнит-тесты `order_session`: `any` не меняет порядок; `hard`/`medium`/`low` — правильный ранг; карты без оценки в хвосте; пустой список.
- [x] 5.2 Юнит-тесты ранговых полос и границ (1–3, 4–7, 8–10) для каждого `focus`.
- [x] 5.3 Интеграционные тесты `build_session`: `difficulty_focus` прокидывается в репозиторий; длина сессии и добор не ломаются (расширить `tests/integration/test_card_session.py`).
- [x] 5.4 Тест API: недопустимый `difficulty_focus` → `422`; дефолт `any`.
- [x] 5.5 Тесты порядка выборки на уровне репозитория (если доступен DB-harness в `tests/integration/test_card_repository.py`): `get_due_new` / `get_due_learning` / `get_due_review` / `get_any` учитывают ранг.

## 6. Проверка

- [x] 6.1 `poetry run ruff check .` — изменённые/новые файлы чисты; в репозитории остаются предсуществующие замечания (`tests/`, apkg).
- [x] 6.2 `poetry run mypy app/` — новых ошибок нет; 26 предсуществующих ошибок не связаны с изменением.
- [x] 6.3 `poetry run pytest` — целевые тесты зелёные (55 passed); предсуществующие падения `test_apkg_parser.py`, `test_deck_service.py` и ошибки сбора apkg-тестов не связаны с изменением.
- [x] 6.4 Ручной smoke: сессии с `Any`, `Hard`, `Medium`, `Low` на деке с оценёнными и неоценёнными картами; проверка хвоста из `null` и крайнего резерва. Автоматизировано в `test_build_session_all_difficulty_focuses_smoke`.
