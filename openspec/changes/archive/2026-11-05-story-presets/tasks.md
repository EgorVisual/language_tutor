## 1. Модель данных и миграция

- [x] 1.1 Создать модель `StoryPreset` в `app/ai_language_tutor/domain/models/story_preset.py`: поля `id`, `name`, `prompt`, `language`, `is_system`, `user_id` (nullable FK на `users`), `created_at`, `updated_at`
- [x] 1.2 Экспортировать `StoryPreset` в `app/ai_language_tutor/domain/models/__init__.py`
- [x] 1.3 Добавить в модель `Story` (`app/ai_language_tutor/domain/models/story.py`) поле `preset_id` (nullable FK → `story_presets.id`, `ondelete="SET NULL"`)
- [x] 1.4 Сгенерировать миграцию `alembic revision --autogenerate -m "add story presets"` в `app/` (таблица `story_presets`, колонка `stories.preset_id`, индексы по `language` и `user_id`)
- [x] 1.5 Дополнить миграцию data-вставкой системных пресетов для зарегистрированных языков (`is_system=true`, `user_id=null`)

## 2. Репозиторий и сервис пресетов

- [x] 2.1 Создать `StoryPresetRepository` в `app/ai_language_tutor/domain/repositories/story_preset_repository.py`: список по `language` с фильтром «системные + свои», `get`, `create`, `update`, `delete`
- [x] 2.2 Экспортировать репозиторий в `app/ai_language_tutor/domain/repositories/__init__.py`
- [x] 2.3 Создать сервис пресетов `app/ai_language_tutor/services/stories/presets/service.py`: валидация непустых `name`/`prompt`, языка из реестра, доступ только к своим, запрет мутации системных (403)
- [x] 2.4 Создать DTO пресетов в `app/ai_language_tutor/services/stories/presets/schemes/` (create/update/response)

## 3. API пресетов

- [x] 3.1 Создать Pydantic-схемы `app/api/v1/scheme/story_presets.py` (create, update, response с `is_system`/`user_id`)
- [x] 3.2 Создать роутер `app/api/v1/routes/story_presets.py`: `GET /api/v1/story-presets/?language=`, `POST`, `PATCH /{id}`, `DELETE /{id}`
- [x] 3.3 Создать DI-зависимость `app/core/dependecies/story_presets.py` и зарегистрировать роутер в `app/api/v1/router.py`

## 4. Интеграция пресета в генерацию историй

- [x] 4.1 Добавить опциональный `preset_id` в схему запроса и в ответ генерации в `app/api/v1/scheme/stories.py`
- [x] 4.2 В `app/api/v1/routes/stories.py`: валидация `preset_id` (404 — не найден/чужой, 422 — язык пресета не совпадает с языком деки), передача в сервис
- [x] 4.3 В сборке промпта (`app/ai_language_tutor/services/stories/generation/prompt.py` и `service.py`): включить инструкцию пресета отдельным блоком «грамматический фокус», не отменяя базовые требования
- [x] 4.4 Сохранять `preset_id` в истории при сохранении

## 5. Frontend: подмодуль историй доски

- [x] 5.1 В `app/templates/index.html` добавить переключаемый подмодуль историй внутри `#deck-view` (список историй выбранной колоды, отсортированный по убыванию даты)
- [x] 5.2 Переключение: пункт меню «Story» открывает подмодуль историй вместо модального окна; переключение между списком карт, практикой и историями без смены колоды
- [x] 5.3 Открытие истории из подмодуля в существующий ридер (переиспользовать `loadStoryList`/`openStoryById`)

## 6. Frontend: управление пресетами и выбор в генерации

- [x] 6.1 UI списка пресетов: системные — только просмотр (без кнопок edit/delete), собственные — с edit/delete
- [x] 6.2 Форма создания и редактирования пресета (название + текст промпта); удаление с подтверждением
- [x] 6.3 Выпадающий список доступных пресетов (по языку деки) в форме генерации истории, передача `preset_id` в запрос

## 7. Тесты

- [x] 7.1 Unit-тесты сервиса пресетов: валидация, доступ только к своим, запрет мутации системных
- [x] 7.2 Integration-тесты API пресетов `tests/integration/test_story_presets_api.py` (CRUD, 403 для системных, 404 для чужих, 422 для невалидных)
- [x] 7.3 Integration-тесты генерации с пресетом: `preset_id` в запросе, 404/422, сохранение `preset_id`, обнуление ссылки при удалении пресета
- [x] 7.4 Актуализировать существующие тесты историй (`tests/unit/test_story_prompt.py`, `tests/integration/test_stories_api.py`, `test_story_service.py`), чтобы оставались зелёными

## 8. Проверка качества

- [x] 8.1 Запустить `ruff check --fix . && ruff format .`
- [x] 8.2 Запустить `mypy .`
- [x] 8.3 Запустить `pytest -x -q`
