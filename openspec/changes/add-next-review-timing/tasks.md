## 1. Backend: модель данных и миграция

- [x] 1.1 Изменить `Card.interval_days` → `interval_minutes` в `domain/models/card.py`
- [x] 1.2 Добавить миграцию в `CardRepository.__init__`: `ADD COLUMN interval_minutes`, `UPDATE interval_minutes = interval_days * 1440`
- [x] 1.3 Обновить `CardMapper.to_dict`: `interval_days` → `interval_minutes`
- [x] 1.4 Обновить `CardDTO` в `services/cards/schemes/card_schemes.py`
- [x] 1.5 Исправить битый импорт в `card_schemes.py` (`ai_language_tutor.cards` → `ai_language_tutor.services.cards`)

## 2. Backend: SM-2 scheduler

- [x] 2.1 Пересчитать `_good_interval` в минуты (1 → 1440 → 8640 → ...)
- [x] 2.2 Пересчитать `_easy_interval` в минуты (1 → 5760 → 14400 → ...)
- [x] 2.3 Переработать `_apply_grade` для `AGAIN` с relearning logic (10 min ↔ 1440 min)
- [x] 2.4 Обновить `HARD` формулу: `max(1, round(interval × 1.2))` в минутах
- [x] 2.5 Обновить `CardService.review_card` для возврата `interval_minutes`
- [x] 2.6 Добавить тесты на relearning behavior в `test_scheduler.py`

## 3. Backend: тесты

- [x] 3.1 Исправить импорты в `test_scheduler.py` и `test_card_service.py`
- [x] 3.2 Обновить тесты на SM-2 с минутными интервалами
- [x] 3.3 Добавить тесты для relearning (AGAIN → 10 min, AGAIN → 1 day)
- [x] 3.4 Добавить тесты для `formatDuration`-compatible API responses

## 4. Frontend: форматирование времени

- [x] 4.1 Добавить функцию `pluralize(n, one, few, many)` для русского языка
- [x] 4.2 Добавить функцию `formatDuration(minutes)` → "10 минут", "1 день 4 часа"

## 5. Frontend: отображение в списке карт

- [x] 5.1 Добавить badge `↻ <formatDuration>` в `buildCardItem` для каждой карты
- [x] 5.2 Добавить CSS-стили для badge (цветовая индикация: просрочена/новая/в норме)
- [x] 5.3 Добавить статус "Новая" для карт с `repetitions == 0`
- [x] 5.4 Добавить статус "Просрочена" для карт с `due_at <= now`

## 6. Frontend: отображение в панели тренировки

- [x] 6.1 Обновить grade button handler: захватить `interval_minutes` из ответа POST /review
- [x] 6.2 Добавить overlay/сообщение с `formatDuration(interval_minutes)` после выбора grade
- [x] 6.3 Добавить CSS-стили для overlay
- [x] 6.4 Задержка 1.5 сек перед `showNextCard()` после показа времени повтора
