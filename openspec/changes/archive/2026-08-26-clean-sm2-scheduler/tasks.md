## 1. Scheduler — замена алгоритма SM-2

- [x] 1.1 Переработать `SM2Scheduler._apply_grade()`: Again → reps=0, interval=1, EF−0.70; Hard/Good/Easy → reps+1, interval по формуле, ease по quality-шкале
- [x] 1.2 Добавить метод `_new_ease(ease_factor, grade)`: Hard −0.30, Good −0.05, Easy +0.15
- [x] 1.3 Добавить метод `_calc_interval(reps, interval, ease)`: reps=1→1440, reps=2→8640, reps>=3→max(1, round(prev×ease))
- [x] 1.4 Удалить `_good_interval()`, `_easy_interval()`, `RELEARNING_THRESHOLD_MINUTES`
- [x] 1.5 Переписать все 10 тестов в `tests/test_scheduler.py` под новую формулу

## 2. Backend — статистика и mapper

- [x] 2.1 Обновить `CardRepository.count_stats()`: добавить подсчёт `learning` (reps=0, interval>0)
- [x] 2.2 Обновить `CardMapper.to_dict()`: добавить поле `learning` (reps=0, interval>0)
- [x] 2.3 Обновить `CardDTO` в `card_schemes.py`: добавить поле `learning: bool`

## 3. Frontend — badge и stats

- [x] 3.1 Обновить badge logic в `buildCardItem()`: добавить статус "На обучении" для reps=0, interval>0
- [x] 3.2 Обновить CSS для `.review-badge.learning` (цвет/стиль)

## 4. Frontend — again в dueQueue

- [x] 4.1 В обработчике grade buttons: при again вернуть карту в конец `dueQueue` (обновив interval/due_at из ответа API)

## 5. Верификация

- [x] 5.1 Запустить `poetry run ruff check .` — убедиться что нет ошибок линтера
- [x] 5.2 Запустить `poetry run mypy app/` — убедиться что нет ошибок типизации
- [x] 5.3 Запустить `poetry run pytest tests/test_scheduler.py -v` — все тесты проходят
- [x] 5.4 Запустить `poetry run pytest tests/test_card_service.py -v` — тесты сервиса проходят
