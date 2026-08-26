## MODIFIED Requirements

### Requirement: Тренировка карты (SM-2)

Система SHALL позволять оценить карту по стандартному алгоритму SM-2 (Piotr Wozniak, SuperMemo 2) с минимальным интервалом 1 минута.

Доступные оценки SHALL быть: `again` (quality=0), `hard` (quality=2), `good` (quality=3), `easy` (quality=5).

Алгоритм SM-2 SHALL работать следующим образом (интервалы в минутах):

| Оценка | quality | repetitions | interval_minutes | ease_factor |
|--------|---------|-------------|------------------|-------------|
| again | 0 | 0 (сброс) | 1 | max(1.3, ease − 0.70) |
| hard | 2 | reps + 1 | max(1, round(prev × ease)) | max(1.3, ease − 0.30) |
| good | 3 | reps + 1 | max(1, round(prev × ease)) | max(1.3, ease − 0.05) |
| easy | 5 | reps + 1 | max(1, round(prev × ease)) | ease + 0.15 |

Ранние шаги (перехватываются ДО формулы `prev × ease`):
- repetitions == 1 → 1440 (1 день)
- repetitions == 2 → 8640 (6 дней)
- repetitions >= 3 → max(1, round(prev_interval × ease_factor))

Правило PASS/FAIL:
- quality >= 3 (good, easy) → PASS: reps += 1, interval по формуле
- quality < 3 (again, hard) → FAIL: again = сброс reps=0, interval=1; hard = reps+1, interval по формуле

Минимальный `interval_minutes` SHALL быть 1 (1 минута).

Минимальный `ease_factor` SHALL быть 1.3.

Начальный `ease_factor` SHALL быть 2.5.

Начальный `repetitions` SHALL быть 0.

Начальный `interval_minutes` SHALL быть 0.

#### Scenario: Тренировка карты с оценкой "Good"

- **WHEN** пользователь нажимает кнопку "Good" на карте
- **THEN** система отправляет `POST /api/v1/cards/{card_id}/review` с телом `{ "grade": "good" }`
- **AND** если repetitions == 1: interval = 1440 (1 день), ease − 0.05
- **AND** если repetitions == 2: interval = 8640 (6 дней), ease − 0.05
- **AND** если repetitions >= 3: interval = max(1, round(prev × ease)), ease − 0.05
- **AND** система возвращает `{ "card_id": N, "grade": "good", "interval_minutes": N, "due_at": "<ISO>" }`

#### Scenario: Тренировка карты с оценкой "Again"

- **WHEN** пользователь нажимает кнопку "Again" на карте
- **THEN** система сбрасывает `repetitions` до 0
- **AND** система устанавливает `interval_minutes = 1` (1 минута)
- **AND** система уменьшает `ease_factor` на 0.70 (минимум 1.3)
- **AND** карта становится доступной для повторного повторения через 1 минуту

#### Scenario: Тренировка карты с оценкой "Hard"

- **WHEN** пользователь нажимает кнопку "Hard" на карте
- **THEN** система увеличивает `repetitions` на 1
- **AND** если repetitions == 1: interval = 1440 (1 день), ease − 0.30
- **AND** если repetitions == 2: interval = 8640 (6 дней), ease − 0.30
- **AND** если repetitions >= 3: interval = max(1, round(prev × ease)), ease − 0.30

#### Scenario: Тренировка карты с оценкой "Easy"

- **WHEN** пользователь нажимает кнопку "Easy" на карте
- **THEN** система увеличивает `repetitions` на 1
- **AND** если repetitions == 1: interval = 1440 (1 день), ease + 0.15
- **AND** если repetitions == 2: interval = 8640 (6 дней), ease + 0.15
- **AND** если repetitions >= 3: interval = max(1, round(prev × ease)), ease + 0.15

#### Scenario: Карта не найдена при тренировке

- **WHEN** пользователь пытается оценить карту с несуществующим `id`
- **THEN** система возвращает ошибку 404 "Card not found"

### Requirement: Статистика карт

Система SHALL возвращать статистику карт.

Опционально SHALL фильтровать по `deck_id`.

Статистика SHALL включать:
- `total` — общее количество карт
- `new` — количество новых карт (с `repetitions == 0` И `interval_minutes == 0`)
- `learning` — количество карт на обучении (с `repetitions == 0` И `interval_minutes > 0`)
- `due` — количество карт, доступных для тренировки (`due_at <= now`)

#### Scenario: Просмотр статистики

- **WHEN** пользователь запрашивает `GET /api/v1/cards/stats?deck_id={deck_id}`
- **THEN** система возвращает `{ "total": N, "new": N, "learning": N, "due": N }`
