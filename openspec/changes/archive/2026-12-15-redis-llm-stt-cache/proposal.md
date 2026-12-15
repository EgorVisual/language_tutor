**Issue:** #83 (AI-08)

## Why

Повторяющиеся обращения к LLM (OpenRouter) и STT (Groq Whisper) оплачиваются заново при каждом вызове, хотя результат при одинаковом входе детерминирован. Единственный существующий кэш — PostgreSQL `llm_response_cache` — покрывает только sentence grading, не имеет TTL и вытеснения. Нужен общий Redis-кэш с TTL и версией промпта, чтобы снизить расход на платные API-вызовы и сократить задержку повторных ответов.

## What Changes

- Добавляется сервис `redis` в docker-compose (dev и build) с healthcheck; `REDIS_URL` в `Settings`, `.env_example` и `infrastructure/environments/.env_example`.
- Добавляется асинхронный клиент Redis в `app/core/` и DI-провайдер (рядом с `core/openrouter.py` / `core/groq.py`).
- Единый LLM-кэш переносится с PostgreSQL `llm_response_cache` на Redis: добавляются TTL и версия промпта, sentence grading переключается на Redis.
- Добавляется кэш переводов по ключу (слово/фраза + source_lang + target_lang + model) для `/v1/translate/`, `translate_card` и пакетной обработки деки.
- Добавляется кэш STT по ключу `sha256(audio) + language + model`.
- Добавляется учёт hit/miss в расходе ИИ (`ai_usage`): попадание в кэш не увеличивает счётчик, промах — обычный вызов и запись.
- Добавляется деградация при недоступности Redis: прямой вызов провайдера без падения.
- Неуспешные ответы (`None`/ошибки провайдера) не кэшируются.

## Capabilities

### New Capabilities

<!-- нет -->

### Modified Capabilities

- `ai-economy`: расширение кэша ответов LLM (перенос на Redis, TTL, версия промпта), добавление кэша переводов и кэша STT, учёт hit/miss в расходе ИИ и деградация при недоступности Redis.

## Impact

- **Код**: `domain/ai_economy/model.py`, `ai_economy_repository.py`, `exercises/sentence_grading/service.py`, `exercises/sentence_grading/openrouter_sentence_grading.py`, `exercises/service.py`, `decks/translation/openrouter_translator.py`, `chat_generator/openrouter_chat_generator.py`, `services/stories/generation/openrouter_generator.py`, `ai_language_tutor/transcriber/groq_transcriber.py`, `core/config.py`, `core/openrouter.py`, `core/groq.py`, DI-провайдеры.
- **Инфраструктура**: `infrastructure/docker_composes/*.yml` (сервис `redis`), `infrastructure/environments/.env_example`, `.env_example`.
- **БД**: таблица `llm_response_cache` выводится из использования (миграция — решение Q-02 в design).
- **Зависимости**: добавляется async Redis-клиент (например, `redis`/`redis.asyncio`) в `pyproject.toml`.
- **API/контракты**: публичные контракты не меняются; поведение провайдеров прозрачно для вызывающего кода (кэш-слой добавляется между сервисом и провайдером).
