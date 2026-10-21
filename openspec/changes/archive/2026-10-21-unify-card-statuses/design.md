# Design: unify-card-statuses

Мотивация и перечень изменений — в proposal.md. Требования поведения — в delta-спеках этого change'а.

## Context

Сейчас «статус» карточки — это результат склейки двух независимых осей: SRS-категории (`new`/`learning`/`review` по `repetitions`/`interval_minutes`) и готовности по времени (`overdue`/`due`/`waiting` по `due_at`). Predicate продублирован в четырёх местах и разошся:

- `app/ai_language_tutor/domain/repositories/card_repository.py` — `get_due_new` / `get_due_learning` / `get_due_review` (двухфазная overdue-логика) / `count_stats`;
- `app/ai_language_tutor/services/cards/utils/session_ordering.py:card_category()`;
- `app/ai_language_tutor/services/cards/mappers/card_mapper.py` — флаг `"learning": bool`;
- `app/templates/index.html` — JS `cardCategory()` / `cardStatus()` (~4550–4579), дублирующие бэкенд.

Хранится только `(repetitions, interval_minutes, due_at)` — статус всегда вычисляется. Это сохраняется: новых колонок и миграций не будет.

## Goals / Non-Goals

**Goals:**

- Единая точка определения статуса на бэкенде (`new` / `learning` / `waiting`).
- API отдаёт готовое поле `status`; фронт перестаёт пересчитывать статусы самостоятельно (кроме форматирования отсчёта).
- Один слайдер `new_pct` (дефолт 20) вместо `new_pct`/`learning_pct`/`review_pct`.
- Удаление `get_due_review` и двухфазной overdue-логики.
- Фильтр по статусу в списке карт (API + UI).

**Non-Goals:**

- Изменения SM-2, полей карточки в БД, миграции Alembic.
- Изменения лимита «again» (3 показа), daily-goal, экспорта/импорта дек.
- Переименование capability и переписывание спек, не указанных в proposal.

## Decisions

### D1. Статус вычисляется, не хранится

Альтернативы: колонка `status` с фоновым «протуханием» (дрейф, cron) или триггеры. Отвергаем: `due_at <= now` — это отношение к текущему моменту, хранить его бессмысленно; вычисление бесплатное.

### D2. Единая точка определения — `services/cards/utils/card_status.py` (новый модуль)

```python
class CardStatus(StrEnum):
    NEW = "new"
    LEARNING = "learning"
    WAITING = "waiting"

def card_status(card: Card, now: datetime) -> CardStatus: ...
```

Сравнение с `now` передаётся параметром (тестируемость, отсутствие скрытой зависимости от часов). `session_ordering.card_category()` удаляется — для сессии категория = статус (`new`/`learning`), т.к. в сессию попадают только due-карты.

Репозиторий использует SQL-предикаты, зеркальные `card_status` (SQLAlchemy не может звать Python-функцию per-row), но сами предикаты выносятся в единые SQL-выражения-помощники рядом с `card_status.py` (или в `card_repository` как переиспользуемые `ColumnElement`), чтобы фильтр в `GET /cards/?status=` и `count_stats` не дублировали логику.

### D3. `CardDTO`: `learning: bool` → `status: str`

`due_at` остаётся в DTO — фронт форматирует отсчёт из него. В mapper заменяется одна строка; `CardDTO` в `card_schemes.py` — поле `status: Literal["new", "learning", "waiting"]`.

### D4. Сессия: `new_pct` дефолт 20, остаток — learning

`build_session()`: `new_count = limit * new_pct // 100`, `learning_count = limit - new_count`. Добор при нехватке learning → new. Внутри learning — `due_at asc` (самые просроченные первыми; заменяет двухфазную overdue+random логику `get_due_review`). `get_due_review` удаляется полностью; `get_due_learning` расширяется: `(repetitions > 0 OR interval_minutes > 0) AND due_at <= now`.

Аргументация отказа от random-fill: при `due_at asc` каждая due-карта детерминированно всплывает первой, пока её `due_at` не обновится оценкой; случайность больше не нужна для предотвращения «заваливания».

Валидация в `routes/cards.py`: `new_pct` 0–100; `learning_pct`/`review_pct` из сигнатуры удаляются (breaking, фронт и API обновляются в том же change'е).

### D5. `difficulty_focus` — без изменений логики, только имена категорий

Перекрёстная чередование категорий в итоговой очереди — `New`/`Learning` вместо трёх. Ранги полос сложности и математика не меняются.

### D6. Фронтенд: серверный статус + локальное форматирование

- `cardStatus()` (JS) удаляется; используется `card.status` из API.
- `formatTimeLeft()` (index.html:4535) остаётся — форматирует отсчёт для `waiting`.
- Бейджи: `new` → «Новая» (`new-card`), `learning` → «На обучении» (`learning`), `waiting` → только отсчёт (`normal`). CSS-классы `.overdue` и метка «Просрочена» удаляются.
- Сортировка «Практика»: learning (due_at asc) → new → waiting (due_at asc).
- Превью сессии: 2 группы. Слайдер композиции: одна маркерная зона `new_pct` (20% дефолт).
- `localStorage`: ключи настроек сессии и фильтра статуса (см. `cards/status-filter`).

### D7. `count_stats`

`learning` = все виденные карты (`repetitions > 0 OR interval_minutes > 0`), `new` и `due` — как раньше. Bucket'а «review» не появляется.

## Risks / Trade-offs

- [**Breaking API в одном релизе**] `learning_pct`/`review_pct` и `CardDTO.learning` удаляются — фронт (один HTML-файл) обновляется в том же change'е, внешних потребителей API нет → митигировано.
- [**Склеивание learning+review теряет «второй шанс» различать**] осознанно: пользователю метка «Повторение» ничего не говорила; SLA-поведение (порядок по due_at) сохранено.
- [**Разъезд SQL-предикатов и Python-функции**] два описания одного статуса (SQL для фильтров, Python для DTO) — митигируется соседним размещением и общими константами; тесты на эквивалентность предикатов.
- [**Клиентский фильтр статусов на больших колодах**] карточки грузятся целиком и фильтруются локально (как поиск) — при прогрессивном рендере 50/порция перформанс-профиль не меняется.

## Migration Plan

Деплой один: бэкенд + фронт в одном релизе (single-file frontend). Откат — revert коммита. Миграция БД отсутствует. Старые ключи `localStorage` (`new_pct`, `learning_pct`) — молча игнорируются, `new_pct` читается, недостающий `new_pct` → дефолт 20.

## Open Questions

Нет.
