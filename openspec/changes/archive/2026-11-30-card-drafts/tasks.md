## 1. Модель данных и миграция

- [x] 1.1 Добавить колонку `is_draft: bool = false` (nullable=False, server_default=false) в модель `Card` (`app/ai_language_tutor/domain/card/model.py`)
- [x] 1.2 Сгенерировать миграцию `add_card_is_draft` поверх HEAD `9f3c7a2b1d4e` в `app/migrations/versions/`
- [x] 1.3 Прогнать `alembic upgrade head` и убедиться, что существующие карточки получают `is_draft=false`

## 2. Слой доступа к данным

- [x] 2.1 Добавить фильтр `is_draft == False` в `get_due`, `get_due_new`, `get_due_learning`, `get_any`, `count_stats` (`card_repository.py`)
- [x] 2.2 Добавить параметр `drafts_only: bool = False` в `fetch_all`: по умолчанию `is_draft == False`, при `true` — только черновики
- [x] 2.3 Добавить `is_draft` в маппер представления (`card_mapper.to_dict`) и `CardDTO`

## 3. Сервисы

- [x] 3.1 В `CardService.create_card` учитывать `is_draft` из команды создания
- [x] 3.2 В `CardService.create_card_from_selection` создавать карточку с `is_draft=true`
- [x] 3.3 Добавить метод продвижения `promote_card` (`is_draft=false`) в `CardService`
- [x] 3.4 Пробросить `drafts_only` в `CardService.list_cards`
- [x] 3.5 В `ExerciseSessionService.build_session` выбирать только готовые карточки (без черновиков)

## 4. API

- [x] 4.1 Добавить `is_draft: bool = False` в `CreateCardRequest` (`app/api/v1/scheme/cards.py`)
- [x] 4.2 Добавить query-параметр `drafts_only: bool = False` в `GET /cards/` (`routes/cards.py`)
- [x] 4.3 Добавить эндпоинт `POST /cards/{card_id}/promote` с 404 при отсутствии карточки
- [x] 4.4 Проверить, что `POST /cards/from-selection` создаёт черновик

## 5. Фронтенд

- [x] 5.1 Добавить кнопку «Сохранить как черновик» в форму добавления карты (`add-card-form`) с отправкой `is_draft=true`
- [x] 5.2 Добавить тогл «Показать черновики» в шапке списка карточек с перезапросом `drafts_only=true` (только черновики)
- [x] 5.3 Отображать бейдж «черновик» и действие «Добавить в колоду» для черновиков в `buildCardItem`
- [x] 5.4 Подключить действие «Добавить в колоду» к `POST /cards/{id}/promote`

## 6. Тесты и проверка

- [x] 6.1 Покрыть тестами создание черновика вручную и из выделения (`is_draft=true`)
- [x] 6.2 Покрыть тестами исключение черновиков из `build_session`, `get_due`, `count_stats`, упражнений, историй и массового перевода
- [x] 6.3 Покрыть тестами `promote` (успех + 404) и фильтр `drafts_only`
- [x] 6.4 Прогнать `ruff check --fix . && ruff format .`, `mypy .`, `pytest -x -q`
