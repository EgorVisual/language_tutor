# Архитектура и доменная документация

## Архитектура

```
app/
  main.py                        — FastAPI app, корень "/" → index.html, админка "/admin"
  core/
    config.py                    — SETTINGS: Settings/DBSettings/OpenRouterSettings/GroqSettings (pydantic v1)
    database.py                  — engine, SessionLocal, Base (postgresql)
    openrouter.py / groq.py      — синглтон-клиенты OpenAI SDK
    security.py                  — хеш/проверка пароля (bcrypt), сессионные токены, set/clear cookie
    dependecies/                 — DI: get_ai_language_tutor, get_transcriber, get_conversation_service, get_auth_service, get_current_user
  api/v1/
    router.py                    — собирает роуты под /v1
    routes/
      auth.py                    — POST /v1/auth/register|login|logout, GET /v1/auth/me
      language_tutor.py          — POST /v1/language_tutor/ — чат (текст/voice-текст)
      transcriber.py             — POST /v1/transcriber/ — аудио → текст (multipart, требует авторизации)
      conversations.py           — CRUD диалогов: GET/POST /v1/conversations/, GET/PUT/DELETE /{conv_id}
      languages.py               — публичные GET /v1/languages/, GET /v1/languages/{code}/ui/
      settings.py                — GET/PATCH /v1/settings/ (support_language пользователя)
      decks.py / cards.py / stories.py — деки, карточки, истории (языки колоды/поддержки)
    scheme/
      tutor_chat.py              — TutorChatRequestPayload, TutorChatResponse, NewWord
      languages.py / settings.py / decks.py / cards.py / stories.py
    ai_language_tutor/
    languages/                   — языковые пакеты (см. раздел «Языковые пакеты и локализация»)
    ai_language_tutor.py         — оркестратор: вставляет system-промпт (по профилю), вызывает ChatGenerator
    chat_generator/              — абстракция ChatGenerator + OpenRouterChatGenerator (обёртка OpenAI SDK)
    transcriber/                 — абстракция Transcriber + GroqTranscriber (pydub → wav → Whisper)
    prompts/language_tutor/
      prompt.py                  — ре-экспорт GENERAL_PROMPT (back-compat)
      profiles.py                — PROFILES: general / vocabulary / tenses, каждая = {title, description, prompt}
                                   DEFAULT_PROFILE = "general" (единственное место правки промптов)
    response_parser.py           — класс TutorResponseParser: сырой текст → {answer, correction, why, upgrade, new_words}
    conversations/
      models.py                  — (устарело) текущие ORM-модели — в ai_language_tutor/domain/models/
      repository.py              — (устарело) текущие репозитории — в ai_language_tutor/domain/repositories/
      service.py                 — ConversationService: бизнес-логика + сериализация в dict
  templates/index.html           — весь UI
```

Правило слоёв: routes → service → repository → models. Service возвращает dict'ы, repository — ORM.

## Языковые пакеты и локализация

Поддерживаемые языки: `en`, `de`, `fr`, `es`, `it`, `ja`, `ru`. Дефолт обучения — `en`, дефолт поддержки — `ru`.

- `app/ai_language_tutor/languages/<code>/` — `spec.py` (`SPEC: LanguageSpec`), `tutor.py` (`TUTOR_OVERLAY`, `PROMPT_OVERRIDES`), `grammar.py` (`GRAMMAR_NOTES`), `stories.py` (`STORY_HINTS`), `ui.json`.
- `languages/registry.py` — автодискавери пакетов, `get_language`, `list_languages`, `is_registered`, `language_public_dict`, `language_display_name`, `validate_ui_parity`. Неизвестный код → `None`/404.
- `ui.json` = `{"strings": {...}, "plurals": {...}}`. Плюралы — CLDR-категории (`one/few/many/other`), формат `{n}`. Наборы ключей во всех 7 пакетах обязаны совпадать: тест `test_ui_key_parity_between_packs`, pre-commit-хук `ui-parity` и `python app/scripts/check_ui_parity.py`.
- UI-строки для чата/деков/карточек/историй/настроек фронт берёт из `GET /v1/languages/{code}/ui/`; названия языков — из `GET /v1/languages/` (`name_native` + `flag`).
- `GET/PATCH /v1/settings/` хранит `User.support_language`. От него зависят переводы карточек, объяснения тьютора, профили и локализация UI.
- Язык изучаемого материала: у деки (`Deck.language`) и диалога (`Conversation.language`). Язык диалога неизменяем (422), язык пустой деки менять можно, непустой — 409.
- Промпты собираются с `[[LEARNING]]`/`[[SUPPORT]]` и `BILINGUAL_RULES`; маркеры `**Correction:**`/`**Why:**`/`**Upgrade:**` всегда английские (парсеры на бэке и фронте не меняются).
- TTS/STT используют `tts_tag`/`stt_code` из `SPEC` языка диалога/деки.

## Профили tutor

Преднастроенные промпты, выбираются при создании нового диалога:
- `general` — Conversation practice (естественный разговор, текущий дефолт)
- `vocabulary` — New words (слова + spaced repetition)
- `tenses` — Tenses practice (построение времён)

Профиль выбирается на фронте в модалке при "+ New conversation" → `POST /v1/conversations/` c `{profile, language, deck_id, blur_enabled, pronunciation_enabled}`. Список профилей с локализованными названиями: `GET /v1/conversations/profiles` (язык — `support_language` пользователя).

Каждый диалог хранит: `profile` (ключ промпта), `language` (язык практики, неизменяем), `deck_id` (куда складывать новые слова), `blur_enabled`, `pronunciation_enabled`. Эти настройки применяются при загрузке диалога (тоглы ◐/♫ в шапке). Изменение тоглов → `PATCH /v1/conversations/{conv_id}`. При отправке сообщения промпт берётся из профиля диалога (`language_tutor.py`).

Blur блюрит ТОЛЬКО новые сообщения при включённом режиме; каждое сообщение проявляется индивидуально кнопкой 👁.

## Контракт чата

`POST /v1/language_tutor/` body:
```json
{
  "model": "openrouter/free",
  "streaming": false,
  "messages": [{"role": "user", "content": "..."}],
  "conversation_id": null,
  "language": "en"
}
```

`streaming: true` → ответ `text/event-stream` (SSE): кадры `data: {"content": "<чанк>"}\n\n` (пустые чанки — reasoning-токены, фронт их пропускает), в конце `data: [DONE]`. Обработка в `routes/language_tutor.py:stream_chat(chat_completion, conv_id, user_content, conv_service)` — там же `conv_service.save_exchange(...)` после завершения стрима. `content` — только часть до `\n---`; полный parsed-ответ появляется после `[DONE]` (фронт делает `finish()` → `addMessage(parsed, false)`).

Ответ (не стрим) — `TutorChatResponse`:
```json
{
  "answer": "текст ответа",
  "correction": "исправленная фраза",
  "why": "объяснение правила",
  "upgrade": "более естественный вариант",
  "new_words": [{"word": "word", "meaning": "значение"}]
}
```

Сырой текст модели имеет формат: ответ → `\n---\n` → `**Correction:**` / `**Why:**` / `**Upgrade:**`. Парсится в `response_parser.py`. В истории БД хранится **сырой** текст; при загрузке фронт парсит его клиентским `parseTutorResponse()` (JS-аналог парсера, держать синхронно!).

## Формат ответа репетитора (важно для prompt-парсера)

- Короткий ответ 2–3 предложения, потом блок после `---`
- Correction/Why/Upgrade только для **последнего сообщения пользователя**
- В `Upgrade` слова, которые изменили, оборачиваются в `**bold**`
- Новые слова: `**word** — meaning + example`
- Парсер исключает `**Word:**`-заголовки (у них `:` в конце)

## Данные: переводы, истории, миграция

- `Card.translations` — JSONB/dict `{language_code: translation}`. API отдаёт весь словарь `translations` и плоский `translation` для текущего `support_language`.
- `Story.sentences` — `[{"text": "...", "translation": "..."}]` (раньше — `[{"en": "...", "ru": "..."}]`). Снапшоты `Story.language`/`Story.translation_language` фиксируют языки на момент генерации.
- `Difficulty` остаётся одним числом; при смене `support_language` оценки не пересчитываются — только явный `process` с `overwrite_all=true`.
- Alembic-ревизия `c7e2b4a91d38` (поверх `4b2cf6d78b86`) добавляет языковые поля и конвертирует legacy-данные; логика конвертации — `ai_language_tutor/domain/data_migrations.py` + `tests/unit/test_data_migrations.py`.

## Истории и квиз на понимание

После прочтения AI-истории пользователь проходит квиз: вопросы с 4 вариантами ответа, один верный. Вопросы формируются в том же LLM-запросе, что и текст истории, и сохраняются вместе с ней.

- `Story.questions` — JSONB `[{"question", "options": [4], "answer_index": 0..3}]`. Вопросы неизменны после генерации; `answer_index` не отдаётся клиенту при чтении (`GET /stories/{id}` возвращает только `question` + `options`).
- `Story.status` — `new` (по умолчанию для новых историй) / `passed` / `learning`; для историй, созданных до внедрения квиза, `status = null`, вопросов нет, квиз недоступен.
- Оценка: `POST /stories/{id}/quiz/submit` с `{answers: [{question_index, option_index}]}`. ≤ 1 ошибки → `passed` + XP за размер истории (15/25/40); ≥ 2 ошибок → `learning`, ответы на фронте сбрасываются, повтор без ограничений.
- XP за историю начисляется однократно и только за успешное прохождение квиза (идемпотентность по `dedup_key = story_id` через `XpEvent`). `complete_story` больше не начисляет XP — только пишет активность `story_read` (`ActivityLogService.record_story_read`).
- Количество вопросов настраивается в админке (`StoryQuizQuestionCount`, таблица `story_quiz_question_count`, key по `size` → N). Дефолты: `small = 5`, `medium = 10`, `large = 15`. Настройка влияет только на новые генерации.
- Генерация: промпт (`prompt.py`) требует ровно N вопросов; парсер (`openrouter_generator.py`) валидирует структуру (ровно N, 4 варианта, `answer_index` в 0–3) в общем цикле до 3 попыток; при невалидном ответе история не сохраняется.


## Аутентификация и изоляция данных

Открытый self-signup по email/паролю (bcrypt). Сессия — HttpOnly-cookie `session_id` + серверная таблица `sessions` (хранится хеш токена, TTL 30 дней). Пароли хешируются `bcrypt`, токены — `secrets.token_urlsafe(32)`, в БД только SHA-256.

**Эндпоинты** (`api/v1/routes/auth.py`):
- `POST /api/v1/auth/register` — регистрация, ставит cookie, 409 при занятом email
- `POST /api/v1/auth/login` — вход, 401 при неверных данных
- `POST /api/v1/auth/logout` — удаляет сессию и cookie
- `GET /api/v1/auth/me` — текущий пользователь (401 без валидной сессии)

**Изоляция.** `user_id` хранится на `conversations` и `decks`. Карточки изолируются транзитивно через `deck.user_id`, истории — через `story.user_id`. Все хендлеры (кроме `/auth/*` и `/`) получают `current_user` через зависимость `get_current_user` (`core/dependecies/auth.py`) — паттерн **B** (явный параметр `current_user`), а не middleware. Репозитории и сервисы принимают `user_id` первым аргументом; чужие или несуществующие объекты возвращают `None` → `404`.

**Первый регистрант** забирает legacy-данные: при создании первого пользователя (`user_id IS NULL`) строки `conversations`/`decks` привязываются к нему, осиротевшие карточки (`deck_id IS NULL`) — к его дефолтной деке. Создание пользователя защищено advisory-lock'ом в Postgres (`pg_advisory_xact_lock`); в SQLite-тестах блокировка пропускается по диалекту.

**Фронтенд** (`templates/index.html`): оверлей логина/регистрации (`#auth-overlay`), кнопка выхода (`#logout-btn`). `window.fetch` пропатчен — при `401` на `/api/v1/` (кроме `/api/v1/auth/`) сбрасывается состояние клиента и показывается оверлей. Инициализация приложения начинается с `checkAuth()`.

**ENV**: `CORS_ORIGINS` (comma-separated), `SESSION_COOKIE_NAME` (`session_id`), `SESSION_TTL_DAYS` (30), `COOKIE_SECURE` (bool; локально HTTP → `False`).

**Модели/сервисы**: `domain/models/{user,session}.py`; `domain/repositories/{user_repository,session_repository}.py`; `ai_language_tutor/services/auth/service.py` (`AuthService`).

## Деки и карточки (flashcards)

Система деков для изучения слов и фраз с интервальным повторением.

### Архитектура деков

```
app/api/v1/
  routes/decks.py              — CRUD деков + импорт APKG
  scheme/decks.py              — DeckRequest, ApkgImportResponse
  ai_language_tutor/services/decks/
    service.py                 — DeckService: создание, переименование, удаление, импорт
    models.py                  — ORM: Deck, Card (владелец — `Deck.user_id`; карточки изолируются через деку)
    repository.py              — DeckRepository, CardRepository
    utils/apkg_parser.py       — APKGParser: парсинг Anki файлов → список карточек
    daily_goal/                — DailyGoalService: дневная цель дека по московской дате
  ai_language_tutor/services/cards/
    service.py                 — CardService: управление карточками, spaced repetition
```

### Импорт APKG файлов

Функциональность для импорта карточек из Anki (.apkg файлов).

**API endpoint:**
```
POST /api/v1/decks/{deck_id}/import-apkg
```

**Параметры:**
- `deck_id` (path): ID существующего дека
- `file` (multipart/form-data): APKG файл

**Ответ (ApkgImportResponse):**
```json
{
  "imported": 100,
  "failed": 5,
  "duplicate_skipped": 15,
  "total_attempted": 120,
  "success_rate": 83.3,
  "processing_time_seconds": 12.5,
  "cards_per_second": 9.6,
  "errors": ["Card 45: missing required fields", "..."]
}
```

**Ограничения:**
- Максимальный размер файла: 250MB
- Проверка ZIP структуры
- Проверка SQLite базы Anki

**Маппинг полей:**
- TOEFL формат (15+ полей): поле 0 → front (слово), поле 3 → back (определение), поле 4 → example (пример)
- Базовый формат: первое непустое поле → front, поле с пробелами/точками → back/example

**Фронтенд:**
- Кнопка импорта 📥 в заголовке деки
- Индикатор прогресса с этапами загрузки/импорта/завершения
- Подробный отчёт после завершения
- Обработка ошибок (сетевые, размер файла, формат)

### Дневная цель деков

Виджет в заголовке выбранного дека (`.deck-daily-goal`): отображает цель и прогресс `reviewed / daily_goal` за московский день. Счётчик увеличивается на 1 при первом успешном оценивании (`hard/good/easy`) той же карты в день; `again` не засчитывается. Цель задаётся/меняется в меню дека (`⋮ → 🎯 Daily goal`) и может быть снята (`null`). Прогресс хранится не на колоде, а вычисляется по наличию `cards.daily_goal_counted_on` = текущая московская дата (бесплатный сброс при смене дня).

**API:**
- `GET /api/v1/decks/{deck_id}/daily-goal` → `{deck_id, daily_goal, reviewed, reached, msk_date}`
- `PUT /api/v1/decks/{deck_id}/daily-goal` → задаёт или снимает цель (`daily_goal: int | None`, 1..500). `POST /api/v1/cards/{card_id}/review` дополнительно возвращает `daily_goal` при наличии цели (или `null`-прогресс не возвращается).

**Схема БД:** `decks.daily_goal` (int, nullable), `cards.daily_goal_counted_on` (date, nullable), индекс `(deck_id, daily_goal_counted_on)`. Сброс по московской дате (`Europe/Moscow`) вычисляется в `core/time_utils.py`.

### Spaced Repetition

Система интервального повторения на основе алгоритма SM-2:
- Карточки с разными интервалами повторения
- Оценка recall (от 1 до 5)
- Автоматический расчёт следующего повторения
- Queue из due карточек для практики

### Статусы карточек

Статус карточки — **вычисляемое** значение (в БД не хранится), единая точка определения: `services/cards/utils/card_status.py` (`CardStatus(StrEnum)`, `card_status(card, now)` + зеркальные SQL-предикаты `sql_is_new/sql_is_seen/sql_is_learning/sql_is_waiting`).

- `new` — `repetitions == 0 && interval_minutes == 0`
- `learning` — видели (`repetitions > 0 || interval_minutes > 0`) && `due_at <= now`
- `waiting` — видели && `due_at > now`

`GET /api/v1/cards/` принимает query-параметр `status` (`new|learning|waiting`, комбинируется с `deck_id`; недопустимое значение → 422). `CardDTO` отдаёт `status` (вместо прежнего `learning: bool`). В `GET /api/v1/cards/stats` поле `learning` = все виденные карты.

### Практика (сессия)

`GET /api/v1/cards/session` принимает `deck_id`, `limit`, `new_pct` (0–100, дефолт **20**), `difficulty_focus`. `new_count = limit * new_pct // 100`, остаток — `learning`; добор learning → new. Внутри learning порядок `due_at asc`. Поля `learning_pct`/`review_pct` удалены.

### Контракт карточек

Карточка содержит:
- `front` (слово/фраза)
- `back` (значение/перевод)
- `translations` (`{language_code: translation}`) + плоский `translation` для `support_language`
- `language` — язык деки (у карточки наследуется через `deck_id`)
- `example` (пример использования, опционально)
- `due_at` (следующее повторение)
- `interval` (интервал в днях)
- `ease_factor` (коэффициент лёгкости)

## Деплой и откат

Деплой на сервер идёт через `.github/workflows/cd-develop.yml`: образ приложения собирается и пушится в Docker Hub как `${DOCKER_USERNAME}/${DOCKER_REPO}:${SHORT_SHA}`, затем SSH-шаги копируют `.env` и `infrastructure/` в `~/.deploy/dev` и запускают `docker compose up -d`. После успешного деплоя шаг `Prune Old Images via SSH` оставляет на сервере два последних образа приложения (текущий и предыдущий) и удаляет более старые; очистка не затрагивает `nginx`, `postgres` и прочие образы хоста.

### Откат на предыдущую версию

Предыдущий образ приложения сохраняется на сервере локально, поэтому откат не требует повторной загрузки из Docker registry:

```bash
cd ~/.deploy/dev
docker images "${DOCKER_USERNAME}/${DOCKER_REPO}" --format '{{.Tag}}'   # текущий и предыдущий теги
# подменить DOCKER_TAG на тег предыдущей версии
sed -i 's/^DOCKER_TAG=.*/DOCKER_TAG=<предыдущий_тег>/' .env
cp .env infrastructure/environments/.env
docker compose --env-file infrastructure/environments/.env -f infrastructure/docker_composes/docker-compose.dev.yml up -d
```

Откат глубже чем на один шаг потребует загрузки образа из Docker Hub (теги там сохраняются).
