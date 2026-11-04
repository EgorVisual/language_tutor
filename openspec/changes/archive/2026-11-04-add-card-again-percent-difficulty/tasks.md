## 1. Backend: вычисление и классификация фактической сложности

- [x] 1.1 В `app/ai_language_tutor/domain/difficulty.py` добавить константы `AGAIN_HARD_MIN = 40`, `AGAIN_MEDIUM_MIN = 15` и функцию `again_percent(review_count, lapses) -> int | None` (null при `review_count <= 0`, иначе `round(lapses / review_count * 100)`).
- [x] 1.2 Добавить `classify_again(again_percent) -> str` (`hard`/`medium`/`low`/`none`) с порогами `>= 40`, `>= 15`, `>= 0`, `null -> none`.
- [x] 1.3 Добавить `again_rank(again_percent, focus) -> int`, переиспользующую таблицу `_RANKS` (None-значение -> `none`-бакет).
- [x] 1.4 Добавить `again_rank_expression(focus) -> Any | None` — SQL `case()` с guard `review_count > 0` и float-делением `lapses * 100.0 / review_count`; возвращает `None` для `FOCUS_ANY`.

## 2. Backend: представление карты

- [x] 2.1 В `app/ai_language_tutor/services/cards/mappers/card_mapper.py` добавить поле `again_percent` в `card_to_dict`, вычисляемое через `again_percent(card.review_count, card.lapses)`.

## 3. Backend: ранжирование выборки due-карт

- [x] 3.1 В `app/ai_language_tutor/domain/repositories/card_repository.py` изменить `_focus_order(focus)` так, чтобы для `focus != any` возвращать `[difficulty_rank_expression(focus), again_rank_expression(focus)]`, для `any` — пустой список.

## 4. Backend: порядок сессии

- [x] 4.1 В `app/ai_language_tutor/services/cards/utils/session_ordering.py` группировать карты в `order_session` по кортежу `(difficulty_rank, again_rank)` вместо одного ранга; сохранить досрочный выход для `FOCUS_ANY`.

## 5. Frontend: отображение и i18n

- [x] 5.1 В `app/ai_language_tutor/languages/*/ui.json` переименовать AI-лейбл `card.difficulty` в «Сложность (ИИ):» и добавить новый ключ для фактической сложности (например `card.factual_difficulty` = «Сложность:»).
- [x] 5.2 В `app/templates/index.html` в `buildCardItem` отображать строку «Сложность: N/M (P%)» (из `lapses`, `review_count`, `again_percent`) при `review_count > 0`; строку AI-сложности показывать с ярлыком «Сложность (ИИ)».
- [x] 5.3 В `app/templates/index.html` в панели практики отображать бейдж фактической сложности «Сложность: N/M (P%)» рядом с `#card-difficulty` при `review_count > 0`.

## 6. Тесты

- [x] 6.1 Unit-тесты в `tests/unit/test_difficulty_focus.py`: `again_percent` (обычный случай, округление, `review_count == 0` -> null, `lapses == 0` -> 0), `classify_again`, `again_rank` для всех фокусов.
- [x] 6.2 Integration-тесты в `tests/integration/test_card_session.py`: сессия с `difficulty_focus=hard` упорядочивает карты одинаковой AI-сложности по убыванию `again_percent`; `difficulty_focus=any` сохраняет прежний порядок.
- [x] 6.3 Тест представления карты (например в `tests/unit/test_card_translations.py` или `tests/integration/test_card_service.py`): `card_to_dict` возвращает `again_percent` корректно (40 при 2/5, null при 0 ревью).

## 7. Проверка качества

- [x] 7.1 Запустить `ruff check --fix . && ruff format .`, `mypy .`, `pytest -x -q` — всё зелёное.
