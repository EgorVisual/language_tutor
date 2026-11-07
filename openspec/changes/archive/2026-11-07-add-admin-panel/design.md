## Context

Стек полностью синхронный: SQLAlchemy 2.0 (`create_engine`, `Session`), FastAPI 0.116.1 (starlette 0.47.3), все хендлеры — `def`, не `async def`. Аутентификация — HttpOnly-cookie `session_id` + таблица `sessions` (в БД хранится SHA-256 хеш токена), зависимость `get_current_user` (паттерн B). Мотивация — см. proposal.md.

Ограничение, задающее подход: `sqladmin` свежих версий (0.26+) требует `starlette>=0.50`, что конфликтует с `FastAPI 0.116.1` (`starlette<0.48`). Апгрейд FastAPI ради админки не оправдан.

## Goals / Non-Goals

**Goals:**
- Готовая админ-панель CRUD над всеми ORM-моделями без ручного доступа к БД.
- Роль администратора с безопасным бутстрапом через ENV.
- Нулевое влияние на прикладные эндпоинты `/api/v1/*` и их изоляцию.

**Non-Goals:**
- Не трогаем FastAPI/starlette и async-перевод приложения.
- Не строим самописный админ-UI и не добавляем админ-CRUD в `/api/v1/*`.
- Не вводим градации ролей (moderator и т.п.) — только булев `is_admin`.
- Не управляем языковыми пакетами (это код, не БД).

## Decisions

### D1: sqladmin==0.24.0, без апгрейда FastAPI

`sqladmin 0.24.0` — последняя версия с непиннуемым `starlette`, ставится рядом со starlette 0.47.3. CRUD-функционал для наших целей полный.

Альтернатива: апгрейд FastAPI → 0.122+ и `sqladmin 0.32.0`. Отвергнута: регресс-риск на весь прод ради админки.

### D2: Синхронная сессия `SessionLocal`

`sqladmin` сам определяет sync/async по `session_maker`/`engine`. Передаём существующий `SessionLocal` из `core/database.py` в `Admin(session_maker=SessionLocal)`. Никаких `asyncpg`/`create_async_engine`.

### D3: Бутстрап админа через `ADMIN_EMAILS` (always-admin)

`ADMIN_EMAILS` — comma-separated список email (без регистра, trim). Промоут `is_admin=true`:
- в `AuthService.register` — при создании пользователя;
- в `AuthService.login` — при каждом входе (идемпотентно).

Семантика «always-admin» само-восстанавливается против lockout: даже сняв роль с ENV-почты, следующий логин её вернёт. Пустой список — автоматическое назначение не выполняется.

### D4: Поле `is_admin` и миграция

`users.is_admin` — `Boolean, nullable=False, default=False`, добавляется одной Alembic-ревизией (`alembic revision --autogenerate`). Значение по умолчанию для существующих строк — `false` (server_default `false`, затем убирается при желании).

### D5: Доступ к `/admin` через `AdminAuth`

Собственный `AuthenticationBackend` у `sqladmin`:

- `is_authenticated(request)` — читает `SETTINGS.SESSION_COOKIE_NAME`, резолвит пользователя через `AuthService.get_current_user`, возвращает `user is not None and user.is_admin`.
- Логин/логаут админки делегируются прикладным эндпоинтам (cookie общая): неавторизованный → форма входа админки/редирект на `/`, где работает обычный оверлей.

Не вводим отдельную cookie или сессию для админки — одна сессия, один источник правды.

### D6: Безопасность пароля и JSON-колонок в ModelView

- `UserAdmin`: `password_hash` исключён из списка и формы; для создания/смены пароля — отдельное поле, хешируемое в `on_model_change` (bcrypt `hash_password`). Открытый пароль никогда не сохраняется.
- JSON-колонки (`Card.translations`, `Story.sentences`, `Story.target_words`) исключены из форм (`form_columns`) либо показаны read-only — WTForms не дружит с JSONB.
- `SessionAdmin`: `token_hash` исключён из списка.

### D7: Монтирование и маршрут

`Admin(app, session_maker=SessionLocal, authentication_backend=AdminAuth, base_url="/admin")` в `main.py`. Регистрируются ModelView для `User`, `Session`, `Deck`, `Card`, `Conversation`, `Message`, `Story`, `StoryPreset`.

### D8: Админка на уровне app и кнопка в интерфейсе

Админ-панель монтируется на верхнем уровне приложения на `/admin` — соседом `/` (SPA) и `/api/v1`. Фронт ходит относительными путями (`/api/v1/...`), nginx проксирует `/` → app, поэтому `/admin` доступен без дополнительного префикса; `root_path="/rest"` на фактическую маршрутизацию не влияет.

В Settings Modal (секция Account) добавляется кнопка «Админ-панель», ведущая на `/admin`. Кнопка отображается только когда `currentUser.is_admin === true` (значение приходит из `GET /api/v1/auth/me`). Для обычного пользователя кнопка скрыта.

### D9: Тестовое покрытие CRUD всех сущностей

CRUD админ-панели проверяется тестами через `TestClient` с сессионной cookie администратора против эндпоинтов SQLAdmin (`/admin/<model>/list|new|edit|delete`). Для каждой модели (`User`, `Session`, `Deck`, `Card`, `Conversation`, `Message`, `Story`, `StoryPreset`) проверяются создание, изменение и удаление записи. Неавторизованный доступ (`/admin`) и доступ обычного пользователя проверяются отдельно (401/403). Видимость кнопки — фронтенд-поведение, проверяется ревью разметки и значением `is_admin` в `/me` (JS-тест-фреймворка в проекте нет).

## Risks / Trade-offs

- **[Старая версия sqladmin]** 0.24.0 не получает новые фиксы → Mitigation: фиксируем 0.24.0; апгрейд — отдельной задачей вместе с апгрейдом FastAPI.
- **[Lockout при пустом `ADMIN_EMAILS`]** если список пуст и ни одного админа нет, войти в панель некому → Mitigation: документируем в `.env_example`, что `ADMIN_EMAILS` — обязателен для первого запуска.
- **[Утечка чувствительных данных]** `password_hash`/`token_hash` в списках → Mitigation: исключение колонок в ModelView (D6).
- **[JSONB-формы]** редактирование JSON через форму ломает данные → Mitigation: исключение из форм (D6).
- **[`root_path="/rest"` и nginx]** публичный путь `/admin` зависит от реальной проксировки → Mitigation: решено — админка на верхнем уровне `/admin` (D8); nginx проксирует `/` → app без strip.
- **[Каскадное удаление]** удаление юзера из админки может осиротить/удалить связанные данные → Mitigation: FK с `ondelete` уже есть на `decks.user_id`/`story_presets.user_id`; проверить `conversations`/`sessions` в spike, при необходимости уточнить поведение.

## Migration Plan

1. `poetry add "sqladmin==0.24.0"` (локально и в `poetry.lock`).
2. `alembic revision --autogenerate -m "add user is_admin"` + `alembic upgrade head`.
3. Добавить `ADMIN_EMAILS` в `app/core/config.py`, docker-compose env, `.env_example`, `app/.env`.
4. Задеплоить; первый админ = email из `ADMIN_EMAILS`.

Откат: удаление колонки через downgrade миграции и снятие `sqladmin` из зависимостей; прикладной код не затрагивается.

## Open Questions

<!-- пусто: вопрос о публичном пути `/admin` решён в D8 (админка на верхнем уровне app) -->

