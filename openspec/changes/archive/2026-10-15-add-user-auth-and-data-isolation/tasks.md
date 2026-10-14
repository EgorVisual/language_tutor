## 1. Зависимости и конфигурация

- [x] 1.1 Добавить `bcrypt` и `email-validator` в `pyproject.toml` и обновить lock-файл
- [x] 1.2 Добавить настройки аутентификации в `core/config.py`: срок жизни сессии, флаг `Secure` (от `DEBUG`), список разрешённых CORS origin'ов
- [x] 1.3 Обновить `.env_example` новыми переменными окружения (origin'ы, срок сессии)

## 2. Схема БД и модели

- [x] 2.1 Создать ORM-модель `User` (`users`: `id` uuid PK, `email` unique, `password_hash`, `created_at`, `is_active`)
- [x] 2.2 Создать ORM-модель `Session` (`sessions`: `token_hash` PK, `user_id` FK, `created_at`, `expires_at`, `user_agent`)
- [x] 2.3 Добавить `user_id` (nullable, indexed) в модели `Conversation` и `Deck`
- [x] 2.4 Создать Alembic-ревизию: таблицы `users`, `sessions` и колонки `user_id` в `conversations`/`decks`; проверить downgrade

## 3. Безопасность (`core/security.py`)

- [x] 3.1 Реализовать хеширование и проверку пароля через `bcrypt`
- [x] 3.2 Реализовать генерацию непрозрачного токена сессии и хеширование токена для хранения
- [x] 3.3 Реализовать хелперы установки и очистки сессионной cookie с атрибутами `HttpOnly`, `SameSite=Lax`, `Path=/`, условным `Secure`

## 4. Аутентификация: репозитории, сервис, claim legacy

- [x] 4.1 Реализовать `UserRepository` (`create`, `get_by_email`, `get_by_id`)
- [x] 4.2 Реализовать `SessionRepository` (`create`, `get_valid_by_token`, `delete_by_token`)
- [x] 4.3 Реализовать `AuthService.register`: создание пользователя, открытие сессии, установка cookie, вызов claim
- [x] 4.4 Реализовать `AuthService.login` и `AuthService.logout`
- [x] 4.5 Реализовать `AuthService.get_current_user` по cookie-токену (проверка срока жизни)
- [x] 4.6 Реализовать атомарное присвоение legacy-данных первым регистрантом (`conversations`/`decks` с `user_id IS NULL`, осиротевшие карточки → дефолтная дека)

## 5. Зависимость и роуты аутентификации

- [x] 5.1 Реализовать зависимость `get_current_user` в `core/dependecies/auth.py` (401 при отсутствии/недействительности сессии)
- [x] 5.2 Создать схемы запросов/ответов в `api/v1/scheme/auth.py` (валидация email и длины пароля)
- [x] 5.3 Реализовать `api/v1/routes/auth.py`: `register`, `login`, `logout`, `me`
- [x] 5.4 Подключить auth-router в `api/v1/router.py` отдельно от защищённых роутов

## 6. Изоляция данных: репозитории и сервисы

- [x] 6.1 Перевести `ConversationRepository` и `ConversationService` на `user_id` (создание, список, доступ по `id`, обновление, удаление)
- [x] 6.2 Перевести `DeckRepository` и `DeckService` на `user_id`; сделать `get_or_create_default(user_id)`
- [x] 6.3 Перевести `CardRepository` и `CardService` на транзитивную проверку владельца через деку; обновить `collect_from_exchange(user_id, ...)`
- [x] 6.4 Перевести `StoryRepository` и `StoryService` на транзитивную проверку владельца через деку
- [x] 6.5 Обеспечить инвариант: выборка по `id` всегда с условием владельца, чужой/несуществующий ресурс → 404

## 7. Роуты: добавить `current_user`

- [x] 7.1 `routes/conversations.py` — `current_user` во всех хендлерах
- [x] 7.2 `routes/decks.py` — `current_user` во всех хендлерах (включая `process`, `import-apkg`, `import-txt`)
- [x] 7.3 `routes/cards.py` — `current_user` во всех хендлерах
- [x] 7.4 `routes/stories.py` — `current_user` во всех хендлерах
- [x] 7.5 `routes/language_tutor.py` — `current_user` в `ensure_conversation`/`save_exchange`/`collect_from_exchange`, включая SSE-ветку
- [x] 7.6 `routes/transcriber.py` — требовать аутентификацию

## 8. Инфраструктура приложения

- [x] 8.1 Сузить CORS: убрать `allow_origins=["*"]` при `allow_credentials=True`, использовать origin'ы из конфига
- [x] 8.2 Убедиться, что раздача `/` и `/api/v1/auth/*` не требует сессии, а прочие роуты — требует

## 9. Фронтенд (`templates/index.html`)

- [x] 9.1 Добавить оверлей входа/регистрации
- [x] 9.2 Добавить гейт: `GET /api/v1/auth/me` при загрузке; при 401 показать оверлей и не грузить данные
- [x] 9.3 Централизовать обработку 401 (возврат к оверлею) и добавить выход из системы
- [x] 9.4 При выходе очищать глобальное клиентское состояние (диалоги, деки, карточки, истории, активные id)

## 10. Тесты

- [x] 10.1 Добавить фикстуры БД и аутентифицированного клиента в `tests/conftest.py`
- [x] 10.2 Обновить прямые вызовы хендлеров в `tests/integration/test_*_api` (добавить `current_user`)
- [x] 10.3 Написать тесты `auth`: успех регистрации/входа/выхода, дубликат email, неверный пароль, `/me` без сессии
- [x] 10.4 Написать интеграционные тесты изоляции: списки только своих ресурсов; чужой ресурс по `id` → 404 (conversations, decks, cards, stories)
- [x] 10.5 Написать тест claim legacy: первый регистрант получает данные, второй — нет

## 11. Проверки и документация

- [x] 11.1 Запустить `poetry run ruff check .` и `poetry run mypy app/`, устранить замечания
- [x] 11.2 Запустить `pytest`, убедиться в зелёном прогоне
- [x] 11.3 Обновить `AGENTS.md`: пользователи, auth, изоляция данных, новые эндпоинты
