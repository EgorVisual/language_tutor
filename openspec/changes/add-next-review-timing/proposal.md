## Why

Пользователи не видят, когда карта будет повторена в следующий раз. Текущая модель SM-2 работает с интервалами в целых днях, а при ошибке (`Again`) интервал всегда сбрасывается на 1 день — это слишком долго для повторного заучивания. Переключение на минутную гранулярность и добавление relearning-ступеней (Anki-style: 10 мин → 1 день) повышают эффективность повторений и дают пользователю прозрачность в планировании.

## What Changes

**BREAKING:** Смена базовой единицы измерения интервала повторения с дней на минуты.

- Изменение модели данных: `interval_days: Integer` → `interval_minutes: Integer` (включая миграцию БД).
- Переработка SM-2 scheduler: интервалы выражаются в минутах, добавлена relearning-логика для `Again` (10 мин → 1 день → нормальный SM-2).
- Minimum interval: 1 минута для всех grade.
- Отображение времени до повтора на странице колоды (badge рядом с картой) и в панели тренировки (после выбора grade).
- Отображение времени для всех карт, не только after-grade.

### New Capabilities
- `next-review-timing`: Отображение времени до следующего повторения карты в UI (deck page card list + training panel), включая русскоязык formatted duration (дни/часы/минуты).

### Modified Capabilities
- `cards`: Изменение модели данных карты (`interval_days` → `interval_minutes`), переработка SM-2 scheduler с relearning logic для `Again`, изменение ответа API `POST /v1/cards/{id}/review`.

## Impact

- **База данных**: миграция `ALTER TABLE cards RENAME COLUMN interval_days TO interval_minutes` + `UPDATE cards SET interval_minutes = interval_days * 1440`. Автомиграция в `CardRepository.__init__`.
- **Backend**: `Card` модель, `CardRepository`, `SM2Scheduler`, `CardService.review_card`, `CardMapper`, `CardDTO`, route response.
- **Frontend**: `index.html` — добавление badge в `buildCardItem`, отображение времени в review panel, функция `formatDuration()`.
- **Тесты**: `tests/test_scheduler.py` и `tests/test_card_service.py` нуждаются в обновлении (интервалы в минутах, новые сценарии для relearning).
- **API**: ответ `POST /v1/cards/{card_id}/review` меняет `interval_days` → `interval_minutes`.

## Risки и неясности

1. **BREAKING CHANGE для API**: клиенты, использующие `interval_days`, нуждаются в обновлении.
2. **Миграция данных**: существующие карты с `interval_days` нужно корректно мигрировать (×1440).
3. **Relearning без столбца состояния**: используется heuristic (`interval < 1 day` для определения второго `Again`), что может быть неточно при редких граничных случаях.
