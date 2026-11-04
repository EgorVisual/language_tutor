## Context

Мотивация — см. proposal.md (Why). Сейчас сложность карты определяется только AI-оценкой `difficulty` (1–10), а фактические счётчики `cards.review_count` и `cards.lapses` уже собираются при каждой тренировке (`CardService.review_card`), но не используются ни для отображения, ни для подбора карт.

Ключевые точки кода:
- `app/ai_language_tutor/domain/models/card.py` — колонки `review_count`, `lapses` (уже есть).
- `app/ai_language_tutor/services/cards/mappers/card_mapper.py` — `card_to_dict`: единая точка формирования представления карты; уже отдаёт `review_count` и `lapses`.
- `app/ai_language_tutor/domain/difficulty.py` — `classify_difficulty`, `difficulty_rank`, `difficulty_rank_expression` (AI-сложность).
- `app/ai_language_tutor/domain/repositories/card_repository.py` — `_focus_order` (SQL-порядок выборки due-карт).
- `app/ai_language_tutor/services/cards/utils/session_ordering.py` — `order_session` (финальный порядок очереди).

Ограничение: метрика должна вычисляться на лету (без новой колонки и без миграции), так как `review_count` и `lapses` меняются при каждом ревью.

## Goals / Non-Goals

**Goals:**
- Вычислять `again_percent` из существующих колонок, не меняя схему БД.
- Отдавать `again_percent` в представлении карты и отображать его в списке деки и в практике.
- Использовать фактическую сложность как вторичный ключ сортировки при `difficulty_focus != any` — и в SQL-выборке, и в финальном порядке очереди.
- Различить AI-оценку и фактическую сложность в UI (переименование лейбла).

**Non-Goals:**
- Не менять SM-2-алгоритм и не трогать обновление `review_count`/`lapses`.
- Не вводить обратную связь фактической сложности в AI-scoring (`difficulty`) — это отдельная возможность.
- Не добавлять минимальный порог выборки (`review_count >= N`) для применения коэффициента — простота, см. Risks.
- Не менять UI-элементы настроек практики (`difficulty_focus` остаётся как есть).

## Decisions

### D1. `again_percent` — вычисляемое поле, не колонка

Значение выводится из `lapses / review_count × 100`, округляется до целого; при `review_count == 0` — `null`.

- **Почему:** данные уже есть, деление на ноль обрабатывается локально, нет миграции и риска рассинхрона счётчиков.
- **Альтернатива (отклонена):** хранить `again_percent` колонкой и обновлять при ревью — избыточная денормализация, требует миграцию и обновление всех существующих карт.

Единая точка вычисления — чистая функция в `difficulty.py`:

```python
def again_percent(review_count: int, lapses: int) -> int | None:
    if review_count <= 0:
        return None
    return round(lapses / review_count * 100)
```

`card_mapper` вызывает её и добавляет `again_percent` в `card_to_dict`.

### D2. Классификация и ранг фактической сложности

Зеркалируем существующую структуру `difficulty.py`, переиспользуя ту же таблицу рангов `_RANKS`:

```python
AGAIN_HARD_MIN = 40
AGAIN_MEDIUM_MIN = 15

def classify_again(again_percent: int | None) -> str:
    # "hard" | "medium" | "low" | "none"

def again_rank(again_percent: int | None, focus: str) -> int:
    # _RANKS[focus][classify_again(...)]

def again_rank_expression(focus: str) -> Any | None:
    # SQL case(), None для FOCUS_ANY
```

- **Пороги:** hard ≥ 40%, medium ≥ 15%, low ≥ 0%, `none` при `null`. Зеркальны по смыслу шкале AI-сложности (hard ≥ 8 из 10).
- **Почему бакеты, а не непрерывное значение:** совместимо с существующей ранговой моделью `difficulty_rank`, меньше правок и легче тестировать. Непрерывная сортировка по `again_percent` потребовала бы отдельной логики направления для `medium`-фокуса.
- **Альтернатива (отклонена):** взвешенная смесь `w·AI + (1−w)·again%` в один скаляр — тянет нормализацию шкал, подбор весов и обработку пропусков; лексикографический второй ключ предсказуемее.

### D3. SQL-выражение ранга для выборки

`again_rank_expression(focus)` строит `case()`, который сначала вычисляет `again_percent`, затем бакетирует и мапит в ранг:

```python
pct = case(
    (Card.review_count > 0, Card.lapses * 100.0 / Card.review_count),
    else_=None,
)
return case(
    (pct >= AGAIN_HARD_MIN, ranks["hard"]),
    (pct >= AGAIN_MEDIUM_MIN, ranks["medium"]),
    (pct >= 0, ranks["low"]),
    else_=ranks["none"],
)
```

`_focus_order(focus)` возвращает список обоих выражений (AI-ранг, затем фактический ранг), для `FOCUS_ANY` — пустой список (поведение без изменений).

- **Почему в SQL:** `limit` обрезает выборку на уровне БД; без SQL-ранга коэффициент не влиял бы на то, какие карты попадают в сессию.
- **Защита от деления на ноль:** guard `review_count > 0` + умножение на `100.0` (float-деление). В PostgreSQL `2 * 100.0 / 5` даёт `40.0`.

### D4. Вторичный ключ в `order_session`

`order_session` группирует карты по кортежу `(difficulty_rank, again_rank)`, затем `sorted(grouped)` и `_interleave` внутри каждой группы. Условие досрочного выхода для `FOCUS_ANY` сохраняется.

- **Почему кортеж, а не дополнительный проход:** минимально трогает существующую логику чередования `New`/`Learning` внутри ранга.

### D5. Отображение и i18n

- В списке карт (`buildCardItem`): строка «Сложность: N/M (P%)» в деталях карты (или бейдж), только при `review_count > 0`.
- В практике (`#card-difficulty` рядом): бейдж «Сложность: N/M (P%)», только при `review_count > 0`.
- AI-оценка переименовывается: `card.difficulty` = «Сложность (ИИ):» (было «Сложность:»), чтобы не путать с фактической. Добавляется новый ключ для фактической (например `card.factual_difficulty` = «Сложность:»).

Формат «N/M (P%)» собран на клиенте из уже доступных полей `lapses`, `review_count` и `again_percent` (все приходят в представлении карты).

## Risks / Trade-offs

- **[Малая выборка даёт шумный коэффициент]** Карта с 1 ревью даёт 0% или 100% и влияет на порядок. → Mitigation: формат «N/M (P%)» показывает объём выборки пользователю; осознанно отложили порог `review_count >= N` (см. Non-Goals).
- **[/ Historical данные занижены]** Миграция `b86a9f9ae582` заполнила `review_count = repetitions`, а `lapses = 0`, поэтому у старых карт `again_percent` первое время занижен. → Mitigation: метрика само-корректируется по мере накопления ревью; бэкфилл не требуется.
- **[Две «Сложности»]** Риск путаницы пользователя между AI и фактом. → Mitigation: переименование AI-лейбла в «Сложность (ИИ)», различие в экспорте уже есть (`deck.export_difficulty` = «сложность (оценка ИИ)»).
- **[SQL-выражение растёт]** Вычисление `again_percent` в `case()` на каждый запрос due-карт добавляет нагрузку. → Mitigation: выражение считается только при `difficulty_focus != any`; индексы не затрагиваются (фильтр по `deck_id`, `due_at` остаются ведущими).

## Migration Plan

Миграций БД нет. Развёртывание — обычное обновление кода. Откат — откат кода (новое поле `again_percent` просто перестанет вычисляться, лейблы вернутся).

## Open Questions

<!-- нет: решения, меняющие specs/подход/задачи, отсутствуют -->
