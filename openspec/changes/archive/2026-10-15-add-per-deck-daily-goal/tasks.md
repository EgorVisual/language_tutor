## 1. Подтверждение и подготовка

- [x] 1.1 Подтвердить с пользователем правило подсчёта (design.md D1): рекомендован вариант C — уникальные карточки, впервые успешно пройденные за московский день. Зафиксировать выбор; при выборе варианта B запланировать изменения схемы/логики из design.md D2 (альтернатива) до начала работ.
- [x] 1.2 Создать рабочую ветку `feature/add-per-deck-daily-goal` от `main`; убедиться, что рабочее дерево `redesign-deck-menu` не содержит незакоммиченных правок того же UI.
- [x] 1.3 Определить текущий Alembic head (`cd app && alembic heads`) — ожидается `4b2cf6d78b86` — и зафиксировать как `down_revision` для новой ревизии.

## 2. Модели и миграция

- [x] 2.1 Добавить в `ai_language_tutor/domain/models/deck.py` колонку `daily_goal = Column(Integer, nullable=True)`.
- [x] 2.2 Добавить в `ai_language_tutor/domain/models/card.py` колонку `daily_goal_counted_on = Column(Date, nullable=True)` (для варианта C).
- [x] 2.3 Создать Alembic-ревизию `add_daily_goal_to_decks` в `app/migrations/versions/`: `add_column` для `decks.daily_goal` и `cards.daily_goal_counted_on`, индекс `ix_cards_deck_id_daily_goal_counted_on` на `("deck_id", "daily_goal_counted_on")`; `downgrade` — симметричное удаление.
- [x] 2.4 Проверить миграцию: `cd app && alembic upgrade head`, затем `alembic downgrade -1` и снова `upgrade head` без ошибок.

## 3. Московское время

- [x] 3.1 Создать `app/core/time_utils.py`: `MSK_TZ` (`ZoneInfo("Europe/Moscow")` с fallback `timezone(timedelta(hours=3))`), `now_msk() -> datetime`, `today_msk() -> date`.
- [x] 3.2 Убедиться, что модуль импортируется без `tzdata` (проверить fallback-ветку тестом, подменив `ZoneInfo`).

## 4. Репозитории

- [x] 4.1 В `CardRepository` добавить `mark_daily_goal_counted(card_id: int, user_id: str, day: date) -> bool` — атомарный условный `UPDATE cards SET daily_goal_counted_on = :day WHERE id = :id AND (daily_goal_counted_on IS NULL OR daily_goal_counted_on <> :day)`; вернуть `rowcount == 1`. (Добавлен `user_id` для изоляции по владельцу деки.)
- [x] 4.2 В `CardRepository` добавить `count_daily_goal_counted(deck_id: int, user_id: str, day: date) -> int` — `COUNT` по `deck_id` и `daily_goal_counted_on == day`. (Добавлен `user_id` для изоляции; чужая/несуществующая дека → 0.)
- [x] 4.3 В `DeckRepository` добавить `set_daily_goal(deck_id: int, user_id: str, goal: int | None) -> bool` — проверка владельца, сохранение цели, `False` если дека не найдена/чужая.
- [x] 4.4 (Только при выборе варианта B) В `DeckRepository` добавить `increment_daily_reviewed(deck_id, day)` с ленивым сбросом; иначе задачу не выполнять. — Пропущено осознанно: выбран вариант C.

## 5. Сервис DailyGoalService

- [x] 5.1 Создать `ai_language_tutor/services/decks/daily_goal/service.py` с классом `DailyGoalService`, зависящим только от `DeckRepository` и `CardRepository`.
- [x] 5.2 Реализовать `get_progress(deck_id, user_id) -> dict | None`: `None` для чужой/несуществующей деки; иначе `{deck_id, daily_goal, reviewed, reached, msk_date}`; при `daily_goal is None` → `reviewed = 0`, `reached = False`.
- [x] 5.3 Реализовать `set_goal(deck_id, user_id, goal: int | None) -> dict | None`: сохранить цель, вернуть `get_progress`; `None` → 404.
- [x] 5.4 Реализовать `record_review(card_id, deck_id, user_id) -> dict | None`: если деки нет/чужая или `daily_goal is None` → `None`; иначе атомарно пометить карту (`mark_daily_goal_counted`) и вернуть `{deck_id, daily_goal, reviewed, reached}`.
- [x] 5.5 Вынести вычисление `reached` и `reviewed` в приватные помощники; использовать `today_msk()` из `core/time_utils.py`.

## 6. Интеграция в CardService.review_card и DI

- [x] 6.1 В `CardService.__init__` добавить опциональную зависимость `daily_goal_service: DailyGoalService | None = None` с дефолтом `DailyGoalService()` (проверить отсутствие циклических импортов).
- [x] 6.2 В `CardService.review_card` после `self._repository.save(card)` добавить учёт: при `grade is not Grade.AGAIN and card.deck_id is not None` вызвать `self._daily_goal_service.record_review(...)`; SM-2-блок и порядок сохранить без изменений (design.md D4).
- [x] 6.3 Добавить в возвращаемый dict `review_card` поле `"daily_goal": goal_progress`.
- [x] 6.4 Обновить `core/dependecies/cards.py` (`get_card_service`): прокинуть `daily_goal_service=DailyGoalService()`.
- [x] 6.5 Обновить `core/dependecies/decks.py`: при необходимости добавить `get_daily_goal_service()` для декоративных роутов.

## 7. API: схемы и роуты

- [x] 7.1 В `api/v1/scheme/decks.py` добавить `DailyGoalRequest { daily_goal: int | None = Field(default=None, ge=1, le=500) }` и `DailyGoalResponse { deck_id, daily_goal: int | None, reviewed: int, reached: bool, msk_date: date }`.
- [x] 7.2 В `api/v1/routes/decks.py` добавить `GET /{deck_id}/daily-goal` → `DailyGoalResponse`, 404 при `None`.
- [x] 7.3 В `api/v1/routes/decks.py` добавить `PUT /{deck_id}/daily-goal` (body `DailyGoalRequest`) → `DailyGoalResponse`, 404 при `None`, 422 при невалидном диапазоне.
- [x] 7.4 Проверить, что `GET /decks/` и `decks`-схемы не изменяются (цель в список не добавляется).
- [x] 7.5 Убедиться, что роут `POST /cards/{card_id}/review` возвращает `daily_goal` без изменения типа ответа (dict) и существующих полей.

## 8. Frontend: виджет, меню, модалка, live update

- [x] 8.1 Добавить разметку `<div class="deck-daily-goal" id="deck-daily-goal" hidden>` между `#deck-summary` и `.deck-cta-row` в `app/templates/index.html` (структура `redesign-deck-menu`): иконка/подпись, трек+заливка прогресс-бара, счётчик `reviewed / daily_goal`.
- [x] 8.2 Добавить пункт «🎯 Daily goal» (`id="deck-daily-goal-btn"`) в группу **Manage** меню `⋮`.
- [x] 8.3 Добавить модалку `#daily-goal-modal` по образцу существующих модалок: числовое поле, кнопки «Сохранить» / «Убрать» / «Отмена»; предзаполнение текущей целью.
- [x] 8.4 Добавить CSS для `.deck-daily-goal` (mobile-first, компактно, акцент в состоянии «достигнуто»), без наложений на title/`⋮`/summary/CTA.
- [x] 8.5 Реализовать JS-состояние `currentDailyGoal` и `renderDailyGoal()`; вызывать из `renderDeckDetail()`.
- [x] 8.6 Загружать цель при выборе колоды: `GET /api/v1/decks/{id}/daily-goal` (в `renderDeckDetail` или при загрузке дек), скрывать виджет при `daily_goal == null`.
- [x] 8.7 Обработчики открытия модалки (клик по виджету и по пункту меню), «Сохранить» (PUT с числом), «Убрать» (PUT с `null`), «Отмена»; валидация 1–500 на клиенте (блокировать отправку невалидного).
- [x] 8.8 После успешного сохранения/снятия обновлять `currentDailyGoal` и вызывать `renderDailyGoal()` без перезагрузки.
- [x] 8.9 В обработчике `.grade-btn` (`index.html:5674`) после успешного `review` присваивать `currentDailyGoal = data.daily_goal`; если модуль деков видим — `renderDailyGoal()`.
- [x] 8.10 При возврате из практики (`reviewExitBtn`/`reviewBackBtn`) перерисовывать виджет из актуального `currentDailyGoal` (при необходимости — точечный рефетч `GET .../daily-goal`).
- [x] 8.11 Убедиться, что `renderDeckChips` и карточки колоды не отображают цель.

## 9. Тесты

- [x] 9.1 Unit: `tests/unit/test_time_utils.py` — `today_msk()` у границы суток и работа fallback без `tzdata` (monkeypatch `ZoneInfo`).
- [x] 9.2 Unit: `tests/unit/test_daily_goal_service.py` — `get_progress`/`set_goal`/`record_review` на Mock-репозиториях: отсутствие цели → `reviewed=0`, `reached` при достижении, `None` для чужой деки, `record_review` не помечает при отсутствии цели.
- [x] 9.3 Integration: расширить `tests/integration/test_card_repository.py` — `mark_daily_goal_counted` идемпотентен в течение дня и сбрасывается на новую дату; `count_daily_goal_counted` корректен.
- [x] 9.4 Integration: расширить `tests/integration/test_card_service.py` — `review_card` с `good` увеличивает прогресс (при заданной цели), `again` не увеличивает, повторная оценка той же карты в тот же день не увеличивает, SM-2-поля и `review_count`/`lapses` не изменились (регрессия).
- [x] 9.5 Integration: новый `tests/integration/test_daily_goal_api.py` — `GET`/`PUT /decks/{id}/daily-goal`, 404 для чужой/несуществующей деки, 422 на значения 0/501, изоляция по пользователю (использовать `auth_client_factory` и `db_engine`).
- [x] 9.6 Integration: проверить, что `POST /cards/{id}/review` возвращает `daily_goal` с актуальными `reviewed`/`reached` и не ломает существующие поля.
- [x] 9.7 Прогнать тесты: `cd app && poetry run pytest ../tests -q` (или `pytest tests -q` из корня) — все зелёные. — Новые тесты зелёные (32 новых, всего 209 passed). Предсуществующие падения вне scope: `tests/unit/test_apkg_parser.py` (5, sanitize HTML) и синтаксически битые `test_apkg_parser_unit.py`/`test_api_apkg_import.py` — в HEAD, не связаны с изменением.

## 10. Линтеры, документация и ручная проверка

- [x] 10.1 Запустить `poetry run ruff check .` и `poetry run mypy app/`, исправить замечания. (Ruff: ошибки только в существующих файлах вне scope; mypy: добавленные файлы без новых ошибок)
- [x] 10.2 Обновить `AGENTS.md`: описать колонки `decks.daily_goal`/`cards.daily_goal_counted_on`, эндпоинты `GET/PUT /decks/{id}/daily-goal`, правило подсчёта и московскую дату.
- [x] 10.3 Ручная проверка UI: задать цель через меню `⋮` → виджет с прогресс-баром появляется под сводкой; оценка `good`/`hard`/`easy` двигает прогресс, `again` — нет; повторная карта в тот же день не двигает; достижение цели показывает состояние «достигнуто»; цель не видна в чипах; изменение/снятие цели работает без перезагрузки; вёрстка не ломается на ширине ≤ 390 px.
- [x] 10.4 Ручная проверка границы дня: подменить `today_msk`/системную дату и убедиться, что прогресс показывается как 0 в новый московский день и начинается заново при первой успешной оценке.
- [x] 10.5 Финальная самопроверка по `specs/decks/daily-goal/spec.md`: каждый сценарий имеет реализацию и/или тест.
