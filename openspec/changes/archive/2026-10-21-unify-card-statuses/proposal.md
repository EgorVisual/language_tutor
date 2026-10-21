# Proposal: unify-card-statuses

## Why

Сейчас у карточки смешаны две независимые оси состояния: SRS-категория (new / learning / review) и готовность по времени (overdue / due / waiting). Фронт склеивает их в 5 бейджей, а predicate «новая / на обучении / повторение» продублирован в четырёх местах (`card_repository.py`, `session_ordering.py`, `card_mapper.py`, JS в `index.html`) и уже разошся (например, `count_stats` не имеет bucket'а «review»). Пользователь видит непонятные метки («готово» у двух разных категорий, «Просрочена», требующая `reps>=1`), а фильтра по состоянию карточки в списке нет вовсе.

## What Changes

- Вводится единая модель из **трёх статусов** карточки, вычисляемых из `repetitions`, `interval_minutes`, `due_at` (без новых колонок в БД):
  - `new` — «Новая» (`repetitions == 0 && interval_minutes == 0`);
  - `learning` — «На обучении» (`due_at <= now`, карточку уже видели): сюда сливаются прежние learning-due, review-due и overdue;
  - `waiting` — карточку видели, `due_at > now`; на бейдже отображается **только отсчёт** времени до изучения («через 3 дн»), без текстового ярлыка.
- **BREAKING**: категории `review` и `overdue` как статусы упраздняются. Порядок «старые просроченные всплывают первыми» сохраняется бесплатно за счёт сортировки `due_at asc`.
- **BREAKING**: API `GET /api/v1/cards/session` — параметры `learning_pct` и `review_pct` заменяются одним `new_pct` (дефолт **20**); остаток лимита сессии составляют карточки `learning`.
- **BREAKING**: `CardDTO` — поле `learning: bool` заменяется на `status: "new" | "learning" | "waiting"`.
- Predicate статуса реализуется в **одном месте** на бэкенде; фронт получает готовое `status` из API и перестаёт пересчитывать категории самостоятельно.
- Удаляются `get_due_review` и двухфазная overdue-логика; `get_due_learning` расширяется на все виденные карточки с `due_at <= now`.
- В списке карточек деки добавляется **фильтр по статусу** (все / новая / на обучении / запланированная) и соответствующий query-параметр `status` в `GET /api/v1/cards/`.
- Фронтенд: 3 бейджа вместо 5, сортировка «Практика» — due → new → waiting, превью сессии — 2 группы (`new` / `learning`), слайдер композиции — один (`new_pct`).
- Внутри сессии category-badge принимает значения `new` / `learning`.

## Capabilities

### New Capabilities

- `cards/status-filter`: фильтрация списка карточек деки по единому статусу (`new` / `learning` / `waiting`) через query-параметр `status` и UI-контрол в списке карточек.

### Modified Capabilities

- `cards`: категории new/learning/review заменяются статусами new/learning/waiting; `CardDTO` отдаёт `status`; статистика deck'а; session-эндпоинт принимает только `new_pct` (дефолт 20); состав сессии new+learning; снова-подряд (again-limit) без изменений.
- `next-review-timing`: правила бейджей переписываются на 3 статуса; `waiting` показывает только отсчёт; «Просрочена» как метка исчезает.
- `practice-session`: слайдер композиции — один параметр `new_pct` (дефолт 20, максимум 100); параметры `learning_pct`/`review_pct` удалены.
- `practice-session-preview`: группировка превью — 2 группы (`new` / `learning`).
- `decks`: сортировка «Практика» в списке карточек — due → new → waiting; `due_count` и сводка деки без изменений по смыслу.

## Impact

- **Бэкенд**: `app/ai_language_tutor/services/cards/` (`service.py`, `utils/session_ordering.py`, `mappers/card_mapper.py`, `schemes/card_schemes.py`), `domain/repositories/card_repository.py`, `api/v1/routes/cards.py`, `api/v1/scheme/cards.py`.
- **Фронтенд**: `app/templates/index.html` (cardCategory/cardStatus, бейджи, CSS, сортировка, слайдер композиции, превью сессии, фильтр статусов).
- **API (breaking)**: `GET /api/v1/cards/session` (параметры), `GET /api/v1/cards/` (+ `status`), `GET /api/v1/cards/stats` (смысл `learning`), поле `CardDTO.learning` → `status`.
- **БД**: без изменений — статус всегда вычисляется из `repetitions` / `interval_minutes` / `due_at`; SM-2-алгоритм не трогается.
- **Тесты**: интеграционные тесты сессии, репозитория, API карточек; существующие тесты на `learning_pct`/`review_pct` обновляются.
- **Спеки**: `openspec/specs/{cards,next-review-timing,practice-session,practice-session-preview,decks}/spec.md` + новая `cards/status-filter/spec.md`.
