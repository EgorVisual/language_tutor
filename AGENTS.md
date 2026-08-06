# AI Language Tutor

Интерактивный AI-репетитор английского языка. Чат, голосовой ввод (распознавание речи), озвучка ответов (TTS), история диалогов. Бесплатные API без VPN.

## Стек

- **Backend**: Python 3.12, FastAPI 0.116, SQLAlchemy 2, Pydantic 2 (v1-классы в `config.py`), psycopg2-binary, pydub
- **Chat LLM**: OpenRouter (`openrouter/free`) через OpenAI SDK (`openai==1.102`)
- **Speech-to-Text**: Groq Whisper (`whisper-large-v3-turbo`) через OpenAI SDK
- **TTS**: нативный Web Speech API браузера (без бэкенда)
- **DB**: PostgreSQL 16
- **Frontend**: один HTML-файл (`app/templates/index.html`), чистый JS + Jinja2, mobile-first
- **Deploy**: Docker + nginx (SSL), только на сервере

## Запуск

### Локально
```
poetry run python main.py   # в app/, после .env в корне
```
Локальный `.env` копируется из `.env_example` (нужны `DB_*`, `OPENROUTER_API_KEY`, `GROQ_API_KEY`).

### Docker (сервер)
```
cd infrastructure/docker_composes && docker compose up --build
```
Внимание: на сервере нужен Docker DNS (`/etc/docker/daemon.json` → `"dns": ["8.8.8.8", "8.8.4.4"]`) — иначе `apt-get update` при сборке падает.
Порты: 80/8443 (nginx → app). Микрофон требует HTTPS (mkcert-сертификаты в `infrastructure/nginx/certs/`).

## Архитектура

```
app/
  main.py                        — FastAPI app, корень "/" → index.html, root_path="/rest"
  core/
    config.py                    — SETTINGS: Settings/DBSettings/OpenRouterSettings/GroqSettings (pydantic v1)
    database.py                  — engine, SessionLocal, Base (postgresql)
    openrouter.py / groq.py      — синглтон-клиенты OpenAI SDK
    dependecies/                 — DI: get_ai_language_tutor, get_transcriber, get_conversation_service
  api/v1/
    router.py                    — собирает роуты под /v1
    routes/
      language_tutor.py          — POST /v1/language_tutor/ — чат (текст/voice-текст)
      transcriber.py             — POST /v1/transcriber/ — аудио → текст (multipart)
      conversations.py           — CRUD диалогов: GET/POST /v1/conversations/, GET/PUT/DELETE /{conv_id}
    scheme/
      tutor_chat.py              — TutorChatRequestPayload, TutorChatResponse, NewWord
  ai_language_tutor/
    ai_language_tutor.py         — оркестратор: вставляет system-промпт, вызывает ChatGenerator
    chat_generator/              — абстракция ChatGenerator + OpenRouterChatGenerator (обёртка OpenAI SDK)
    transcriber/                 — абстракция Transcriber + GroqTranscriber (pydub → wav → Whisper)
    prompts/language_tutor/prompt.py — system-промпт репетитора (единственное место правки поведения)
    response_parser.py           — класс TutorResponseParser: сырой текст → {answer, correction, why, upgrade, new_words}
    conversations/
      models.py                  — ORM: Conversation (uuid-строка), Message (autoinc int)
      repository.py              — ConversationRepository: доступ к БД, возвращает ORM-объекты
      service.py                 — ConversationService: бизнес-логика + сериализация в dict
  templates/index.html           — весь UI
```

Правило слоёв: routes → service → repository → models. Service возвращает dict'ы, repository — ORM.

## Контракт чата

`POST /v1/language_tutor/` body:
```json
{
  "model": "openrouter/free",
  "streaming": false,
  "messages": [{"role": "user", "content": "..."}],
  "conversation_id": null
}
```
Ответ — `TutorChatResponse`:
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

## Соглашения

- Запуск линтеров: `poetry run ruff check .`, `poetry run mypy app/`
- Конфиг: `pyproject.toml` (ruff: line-length 120, mypy: strict_optional и т.д.)
- `--noqa: B008` для `Depends()` в дефолтах FastAPI, `type: ignore` где нужно
- Комментарии в коде не добавлять
- ENV-переменные с префиксом `BACKEND_` для Docker, без префикса для локального `.env`
