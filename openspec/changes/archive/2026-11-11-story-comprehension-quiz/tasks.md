## 1. Миграция БД

- [x] 1.1 Создать ревизию Alembic с `down_revision = "fa2e5cd718c2"`: колонки `stories.questions` (JSONB NOT NULL DEFAULT `'[]'`) и `stories.status` (enum/string, NULL), таблица `story_quiz_question_count` с дефолтными строками `small=5`, `medium=10`, `large=15`
- [x] 1.2 Проверить `alembic upgrade head` и `alembic downgrade -1` на локальной БД

## 2. Доменная модель

- [x] 2.1 Добавить в `app/ai_language_tutor/domain/story/model.py` поля `questions` (JSONB) и `status` (enum `new`/`passed`/`learning`, nullable) с дефолтами
- [x] 2.2 Добавить модель `StoryQuizQuestionCount` (key по `size` → N) и репозиторий/сервис чтения количества вопросов по размеру
- [x] 2.3 Зарегистрировать новую модель в `app/ai_language_tutor/domain/admin.py` и добавить `StoryQuizQuestionCountAdmin` в `domain/story/admin.py` (по образцу `XpCoefficientAdmin`)

## 3. Генерация вопросов

- [x] 3.1 Дополнить промпт в `app/ai_language_tutor/services/stories/generation/prompt.py`: секция формирования `questions` (N вопросов, 4 варианта, один верный, на языке истории, строго по содержанию), расширить JSON-контракт
- [x] 3.2 Расширить парсер в `app/ai_language_tutor/services/stories/generation/openrouter_generator.py`: валидация `questions` (ровно N, 4 options, `answer_index` в 0–3) в общем цикле до 3 попыток
- [x] 3.3 Передавать N (из `StoryQuizQuestionCount` по `size`) в генерацию через `StoryService.generate()`

## 4. Логика прохождения и оценки

- [x] 4.1 Реализовать оценку квиза в `app/ai_language_tutor/services/stories/service.py`: `submit_quiz(story_id, user_id, answers)` → подсчёт ошибок, установка `status = passed`/`learning`
- [x] 4.2 Перенести начисление XP из `complete_story()` в обработчик успешного прохождения квиза через `GamificationService` с тем же `dedup_key=story_id` (идемпотентность)
- [x] 4.3 `complete_story()` оставить только для записи активности (`ActivityLogService.record_story_read`), убрав начисление XP

## 5. API

- [x] 5.1 Расширить схемы в `app/api/v1/scheme/stories.py`: поля вопросов в `StoryResponse`/`StorySummary`, схемы запроса `QuizSubmitRequest` и ответа `QuizSubmitResponse`
- [x] 5.2 Добавить эндпоинт `POST /api/v1/stories/{id}/quiz/submit` в `app/api/v1/routes/stories.py` и DI в `app/core/dependecies/stories.py`
- [x] 5.3 Убедиться, что `GET /stories/{id}` возвращает вопросы (без раскрытия `answer_index` клиенту при необходимости — либо возвращать с индексом верного ответа только после оценки)

## 6. Фронтенд

- [x] 6.1 В `app/templates/index.html` добавить экран квиза после чтения: отображение вопросов, выбор варианта, локальное хранение ответов
- [x] 6.2 Перевести закрытие ридера (`closeStoryReader()`) с `POST /stories/{id}/complete` на переход к квизу и отправку `POST /stories/{id}/quiz/submit`
- [x] 6.3 Обработать результат: успех (статус «пройдена» + XP) и провал (сброс ответов, статус «на обучении», повтор)

## 7. Локализация

- [x] 7.1 Добавить ключи `story.*` для квиза в `app/ai_language_tutor/languages/<code>/ui.json` во всех 7 пакетах
- [x] 7.2 Проверить паритет ключей `app/scripts/check_ui_parity.py`

## 8. Тесты

- [x] 8.1 Юнит-тесты парсера генератора (`tests/unit/test_story_prompt.py` или новый файл): валидация вопросов, невалидный ответ → повтор
- [x] 8.2 Юнит-тесты сервиса оценки квиза: успех (≤1 ошибки), провал (≥2 ошибок), сброс, повтор
- [x] 8.3 Интеграционные тесты API (`tests/integration/test_stories_api.py` / новый `test_story_quiz_api.py`): генерация с вопросами, submit, статусы, XP однократно
- [x] 8.4 Тесты идемпотентности XP при повторном прохождении

## 9. Документация

- [x] 9.1 Обновить `docs/architecture.md`: описание квиза, статусов истории, настройки количества вопросов
