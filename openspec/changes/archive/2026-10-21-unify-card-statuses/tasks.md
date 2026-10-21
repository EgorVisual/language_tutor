# Tasks: unify-card-statuses

## 1. Бэкенд: единый статус

- [x] 1.1 Создать `app/ai_language_tutor/services/cards/utils/card_status.py`: `CardStatus` (StrEnum: `new`/`learning`/`waiting`) и функцию `card_status(card, now)`; покрыть unit-тестами (включая граничные случаи: `interval>0, reps=0, due_at<=now` → `learning`; `due_at>now` → `waiting`)
- [x] 1.2 `card_mapper.py` / `CardDTO`: заменить `learning: bool` на `status: CardStatus`; обновить `card_to_dict`
- [x] 1.3 `card_repository.py`: расширить `get_due_learning` (`repetitions > 0 OR interval_minutes > 0`, `due_at <= now`); удалить `get_due_review`; упростить `get_any` (priority: learning → new); переписать `count_stats` (`learning` = все виденные)
- [x] 1.4 Ввести SQL-предикаты статуса, зеркальные `card_status`, и переиспользовать их в `get_due_new` / `get_due_learning` / `count_stats` и в фильтре `status` (задача 2.1)
- [x] 1.5 `session_ordering.py`: удалить `card_category`; категория сессии = статус (`new`/`learning`); `order_session` чередует `New`/`Learning` при равных рангах difficulty
- [x] 1.6 `service.py:build_session()`: параметры `new_pct` (0–100, дефолт 20) вместо `new_pct`/`learning_pct`/`review_pct`; `new_count = limit * new_pct // 100`, остальное learning; добор learning → new; выборки по `due_at asc`
- [x] 1.7 `routes/cards.py`: сигнатура `GET /cards/session` — `new_pct` вместо `new_pct`/`learning_pct` (422 при `new_pct` вне 0–100); `api/v1/scheme/cards.py` — обновить DTO сессии/статистики
- [x] 1.8 Обновить/добавить интеграционные тесты: сборка сессии по `new_pct`, отсутствие `waiting` в сессии, `due_at asc`-порядок learning, `count_stats`, `CardDTO.status`, отсутствие `get_due_review`

## 2. Бэкенд: фильтр статуса в API

- [x] 2.1 `GET /api/v1/cards/`: query-параметр `status` (`new|learning|waiting`, комбинируется с `deck_id`; недопустимое значение → 422) на SQL-предикатах из задачи 1.4
- [x] 2.2 Тесты фильтра: по статусу, комбинация с `deck_id`, отсутствие параметра, 422 на мусорном значении

## 3. Фронтенд: статусы и бейджи

- [x] 3.1 Удалить JS `cardCategory()` / `cardStatus()`; использовать `card.status` из API; `formatTimeLeft()` оставить для `waiting`
- [x] 3.2 Бейджи списка карт: `new` → «Новая», `learning` → «На обучении», `waiting` → только отсчёт; удалить метки «Просрочена»/«готово» и CSS-класс `.overdue`
- [x] 3.3 Сортировка «Практика»: learning (`due_at asc`) → new → waiting (`due_at asc`); обратное направление — зеркально
- [x] 3.4 Бейдж категории в сессии: 2 значения (`new`/`learning`); CSS-зона «Повторение» удалить

## 4. Фронтенд: сессия и превью

- [x] 4.1 Слайдер композиции: одна маркерная зона `new_pct`, дефолт 20; сохранение в `localStorage` (`learning_pct`/`review_pct` игнорировать при чтении)
- [x] 4.2 Запрос сессии: передавать только `limit`, `new_pct`, `difficulty_focus`
- [x] 4.3 Превью сессии: 2 группы («Новые»/«На обучении»), удалить группу «Повторение»

## 5. Фронтенд: фильтр статусов

- [x] 5.1 Фильтр по статусу в тулбаре колоды: все / новая / на обучении / запланированная; клиентская фильтрация совместно с поиском и сортировкой; сброс прогрессивного рендера; сохранение выбора в `localStorage`

## 6. Спеки и проверка

- [x] 6.1 Проверить устаревшие упоминания `learning_pct` / `review_pct` / «Повторение» / «Просрочена» / `learning: bool` в `openspec/specs/` (кроме архивов) и в `AGENTS.md`; актуализировать `AGENTS.md` (контракт сессии, статусы карточек)
- [x] 6.2 Прогнать `poetry run ruff check .` и `poetry run mypy app/`, исправить замечания
- [x] 6.3 Ручная проверка: доска деки (бейджи, сортировка «Практика», фильтр), модалка практики (слайдер 20%), сессия и превью (2 группы), отчёт после оценки
- [x] 6.4 `openspec validate unify-card-statuses --strict`
