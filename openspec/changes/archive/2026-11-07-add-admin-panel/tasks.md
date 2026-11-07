## 1. Модель и миграция

- [x] 1.1 Добавить поле `is_admin` (`Boolean, nullable=False, default=False`) в модель `User` (`app/ai_language_tutor/domain/models/user.py`)
- [x] 1.2 Сгенерировать миграцию Alembic (`alembic revision --autogenerate -m "add user is_admin"` в `app/`), проверить `server_default=false` для существующих строк

## 2. Конфигурация ADMIN_EMAILS

- [x] 2.1 Добавить поле `ADMIN_EMAILS` и property `admin_emails` (split по запятой, trim, lower) в `app/core/config.py`
- [x] 2.2 Пробросить `ADMIN_EMAILS: ${BACKEND_ADMIN_EMAILS}` в env приложения в docker-compose (`infrastructure/docker_composes/*.yml`) и добавить `BACKEND_ADMIN_EMAILS=` в `.env_example`

## 3. Роль администратора и бутстрап

- [x] 3.1 В `AuthService.register` назначать `is_admin=True`, если email входит в `SETTINGS.admin_emails`
- [x] 3.2 В `AuthService.login` устанавливать `is_admin=True`, если email входит в `SETTINGS.admin_emails` (идемпотентно)
- [x] 3.3 Добавить `is_admin` в `UserResponse` (`app/api/v1/scheme/auth.py`) и в ответы `/register`, `/login`, `GET /auth/me` (`app/api/v1/routes/auth.py`)

## 4. Зависимость sqladmin

- [x] 4.1 Добавить `sqladmin==0.24.0` в `pyproject.toml` и обновить `poetry.lock`

## 5. Админ-панель

- [x] 5.1 Создать `AdminAuth(AuthenticationBackend)`: `is_authenticated` читает session-cookie, резолвит пользователя через `AuthService.get_current_user` и возвращает `is_admin`
- [x] 5.2 Создать ModelView'ы: `UserAdmin` (хеширование пароля в `on_model_change`, исключить `password_hash` из списка/формы), исключить `token_hash` у `SessionAdmin`, исключить JSON-колонки (`Card.translations`, `Story.sentences`, `Story.target_words`) из форм; зарегистрировать ModelView для всех моделей
- [x] 5.3 Создать экземпляр `Admin(app, session_maker=SessionLocal, authentication_backend=AdminAuth, base_url="/admin")` и смонтировать на верхнем уровне приложения в `main.py`
- [x] 5.4 Добавить кнопку перехода в админ-панель в Settings Modal (секция Account), ведущую на `/admin`, видимую только при `currentUser.is_admin === true`
- [x] 5.5 Проверить доступность `/admin` на верхнем уровне через nginx-прокси `/` (без `root_path`-префикса)

## 6. Тесты и проверка

- [x] 6.1 Тест: регистрация и вход с email из `ADMIN_EMAILS` дают `is_admin=True`; email не из списка — `False`
- [x] 6.2 Тест: `GET /auth/me` возвращает `is_admin`
- [x] 6.3 Тест: доступ к `/admin` — администратор получает панель, обычный пользователь — 403, гость — перенаправление на вход
- [x] 6.4 Тест: CRUD админ-панели для каждой модели (`User`, `Session`, `Deck`, `Card`, `Conversation`, `Message`, `Story`, `StoryPreset`) — создание, изменение и удаление записи через эндпоинты `/admin/<model>/new|edit|delete` под сессией администратора
- [x] 6.5 Прогнать `ruff check --fix . && ruff format .`, `mypy .`, `pytest -x -q` — всё зелёное
