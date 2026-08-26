## Контекст

Текущий `SM2Scheduler` (`app/ai_language_tutor/services/cards/utils/scheduler.py`) реализует гибридный алгоритм: фиксированные шаги для первых Good/Easy, SM-2 формула для остальных, relearning-логика для Again. Это не соответствует стандартному SM-2 и создаёт непредсказуемое поведение.

Дизайн описывает замену на чистый SM-2 с минимальным интервалом 1 минута.

## Архитектура решения

```
┌──────────────────────────────────────────────────────────────────┐
│                     ИЗМЕНЕНИЯ В КОДЕ                             │
├──────────────────────────────────────────────────────────────────┤
│                                                                  │
│  scheduler.py            ─── ПОЛНАЯ ПЕРЕРАБОТКА                  │
│  ├── Grade enum          ─── БЕЗ ИЗМЕНЕНИЙ                      │
│  ├── ReviewOutcome       ─── БЕЗ ИЗМЕНЕНИЙ                      │
│  ├── SM2Scheduler        ─── НОВЫЕ КОНСТАНТЫ + _apply_grade()   │
│  └── УДАЛЯЮТСЯ:          _good_interval(), _easy_interval()     │
│                           RELEARNING_THRESHOLD_MINUTES           │
│                                                                  │
│  card.py                 ─── БЕЗ ИЗМЕНЕНИЙ (нет нового поля)     │
│  card_repository.py      ─── count_stats() +learning            │
│  card_mapper.py          ─── +learning в dict                    │
│  service.py              ─── БЕЗ ИЗМЕНЕНИЙ                      │
│  card_schemes.py         ─── CardDTO +learning                   │
│                                                                  │
│  index.html              ─── badge + grade handler               │
│                                                                  │
└──────────────────────────────────────────────────────────────────┘
```

## Детали дизайна

### 1. SM2Scheduler — новый `_apply_grade()`

Текущая структура метода сохраняется: он принимает `(reps, ease, interval, grade)` и возвращает `(new_reps, new_ease, new_interval)`. Меняется только логика внутри.

```python
def _apply_grade(self, repetitions, ease_factor, interval_minutes, grade):
    if grade is Grade.AGAIN:
        new_ease = max(self.MIN_EASE_FACTOR, ease_factor - 0.70)
        return 0, new_ease, self.MIN_INTERVAL_MINUTES  # always 1

    new_reps = repetitions + 1
    new_ease = self._new_ease(ease_factor, grade)
    new_interval = self._calc_interval(new_reps, interval_minutes, new_ease)
    return new_reps, new_ease, new_interval
```

Удаляются: `_good_interval()`, `_easy_interval()`, `RELEARNING_THRESHOLD_MINUTES`.

### 2. SM2Scheduler — новые методы

```python
def _new_ease(self, ease_factor, grade):
    """Ease factor по quality-шкале SM-2."""
    if grade is Grade.HARD:
        return max(self.MIN_EASE_FACTOR, ease_factor - 0.30)
    if grade is Grade.GOOD:
        return max(self.MIN_EASE_FACTOR, ease_factor - 0.05)
    # Easy
    return ease_factor + 0.15

def _calc_interval(self, repetitions, interval_minutes, ease_factor):
    """Интервал: ранние шаги фиксированы, дальше SM-2 формула."""
    if repetitions == 1:
        return 1440  # 1 день
    if repetitions == 2:
        return 8640  # 6 дней
    return max(self.MIN_INTERVAL_MINUTES, round(interval_minutes * ease_factor))
```

### 3. card_repository.py — count_stats()

Добавляется подсчёт `learning`:

```python
def count_stats(self, deck_id, now):
    # ... total и due как раньше ...
    new_count = query.filter(Card.repetitions == 0, Card.interval_minutes == 0).count()
    learning = query.filter(Card.repetitions == 0, Card.interval_minutes > 0).count()
    return {"total": total, "new": new_count, "learning": learning, "due": due}
```

### 4. card_mapper.py —learning в dict

```python
def to_dict(card):
    return {
        # ... существующие поля ...
        "learning": card.repetitions == 0 and card.interval_minutes > 0,
    }
```

### 5. Frontend — badge logic

```javascript
// В buildCardItem(), замена блока badge:
if (card.due_at && new Date(card.due_at) <= cardNow) {
    badge.classList.add('overdue');
    badge.textContent = 'Просрочена';
} else if (card.repetitions === 0 && card.interval_minutes === 0) {
    badge.classList.add('new-card');
    badge.textContent = 'Новая';
} else if (card.repetitions === 0 && card.interval_minutes > 0) {
    badge.classList.add('learning');
    badge.textContent = 'На обучении';
} else {
    badge.classList.add('normal');
    badge.textContent = '↻ ' + formatDuration(card.interval_minutes || 0);
}
```

### 6. Frontend — Again в dueQueue

В обработчике grade buttons, после получения ответа от API:

```javascript
.then(function(data) {
    // ... показ overlay ...
    dueQueue.shift();
    // Если Again И карта на обучении (interval > 0, reps == 0) — вернуть в конец очереди
    if (btn.dataset.grade === 'again' && data.interval_minutes > 0) {
        // Обновить данные карты в dueQueue и добавить в конец
        var updated = Object.assign({}, card, {
            interval_minutes: data.interval_minutes,
            due_at: data.due_at
        });
        dueQueue.push(updated);
    }
    // ... setTimeout для showNextCard ...
})
```

### 7. Миграция БД

Нет. Существующие карты не требуют миграции:
- Карты с `repetitions > 0` остаются в "review phase" — следующий review пересчитает интервал по новой формуле.
- Карты с `repetitions == 0, interval == 0` (новые) — не затронуты.
- Карты с `repetitions == 0, interval > 0` (в текущем relearning) — автоматически попадают в "На обучении", что корректно.

### 8. Тесты

Все 10 тестов в `test_scheduler.py` переписываются:

| Тест | Описание |
|------|----------|
| `test_again_resets_to_1_minute` | Again → reps=0, interval=1, EF−0.70 |
| `test_again_ease_never_below_floor` | Again при EF=1.3 → EF=1.3 |
| `test_good_first_interval_is_1_day` | Good reps=1 → 1440 мин |
| `test_good_second_interval_is_6_days` | Good reps=2 → 8640 мин |
| `test_good_grows_by_ease` | Good reps=3 → prev × EF |
| `test_hard_first_interval_is_1_day` | Hard reps=1 → 1440 мин |
| `test_hard_grows_by_ease` | Hard reps=3 → prev × EF |
| `test_easy_first_interval_is_1_day` | Easy reps=1 → 1440 мин |
| `test_easy_grows_by_ease` | Easy reps=3 → prev × EF |
| `test_due_at_uses_injected_now` | due_at = now + interval |
