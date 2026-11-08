## 1. Модели и миграция

- [x] 1.1 Добавить поля на `User` (`total_xp`, `current_streak`, `freezes_available`, `daily_xp_goal`, `last_counted_msk_date`, `last_freeze_week_start`) в `app/ai_language_tutor/domain/user/model.py`
- [x] 1.2 Создать модель `XpEvent` (`domain/gamification/`) с уникальным ограничением `(user_id, action_type, dedup_key)`
- [x] 1.3 Создать модель `XpCoefficient` (key/value) с сидированием дефолтов
- [x] 1.4 Импортировать новые модели в `domain/__init__.py`
- [x] 1.5 Сгенерировать миграцию поверх `881e2eb232f3`: новые колонки и таблицы, дроп `decks.daily_goal` и `cards.daily_goal_counted_on` (+ индекс), сидирование коэффициентов

## 2. Сервис геймификации

- [x] 2.1 Создать `GamificationService`: начисление XP с вставкой в `xp_events` и обновлением `User.total_xp`
- [x] 2.2 Реализовать идемпотентность через конфликт уникального ключа журнала
- [x] 2.3 Реализовать чтение коэффициентов с применением только к будущим начислениям
- [x] 2.4 Реализовать дневную XP-цель: установка/снятие и подсчёт `xp_today`/`reached` по московскому дню
- [x] 2.5 Реализовать серию и заморозку (ленивый пересчёт, пополнение заморозки 1/неделю по понедельнику)
- [x] 2.6 Реализовать уровень как функцию от `total_xp`

## 3. Интеграция источников XP

- [x] 3.1 Начислить XP за оценку `hard`/`good`/`easy` в `CardService.review_card` (`services/cards/service.py`)
- [x] 3.2 Начислить XP за реплику в чате в `ConversationService.save_exchange` с дневным потолком
- [x] 3.3 Добавить событие завершения чтения истории и начисление XP по размеру (`services/stories/service.py` + новый метод)

## 4. API

- [x] 4.1 Добавить роутер `GET /api/v1/gamification` (сводка XP/уровня/серии/заморозки/цели)
- [x] 4.2 Добавить `PUT /api/v1/gamification/daily-goal`
- [x] 4.3 Добавить `POST /api/v1/stories/{story_id}/complete`
- [x] 4.4 Убрать `daily_goal` из ответа `POST /api/v1/cards/{card_id}/review`, добавить `xp_gained`

## 5. Удаление per-deck daily goal

- [x] 5.1 Удалить `DailyGoalService`, эндпоинты `GET/PUT /api/v1/decks/{deck_id}/daily-goal` и схемы `DailyGoalRequest/Response`
- [x] 5.2 Убрать вызов `DailyGoalService` и поле `daily_goal` из `CardService.review_card`
- [x] 5.3 Убрать виджет и действие Daily goal из UI колоды (`app/templates/index.html`)

## 6. Admin-панель

- [x] 6.1 Добавить ModelView для `xp_coefficients` и зарегистрировать в `domain/admin.py`
- [x] 6.2 Обновить `UserAdmin` новыми полями XP/серии/заморозки

## 7. Frontend

- [x] 7.1 Вывести показатели XP/уровня/серии и виджет дневной XP-цели в панели пользователя
- [x] 7.2 Вызывать `POST /api/v1/stories/{story_id}/complete` по завершении чтения истории

## 8. Тесты

- [x] 8.1 Unit-тесты `GamificationService` (начисление, идемпотентность, коэффициенты, цель, серия, заморозка, уровень)
- [x] 8.2 Интеграционные тесты `GET /api/v1/gamification` и `PUT /api/v1/gamification/daily-goal`
- [x] 8.3 Интеграционный тест `POST /api/v1/stories/{story_id}/complete`
- [x] 8.4 Обновить/удалить тесты daily-goal (`test_daily_goal_service.py`, `test_daily_goal_api.py`)
- [x] 8.5 Обновить тесты ответа оценки карточки и admin CRUD для коэффициентов
