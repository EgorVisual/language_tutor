## 1. Бэкенд — общий эндпоинт `from-selection`

- [x] 1.1 Добавить схему `CreateCardFromSelectionRequest` (`front`, `sentence`, `deck_id`) в `app/api/v1/scheme/cards.py`
- [x] 1.2 Добавить метод `CardService.create_card_from_selection` (resolve деки → 404, перевод с `deck.language` на язык поддержки → 502, `create_card` → 409)
- [x] 1.3 Добавить маршрут `POST /api/v1/cards/from-selection` в `app/api/v1/routes/cards.py` с маппингом ошибок 404/409/502
- [x] 1.4 Покрыть `create_card_from_selection` и маршрут тестами (успех, с примером, дубликат, дека не найдена, перевод не удался)

## 2. Бэкенд — привязка деки к диалогу

- [x] 2.1 В `ConversationService.create_conversation` при переданном `deck_id` подставлять язык диалога из `deck.language`
- [x] 2.2 Обновить/добавить тесты создания диалога с декой (язык из деки, 404 при чужой/несуществующей деке)

## 3. Бэкенд — удаление story-специфичного сохранения

- [x] 3.1 Удалить `POST /api/v1/stories/{story_id}/save-card`, `SaveCardRequest`, `StoryService.save_card` и неиспользуемые исключения
- [x] 3.2 Обновить тесты историй, ссылающиеся на `save-card`

## 4. Фронтенд — обобщение логики выделения

- [x] 4.1 Переименовать `#story-frag-panel` в общий `#frag-panel` и вынести разметку/стили из story-блока
- [x] 4.2 Параметризовать `getSelectionInfo`/`showFragPanel`/`hideFragPanel`/`handleSelection` контейнером, селектором предложения-примера и контекстом `{ deckId, language }`
- [x] 4.3 Обобщить обработчики «Перевести» (`/translate/`) и «В деку» (`/cards/from-selection`) под контекст поверхности
- [x] 4.4 Добавить маркер «не выделяется» для полей перевода и транскрипции и проверять его в `getSelectionInfo`

## 5. Фронтенд — модалка создания диалога

- [x] 5.1 Заменить селектор языка на селектор деки в модалке `#profile-modal`
- [x] 5.2 Обновить `createConversation()`: отправлять `deck_id`, не отправлять `language`
- [x] 5.3 Обновить `loadConversation()`: читать и хранить `deck_id` диалога

## 6. Фронтенд — подключение выделения к поверхностям

- [x] 6.1 Подключить выделение к сообщениям чата (только раскрытый текст)
- [x] 6.2 Подключить выделение к списку карточек деки (`front`/`back`/`example`)
- [x] 6.3 Подключить выделение к практике (`front`/`back`/`example` после раскрытия ответа)
- [x] 6.4 Переключить истории с `save-card` на `from-selection` (`deck_id = story.deck_id`)

## 7. Локализация

- [x] 7.1 Добавить ключи `selection.*` во все 7 пакетов `app/ai_language_tutor/languages/<code>/ui.json`
- [x] 7.2 Удалить story-специфичные ключи выделения и переключить историю на `selection.*`
- [x] 7.3 Проверить паритет ключей UI (тест + pre-commit `ui-parity`)

## 8. Качество

- [x] 8.1 `ruff check --fix . && ruff format .`, `mypy .`, `pytest -x -q` — всё зелёное
