## 1. Отбор пройденных карточек и мягкий вес

- [x] 1.1 Добавить в `app/ai_language_tutor/services/exercises/service.py` хелпер `_card_weight(card)` — вес `1 + again_percent(card.review_count, card.lapses) / 100` с защитой от `None` (диапазон 1.0..2.0)
- [x] 1.2 Добавить метод `_weighted_order_cards(cards, session_id)` — взвешенный порядок Efraimidis–Spirakis (`rng.random() ** (1.0 / weight)`, сортировка по убыванию) на `_deterministic_rng(f"{session_id}:cards")`
- [x] 1.3 В `build_session` после `fetch_all` отфильтровать карточки `review_count > 0` и заменить `_shuffle_cards` на `_weighted_order_cards`
- [x] 1.4 Обработать пустой пул пройденных карточек: возвращать `{"session_id": session_id, "tasks": []}` без ошибки

## 2. Пустое состояние на фронтенде

- [x] 2.1 В подмодуле упражнений (`app/templates/index.html`) показать понятное пустое состояние при `tasks.length === 0` (без запуска сессии)
- [x] 2.2 Добавить i18n-ключ пустого состояния во все 7 пакетов `app/ai_language_tutor/languages/*/ui.json` с паритетом относительно `en` (точный текст — по Q-01)

## 3. Юнит-тесты движка

- [x] 3.1 В `tests/unit/test_exercises_engine.py` добавить тесты `_card_weight`: диапазон 1.0 (для `again_percent == 0`) и 2.0 (для `again_percent == 100`), монотонность
- [x] 3.2 Добавить тест детерминизма `_weighted_order_cards`: одинаковый `session_id` → одинаковый порядок
- [x] 3.3 Добавить тест фильтра: карточки с `review_count == 0` исключаются, с `review_count > 0` — остаются

## 4. Интеграционные тесты

- [x] 4.1 Актуализировать фикстуры `tests/integration/test_exercises_service.py` и `tests/integration/test_exercises_api.py`: существующие карточки перевести на `review_count > 0`, чтобы сессия по-прежнему строилась
- [x] 4.2 Добавить сценарий «нет пройденных карточек» → сессия с пустым `tasks` без ошибки и без новых карточек
- [x] 4.3 Добавить сценарий «пройденных меньше `limit`» → заданий не больше числа карточек, без дублей
- [x] 4.4 Добавить сценарий «новые карточки исключаются из сессии» (готовая карточка с `review_count == 0` не попадает)

## 5. Проверка качества

- [x] 5.1 Прогнать `ruff check --fix . && ruff format .`
- [x] 5.2 Прогнать `mypy .`
- [x] 5.3 Прогнать `pytest -x -q` — все тесты зелёные
