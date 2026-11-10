**Issue:** #45 (INF-02)

## Why

Почти все хендлеры объявлены как `async def`, но внутри event loop исполняются синхронные блокирующие вызовы: sync-клиент `OpenAI` для OpenRouter и Groq, sync SQLAlchemy и pydub-декодирование аудио. При одновременной работе (чат + транскрибация + генерация историй) один медленный внешний вызов блокирует обработку всех остальных запросов, и приложение теряет отзывчивость под конкурентной нагрузкой.

## What Changes

- Замена синхронного клиента `OpenAI` на `AsyncOpenAI` для OpenRouter (`app/core/openrouter.py`) и Groq (`app/core/groq.py`).
- Вынос блокирующих вызовов (sync БД, pydub-декодирование) из event loop через threadpool.
- Сохранение SSE-стриминга ответа тьютора в чате.
- Сохранение форматов ответов и HTTP-статусов существующих эндпоинтов.

## Capabilities

### New Capabilities

- `async-api`: неблокирующая обработка внешних и блокирующих вызовов — асинхронные LLM/STT-клиенты, offload синхронных операций из event loop, сохранение SSE-стриминга.

### Modified Capabilities

<!-- Изменений существующих capability на уровне требований нет: поведение бизнес-эндпоинтов (форматы ответов, статусы, контракт чата) не меняется. -->

## Impact

- **Клиенты**: `app/core/openrouter.py`, `app/core/groq.py` — переход на `AsyncOpenAI`.
- **LLM-сервисы**: `app/ai_language_tutor/chat_generator/openrouter_chat_generator/openrouter_chat_generator.py`, `app/ai_language_tutor/services/decks/translation/openrouter_translator.py`, `app/ai_language_tutor/services/decks/difficulty_scoring/openrouter_scorer.py`, `app/ai_language_tutor/services/stories/generation/openrouter_generator.py` — вызовы становятся асинхронными (`await`).
- **Транскрибация**: `app/ai_language_tutor/transcriber/groq_transcriber.py` — pydub-декодирование через threadpool; `app/api/v1/routes/transcriber.py` — async-вызов.
- **Чат**: `app/api/v1/routes/language_tutor.py` — async SSE-генератор, offload sync-вызовов БД/сервисов.
- **БД**: sync SQLAlchemy остаётся (полный переход на async SQLAlchemy — отдельная стори INF-03), вызовы репозиториев/сервисов offload-ятся в threadpool.
- **Зависимости**: новые зависимости не требуются (`AsyncOpenAI` — тот же пакет `openai`; threadpool-обёртка доступна через `starlette`/`anyio`).
