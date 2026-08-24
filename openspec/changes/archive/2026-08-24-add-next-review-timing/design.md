## Context

Система использует SM-2 scheduler с интервалами в целых днях (`interval_days: Integer`). При оценке `Again` интервал всегда сбрасывается на 1 день — слишком долго для relearning. Интервал повтора не отображается пользователю в UI. Требуется переключить на минутную гранулярность, добавить relearning для `Again`, и показывать время до повтора.

См. proposal.md для мотивации и specs/ для требований.

## Goals / Non-Goals

**Goals:**
- Перевести SM-2 на минуты (`interval_minutes`), сохранив таблицу интервалов (1 день → 6 дней → 10 дней → ... в минутах).
- Добавить relearning для `Again` (10 мин → 1 день → back to normal).
- Отображать время до повтора в списке карт и в панели тренировки.

**Non-Goals:**
- Исправление сломанных тестов (separate change: `fix-broken-card-imports`).
- Оптимизация N+1 запросов в `fetch_with_stats` (отдельное изменение).
- Согласование DTO-моделей (`CardDTO` и т.д.) — используемый `dict[str, Any]` остаётся как есть.

## Decisions

### 1. Единица измерения: минуты (не секунды)

**Решение:** `interval_minutes: Integer`.

Минуты достаточно гранулярны для relearning (10 мин, 1 день = 1440 мин) и не требуют секунд. Хранение в минутах как `Integer` сохраняет простоту SQL-запросов (`due_at <= now`).

**Альтернативы:**
- `interval_seconds: Integer` — избыточная гранулярность, усложняет читаемость.
- `JSONB` с `{days, hours, minutes}` — избыточно для SM-2.

### 2. Relearning для `Again`: heuristic на основе текущего интервала

**Решение:** без колонки `relearning: Boolean`. Определяем relearning через `interval_minutes < 1440`.

```
IF grade == AGAIN:
  IF interval_minutes >= 1440:  # normal → relearning step 1
    interval = 10
  ELSE:  # relearning step 2
    interval = 1440
  reps = 0
  ease -= 0.2
```

**Альтернативы:**
- `relearning: Boolean` колонка — требует схему change, миграцию.
- Хранить `relearning_step: Integer` — сложнее, минимум выигрыша для 2-этапной модели.

### 3. Миграция БД: rename + convert

```sql
-- В CardRepository.__init__:
ALTER TABLE cards ADD COLUMN IF NOT EXISTS interval_minutes INTEGER DEFAULT 0 NOT NULL;
-- Миграция данных только если старая колонка существует (DO-блок с EXECUTE
-- для избежания ошибки разбора при отсутствии interval_days на свежей таблице):
DO $$
DECLARE col_exists boolean;
BEGIN
  SELECT EXISTS (SELECT 1 FROM information_schema.columns
                 WHERE table_name = 'cards' AND column_name = 'interval_days')
  INTO col_exists;
  IF col_exists THEN
    EXECUTE 'UPDATE cards SET interval_minutes = interval_days * 1440 WHERE interval_days > 0 AND interval_minutes = 0';
    EXECUTE 'ALTER TABLE cards DROP COLUMN interval_days';
  END IF;
END $$;
```

**Альтернативы:**
- `RENAME COLUMN interval_days TO interval_minutes` + отдельный `UPDATE` — более clean, но `RENAME` не всегда поддерживается в DDL-миграциях в Python.
- Мы выбираем `ADD COLUMN + UPDATE` с DO-блоком для максимальной совместимости с PostgreSQL. DO-блок с `EXECUTE` избегает ошибки `UndefinedColumn`, когда таблица создана свежо (`create_all` уже создал `interval_minutes`).

### 4. Frontend: formatDuration с русским pluralize

```js
function pluralize(n, one, few, many) {
    const mod10 = n % 10, mod100 = n % 100;
    if (mod10 === 1 && mod100 !== 11) return one;
    if ([2,3,4].includes(mod10) && ![12,13,14].includes(mod100)) return few;
    return many;
}

function formatDuration(min) {
    if (min <= 0) return "сейчас";
    const d = Math.floor(min / 1440);
    const h = Math.floor((min % 1440) / 60);
    const m = min % 60;
    const parts = [];
    if (d) parts.push(d + " " + pluralize(d, "день", "дня", "дней"));
    if (h) parts.push(h + " " + pluralize(h, "час", "часа", "часов"));
    if (m) parts.push(m + " " + pluralize(m, "минута", "минуты", "минут"));
    return parts.join(" ");
}
```

### 5. UI: badge в card list + overlay в review panel

**Card list (deck page):** добавляем badge `↻ <formatDuration>` в `buildCardItem`.

**Review panel:** после POST `/review` с `interval_minutes`, показываем overlay с `formatDuration` на 1.5 сек, затем `showNextCard()`.

## Architecture Overview

```
┌──────────────────────────────────────────────────────────┐
│  Frontend (index.html)                                    │
│                                                           │
│  Card List:                                               │
│  [front] [back]  ← badge: "↻ 6 дней"                     │
│                                                           │
│  Review Panel:                                            │
│  [front]                                                   │
│  [Show answer] → [back]                                   │
│  [Again][Hard][Good][Easy]                                │
│     │                                                      │
│     ▼ POST /review → {interval_minutes, due_at}           │
│  [overlay: "Следующее повторение: 10 минут"] (1.5s)        │
│     │                                                      │
│     ▼ showNextCard()                                       │
└──────────────────────────────────────────────────────────┘
│                                                           │
│  Backend (routes → service → repository → models)          │
│                                                           │
│  POST /v1/cards/{id}/review                              │
│    → CardService.review_card()                             │
│    → SM2Scheduler.review() (minutes)                       │
│      ├─ AGAIN: 10 min → 1440 min                          │
│      ├─ HARD: max(1, round(interval × 1.2))               │
│      ├─ GOOD: 1440 → 8640 → max(i+1, i×ease)              │
│      └─ EASY: 5760 → 14400 → max(i+1, i×ease×1.3)         │
│    → returns {card_id, grade, interval_minutes, due_at}   │
└──────────────────────────────────────────────────────────┘
```

## Risks / Trade-offs

| Risk | Mitigation |
|---|---|
| **BREAKING API**: `interval_days` → `interval_minutes` в ответе карты и review | Обновляем все consumers (cards route, card mapper, DTO). Migration скрипт конвертирует значения. |
| **Миграция**: существующие карты с `interval_days > 0` | `UPDATE cards SET interval_minutes = interval_days * 1440` в `CardRepository.__init__` |
| **Relearning heuristic** может misfire для карт с `interval_minutes = 0` (новые) | `AGAIN` на новой карте (`interval_minutes = 0 < 1440`) → `interval = 10`. Это корректно: 10 минут для новой карты в relearning. |
| **Frontend formatDuration** для больших интервалов (100+ дней) | Русская pluralization обрабатывает 3 формы корректно. При > 1 месяца можно показывать "100 дней" или добавить "месяцы" — scope: минуты/часы/дни достаточно. |
| **Тесты нарушены** | Не в scope. Требуется отдельное изменение `fix-broken-card-imports`. |

## Migration Plan

1. `Card` модель: `interval_days` → `interval_minutes`.
2. `CardRepository.__init__`:
   - `ALTER TABLE cards ADD COLUMN IF NOT EXISTS interval_minutes INTEGER DEFAULT 0 NOT NULL`
   - DO-блок: если `interval_days` существует → `UPDATE cards SET interval_minutes = interval_days * 1440` + `ALTER TABLE cards DROP COLUMN interval_days`
3. `SM2Scheduler`: пересчитать все интервалы в минуты.
4. `CardService.review_card`: возвращать `interval_minutes`.
5. `CardMapper`: сериализовать `interval_minutes`.
6. `CardDTO`: `interval_days` → `interval_minutes`.
7. Frontend: добавить `formatDuration`, badge, overlay.
8. Тесты: обновить `test_scheduler.py` и `test_card_service.py` на минуты.

## Open Questions

Нет открытых вопросов — все решения зафиксированы выше.
