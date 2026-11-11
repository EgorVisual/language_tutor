## 1. Backend — общая формула уровня

- [x] 1.1 Вынести вычисление уровня в общую чистую функцию (например, в `app/ai_language_tutor/services/gamification/`) и использовать её и в геймификации, и в статистике, чтобы не допустить расхождения формулы (`floor(sqrt(max(total_xp, 0) / 100)) + 1`).

## 2. Backend — схемы ответа

- [x] 2.1 Добавить Pydantic-схемы в `app/api/v1/scheme/statistics.py`: `StatisticsSummaryResponse` (уровень, XP, серия, заморозки, счётчики чата/карточек/историй) и `ActivityChartResponse` (список `{date, xp}` по дням).

## 3. Backend — агрегации в репозиториях

- [x] 3.1 Добавить метод подсчёта диалогов и сообщений пользователя (диалоги по `Conversation.user_id`; сообщения через `JOIN Conversation` → `Message`).
- [x] 3.2 Добавить агрегат «повторения» карточек пользователя (`SUM(Card.review_count)`), переиспользуя `CardRepository.count_stats` для `total/new/learning/due`.
- [x] 3.3 Добавить подсчёт прочитанных историй (`COUNT(DISTINCT entity_id)` из `activity_events` с `event_type='story_read'`).
- [x] 3.4 Добавить выборку XP по дням из `xp_events` (`SELECT msk_date, SUM(xp_amount) ... GROUP BY msk_date`) по `user_id` и опциональной нижней границе даты.

## 4. Backend — сервис, DI и роутер

- [x] 4.1 Реализовать `StatisticsService.get_summary`: чтение `User` напрямую (без `FOR UPDATE`/`commit`), уровень по общей формуле, счётчики модулей.
- [x] 4.2 Реализовать `StatisticsService.get_activity(period)`: агрегация по дням + zero-fill; пресеты `7d/30d/90d/365d` по последним N московским дням, `all` — от самой ранней записи `xp_events` до текущего дня (`Europe/Moscow`, `today_msk()`).
- [x] 4.3 Добавить DI-фабрику сервиса статистики в `app/core/dependecies/`.
- [x] 4.4 Добавить роутер `app/api/v1/routes/statistics.py` с `GET /api/v1/statistics/` и `GET /api/v1/statistics/activity?period=7d|30d|90d|365d|all` (по умолчанию `7d`), с `Depends(get_current_user)`; зарегистрировать в `app/api/v1/router.py`.

## 5. Backend — тесты

- [x] 5.1 Интеграционный тест сводки: прогресс (уровень/XP/серия/заморозки) и счётчики модулей для текущего пользователя.
- [x] 5.2 Тест графика: пресеты `7d/30d/90d/365d/all`, zero-fill дней без активности, пустое состояние без ошибок.
- [x] 5.3 Тест изоляции: пользователь видит только свою статистику; запрос без сессии возвращает 401.

## 6. Frontend — вкладка «Статистика»

- [x] 6.1 Добавить кнопку вкладки `data-tab="stats"` в `nav.header-tabs` и панель `#stats-view` (аналог `#deck-view`) в `app/templates/index.html`.
- [x] 6.2 Расширить `switchTab` для третьей вкладки и инициировать загрузку статистики при её открытии.
- [x] 6.3 Отрисовать сводку прогресса (уровень/XP/серия/заморозки) и счётчики модулей.
- [x] 6.4 Отрисовать график активности (7 дней по умолчанию) и переключатель пресетов `7d/30d/90d/365d/all` с повторным `fetch('/api/v1/statistics/activity?period=')`.
- [x] 6.5 Реализовать пустое состояние «Пока нет данных» при отсутствии занятий.

## 7. Проверка

- [x] 7.1 Запустить `ruff check --fix . && ruff format .`, `mypy .`, `pytest -x -q` — всё зелёное.
