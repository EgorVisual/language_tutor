## Why

Сейчас приложение не различает пользователей: диалоги, деки, карточки, истории и история чата хранятся глобально и одинаково доступны любому, кто откроет страницу. Нужен мультипользовательский режим со входом по email и паролю и полной изоляцией данных от пользователя к пользователю.

## What Changes

- Добавить регистрацию, вход и выход по email и паролю. Сессия хранится в HttpOnly-cookie, запись сессии — в таблице `sessions` (TTL 30 дней). Пароль хешируется.
- **BREAKING**: все прикладные эндпоинты (`conversations`, `decks`, `cards`, `stories`, `language_tutor`, `transcriber`) начинают требовать аутентификации. Без валидной сессии — 401.
- **BREAKING**: существующие данные перестают быть общими — добавляется владелец `user_id`.
- Добавить колонку `user_id` к `conversations` и `decks`. Доступ к `cards`, `messages` и `stories` изолируется транзитивно через принадлежащую пользователю деку или диалог.
- Доступ к чужому ресурсу по `id` SHALL возвращать 404 (не раскрывать существование чужих ресурсов).
- Первый зарегистрированный пользователь «забирает» существующие бесхозные данные (claim legacy): строки с `user_id IS NULL` в `conversations` и `decks` присваиваются ему, «осиротевшие» карточки (`deck_id IS NULL`) привязываются к его дефолтной деке.
- Дефолтная дека «General» становится персональной: `get_or_create_default(user_id)`.
- Фронтенд: экран входа/регистрации как оверлей внутри `index.html`, гейт до загрузки данных, очистка состояния при выходе.
- Зависимости: добавить `bcrypt`. Сузить CORS (убрать `allow_origins=["*"]` при `allow_credentials=True`).

## Capabilities

### New Capabilities
- `user-auth`: регистрация, вход, выход, восстановление текущего пользователя, сессия в HttpOnly-cookie, хеширование пароля и срок жизни сессии.
- `data-isolation`: модель владения ресурсами, изоляция данных по пользователю, защита от доступа к чужим ресурсам по `id`, claim legacy-данных первым регистрантом, персональная дефолтная дека.

### Modified Capabilities
- Нет. Access-control-слой вынесен в новую capability `data-isolation`, которая накладывается поверх существующих. Форма и семантика ресурсов не меняются; перечень затронутых требований существующих спеков (`conversations`, `decks`, `cards`, `story-generation`, `story-reading`) с сужением области видимости «все → текущий пользователь» зафиксирован в `design.md`.

## Impact

- **Код**: `core/security.py`, `core/dependecies/auth.py`, `api/v1/routes/auth.py`, `api/v1/scheme/auth.py`; новые модели `User`, `Session` и их репозитории; `services/auth/`; рефактор всех сервисов и репозиториев `conversations`, `decks`, `cards`, `stories` под `user_id`; все роуты получают зависимость `current_user`; `services/cards/service.py::collect_from_exchange` и `routes/language_tutor.py` прокидывают пользователя.
- **API**: новые `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `POST /api/v1/auth/logout`, `GET /api/v1/auth/me`. Все существующие эндпоинты требуют аутентификации.
- **БД**: новые таблицы `users`, `sessions`; новые колонки `conversations.user_id`, `decks.user_id` (nullable, инвариант «NULL только до bootstrap» в коде). Alembic-ревизия.
- **Зависимости**: `bcrypt`; `email-validator` (валидация email через Pydantic `EmailStr`).
- **Фронтенд**: `templates/index.html` — оверлей входа, гейт, очистка состояния.
- **Тесты**: новые фикстуры аутентифицированного клиента и БД; обновление прямых вызовов хендлеров (добавляется `current_user`).
