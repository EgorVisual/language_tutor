# Design: Отбор пройденных карточек с мягким весом (deck-exercises-reviewed-cards-weighting)

## Context

- Мотивация — в `proposal.md` (Why); требования — в дельта-спеке `specs/deck-exercises/spec.md`.
- Сборка сессии сосредоточена в `app/ai_language_tutor/services/exercises/service.py`:
  - `build_session` (`:282-296`): проверка владения декой → `fetch_all(deck_id)` → `session_id = uuid4()` → `_shuffle_cards(cards, session_id)` → `_compose_tasks(...)`.
  - `_shuffle_cards` (`:334-338`): `_deterministic_rng(f"{session_id}:cards").shuffle(shuffled)`.
  - `_compose_tasks` (`:340-353`) разводит по `_compose_matching` / `_compose_single_type` / `_compose_mixed`.
  - `_deterministic_rng` (`:64-65`): `random.Random(seed)`, seed-строки стабильны между запусками.
- Выборка карточек — `CardRepository.fetch_all` (`domain/repositories/card_repository.py:98-116`): фильтрует `is_draft == false`, сортирует `due_at ASC`; поля `review_count`/`lapses` уже есть на модели `Card` (`domain/card/model.py:33-34`).
- Фактическая сложность — `again_percent(review_count, lapses)` в `domain/difficulty.py:1-4`: `round(lapses / review_count * 100)`, `None` при `review_count <= 0`.
- Понятия «пройденная» нет; критерий `review_count > 0` уже используется в `services/stories/selection.py:26,31` (приоритет «сложные → новые»).

## Goals / Non-Goals

**Goals:**
- Собрать сессию только из пройденных карточек (`review_count > 0`), детерминированно.
- Мягко взвесить отбор по `again_percent` (вес 1.0..2.0) без изменения существующей логики компоновки типов.
- Не менять проверку ответов, XP, отчёт и XP-дедупликацию.

**Non-Goals:**
- Новые поля/статусы в БД («выучена») и миграции.
- Изменение SRS-практики, SM-2, `review_count`/`lapses`.
- Изменение контракта эндпоинтов и схем (кроме допустимого пустого `tasks`).
- Изменение отбора слов для историй.

## Decisions

### D1. Фильтр пройденности — в сервисе, после `fetch_all`

После `fetch_all(deck_id=deck_id)` в `build_session` отбрасываем карточки с `review_count == 0`:

```python
cards = [c for c in await self._card_repository.fetch_all(deck_id=deck_id) if c.review_count > 0]
```

`fetch_all` уже возвращает полные объекты `Card` с `review_count`, поэтому отдельный запрос не нужен; для типичных дек это дёшево.

**Альтернатива (отклонена):** фильтр в SQL через новый параметр `fetch_all`. Отклонено: `fetch_all` общий, а `review_count` уже в памяти; новый параметр/запрос — лишняя поверхность без выигрыша.

### D2. Вес карточки

```python
def _card_weight(card) -> float:
    pct = again_percent(card.review_count, card.lapses)
    return 1.0 + (pct or 0) / 100.0
```

Фильтр D1 гарантирует `review_count > 0`, но `(pct or 0)` защищает от `None` на случай будущих изменений. Диапазон 1.0..2.0, монотонность по `again_percent` — из формулы (требование «Мягкое взвешивание…»).

### D3. Взвешенный порядок — Efraimidis–Spirakis на детерминированном RNG

Заменяем `_shuffle_cards` на взвешенную сортировку, сохраняя seed `f"{session_id}:cards"` и детерминизм:

```python
def _weighted_order_cards(self, cards, session_id) -> list[Card]:
    rng = _deterministic_rng(f"{session_id}:cards")
    return sorted(cards, key=lambda c: rng.random() ** (1.0 / _card_weight(c)), reverse=True)
```

Это взвешенная выборка без возврата (алгоритм Efraimidis–Spirakis): ключ `u ** (1/w)`, `u ~ Uniform(0,1)`. Даёт мягкое смещение в пользу карточек с большим весом, сохраняет «не более 2×» по диапазону весов и детерминированность для фиксированного `session_id`.

**Альтернативы (отклонены):**
- Повторный `random.choices(remaining, weights)` с удалением выбранного — корректно, но больше кода и накладные расходы на пересчёт кумулятивных весов на каждом шаге.
- Весовая сортировка по `rng.random() / weight` — эквивалентный по духу, но классический `u ** (1/w)` стандартен и читаем.

### D4. Компоновка заданий не меняется

`_compose_tasks`, `_compose_single_type`, `_compose_matching`, `_compose_mixed` продолжают работать по уже упорядоченному списку карточек. `matching` (чанки по 4) наследует взвешивание автоматически — отдельной логики не требуется (A-02). Дистракторы/опции/анаграммы по-прежнему строятся с seed `f"{session_id}:{task_type.value}:{card.id}"`.

### D5. Пустой и недостаточный пул

- Пусто: `cards` после фильтра пуст → `build_session` возвращает `{"session_id": session_id, "tasks": []}` (не `None`, не ошибка). Фронтенд по `tasks.length === 0` показывает пустое состояние.
- Недостаточно: лимит больше числа пройденных карточек — существующие функции уже останавливаются по исчерпанию карточек и не дублируют карточку; поведение сохраняется без правок.

### D6. Контракт API не меняется

`GET /decks/{deck_id}/exercises/session` по-прежнему возвращает `{session_id, tasks}`; пустой `tasks` — валидный ответ. Схемы `scheme/exercises.py` не меняются. Новый i18n-ключ для текста пустого состояния (Q-01) — единственное изменение фронтенда.

### D7. Тесты

- Юнит `tests/unit/test_exercises_engine.py`: добавить тесты фильтра, веса (`_card_weight`), детерминизма взвешенного порядка (одинаковый `session_id` → одинаковый порядок), монотонности веса.
- Интеграционные `tests/integration/test_exercises_service.py` и `test_exercises_api.py`: существующие фикстуры создают карточки с `review_count == 0` — после изменения они перестанут попадать в сессию. Задачи включают перевод фикстур на `review_count > 0` и добавление сценариев «пустой пул», «меньше лимита», «новые исключаются».

## Risks / Trade-offs

- [Существующие тесты падают из-за `review_count == 0`] → отдельная задача на актуализацию фикстур до `review_count > 0` + новые сценарии.
- [Взвешенный отбор — вероятностный по природе] → спека фиксирует вес и монотонность (детерминированно проверяемо), а «в среднем чаще» — свойство алгоритма; тесты проверяют порядок для фиксированного seed, а не частоты.
- [`random.Random` помечен `S311`] → существующий `# noqa: S311` в `_deterministic_rng` сохраняется; детерминизм здесь — требование, а не безопасность.
- [Крайний случай `u = 0.0` в `random.random()`] → ключ `0 ** (1/w) = 0`, карточка окажется в конце; событие пренебрежимо и всё ещё детерминированно для фиксированного seed.

## Migration Plan

- Схема БД не меняется, Alembic-миграций нет.
- Развёртывание: обычный деплой кода бэкенда (+ при необходимости новый i18n-ключ пустого состояния во всех пакетах с паритетом). Откат — откат коммита.

## Open Questions

- Q-01. Точный текст пустого состояния «нет пройденных карточек» — решается на этапе локализации (новый ключ `exercise.*` во всех 7 `ui.json` с паритетом), не влияет на спеку, подход или разбиение задач.
