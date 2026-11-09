## 1. Домен и миграция

- [x] 1.1 Создать модель `ActivityEvent` (`activity_events`) в `app/ai_language_tutor/domain/activity/model.py` с полями `user_id`, `event_type`, `entity_id`, `payload`, `msk_date`, `created_at` и константами типов событий `card_review`, `story_read`
- [x] 1.2 Реэкспортировать `ActivityEvent` в `app/ai_language_tutor/domain/__init__.py`
- [x] 1.3 Сгенерировать и дополнить миграцию Alembic (`down_revision = "613a57fe1543"`): таблица `activity_events`, индексы по `user_id`, `event_type`, `msk_date` и композитный `(user_id, event_type, msk_date)`
- [x] 1.4 Прогнать `alembic upgrade head` и проверить создание таблицы

## 2. Сервис журнала

- [x] 2.1 Создать `ActivityLogService` с методами `record_card_review(user_id, card_id, grade)` и `record_story_read(user_id, story_id)`
- [x] 2.2 Реализовать best-effort запись: ошибка вставки события не откатывает основное действие и логируется
- [x] 2.3 Реализовать чтение событий пользователя с фильтрами (`event_type`, диапазон `msk_date`) и пагинацией

## 3. Интеграция в существующие сервисы

- [x] 3.1 В `CardService.review_card` добавить вызов записи события `card_review` после сохранения карточки (для всех оценок, включая `again`)
- [x] 3.2 В `StoriesService.complete_story` добавить вызов записи события `story_read`
- [x] 3.3 Убедиться, что запись события не меняет возвращаемые значения и не влияет на XP

## 4. Эндпоинт чтения

- [x] 4.1 Добавить `GET /api/v1/activity/` с зависимостью `get_current_user`, возвращающий события текущего пользователя
- [x] 4.2 Добавить схему ответа (Pydantic) для события журнала
- [x] 4.3 Зарегистрировать роут в роутере `/api/v1`

## 5. Тесты и проверка

- [x] 5.1 Юнит-тесты `ActivityLogService`: запись событий карточки и истории, отсутствие дедупликации, изоляция чтения по `user_id`
- [x] 5.2 Интеграционные тесты: повторение карточки и просмотр истории создают записи журнала; сбой записи не ломает действие
- [x] 5.3 Тест эндпоинта `GET /api/v1/activity/`: только события текущего пользователя, 401 без сессии
- [x] 5.4 Тест миграции: `upgrade` создаёт таблицу и индексы, `downgrade` удаляет
- [x] 5.5 Запустить `ruff check --fix . && ruff format .`, `mypy .`, `pytest -x -q` — всё зелёное
