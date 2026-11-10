## Context

Мотивация — в `proposal.md`. Ключевые ограничения и текущее состояние:

- Sync-клиенты создаются на уровне модуля: `app/core/openrouter.py:5-8` и `app/core/groq.py:5-8` — оба `OpenAI(...)` (sync).
- Все точки вызова LLM синхронны: `chat_generator/openrouter_chat_generator.py:15-21`, `services/decks/translation/openrouter_translator.py:27`, `services/decks/difficulty_scoring/openrouter_scorer.py:34`, `services/stories/generation/openrouter_generator.py:34`, транскрайбер `groq_transcriber.py:19-23`.
- Транскрайбер блокирует на pydub: `AudioSegment.from_file` (`groq_transcriber.py:12`) и `.export` (`:15`), затем sync-вызов Groq (`:19`).
- Sync БД: `app/core/database.py:8-10` — `create_engine` + `SessionLocal`; репозитории сами открывают `Session(engine)` и вызываются из `async def` хендлеров (напр. `language_tutor.py:70,76,112-119`). `get_db` объявлен, но не используется.
- SSE: `stream_chat` — синхронный генератор (`language_tutor.py:31-53`), итерирует sync-стрим OpenAI и делает post-processing; обёрнут в `StreamingResponse` (`:88-105`).
- Готовых offload-обёрток в проекте нет (`run_in_threadpool`/`to_thread`/`ThreadPoolExecutor` — 0 совпадений). Доступны: `anyio 4.10.0` (транзитивно через FastAPI), `starlette 0.47.3` (`starlette.concurrency.run_in_threadpool`), `openai 1.102.0` (`AsyncOpenAI` — тот же пакет).
- Спека-контракт: `openspec/specs/async-api/spec.md` (новый capability).

## Goals / Non-Goals

**Goals:**

- Заменить sync `OpenAI` на `AsyncOpenAI` для OpenRouter и Groq.
- Обеспечить offload блокирующих sync-вызовов (БД, pydub) из event loop.
- Сохранить SSE-стриминг чата и контракт эндпоинтов (форматы/статусы).
- Получить зелёные линтеры, mypy и тесты.

**Non-Goals:**

- Полный переход на async SQLAlchemy (INF-03).
- Изменение бизнес-логики, схемы БД, форматов ответов и HTTP-статусов.
- Введение новых внешних зависимостей.
- Offload блокирующих вызовов за пределами минимально-рискового объёма (роуты `stories.py`, `cards.py`, `decks.py` — тот же класс проблемы, но выносятся только там, где это минимально необходимо для AC).

## Decisions

### D1. `AsyncOpenAI` для обоих клиентов

`app/core/openrouter.py` и `app/core/groq.py` создают `AsyncOpenAI(...)` вместо `OpenAI(...)`; вызовы становятся `await client.chat.completions.create(...)` / `await client.audio.transcriptions.create(...)`.

- **Альтернатива**: оставить sync-клиент и оборачивать каждый вызов в offload — отклонена: стори прямо требует «заменить sync OpenAI на AsyncOpenAI», и это устраняет блокировку в корне для сетевых вызовов, а не прячет её за threadpool.

Следствие: провайдеры `OpenRouterChatGenerator.generate_dialogue`, `OpenRouterTranslator.translate_batch`, `OpenRouterScorer.score_batch`, `OpenRouterGenerator.generate` и `GroqTranscriber.transcribe` становятся `async def`. Их вызывающие хендлеры/сервисы `await`-ят результат. `AILanguageTutor.generate_answer` (`ai_language_tutor.py:14-18`) также становится `async`.

### D2. Offload через `anyio.to_thread.run_sync`

Блокирующие sync-вызовы оборачиваются в `await anyio.to_thread.run_sync(fn, *args)` (или `await anyio.to_thread.run_sync(partial(...))` для аргументов).

- **Альтернатива**: `starlette.concurrency.run_in_threadpool` — функционально эквивалентна, но `anyio` уже является штатной прослойкой асинхронности FastAPI, а `to_thread.run_sync` — явный и тестируемый API. Выбор не влияет на спека-контракт.
- **Примечание**: `anyio` присутствует как транзитивная зависимость; при желании добавить её в прямые зависимости `pyproject.toml` для явности — допустимо, но не обязательно для работы.

### D3. SSE-стриминг — асинхронный генератор

`stream_chat` (`language_tutor.py:31-53`) становится `async def`-генератором: итерация `async for chunk in chat_completion` (async-стрим `AsyncOpenAI` при `stream=True`), `await` для post-processing (сохранение обмена, сбор карточек — через offload по D2). `StreamingResponse` нативно поддерживает async-генераторы.

- Формат событий `data: {...}\n\n` и маркер `data: [DONE]\n\n` сохраняются (см. спека-требование «Сохранение SSE-стриминга чата»).
- **Альтернатива**: держать sync-генератор и оборачивать `StreamingResponse` в sync-итератор — отклонена, т.к. противоречит переходу на async-клиент и не убирает блокировку.

### D4. pydub-декодирование в threadpool

В `GroqTranscriber.transcribe` (async по D1) операции `AudioSegment.from_file` и `.export` выносятся в отдельную sync-функцию и выполняются через `await anyio.to_thread.run_sync(...)`; сетевой вызов Groq — `await groq_client.audio.transcriptions.create(...)`.

- **Альтернатива**: offload всей `transcribe` целиком — допустимо, но вынесение только CPU-части (pydub) точнее отражает AC-03 и оставляет сеть асинхронной.

### D5. Sync БД — offload на границе хендлеров

Полный переход на async SQLAlchemy — вне этапа 1 (INF-03). Чтобы удовлетворить AC-05 («нет `async def`-хендлера с блокирующим sync-кодом без offload»), блокирующие обращения к сервисам/репозиториям (sync БД) внутри async-хендлеров оборачиваются в `await anyio.to_thread.run_sync(...)` на границе хендлера (`language_tutor.py`, `transcriber.py`).

- **Альтернатива**: offload на уровне репозиториев — отклонена на этапе 1: требует широкой правки слоя доступа к данным и размывает границу с INF-03.
- Объём offload ограничен хендлерами, затронутыми стори (чат и транскрибация); остальные блокирующие роуты остаются как есть до отдельных стори.

### D6. Тестирование

- Юнит-тесты провайдеров с моком async-клиента: проверка, что `create` вызван с ожидаемыми аргументами и возвращает ответ (`AsyncMock` с `chat.completions.create` / `audio.transcriptions.create`).
- Тест SSE-генератора: `async for` по чанкам, проверка формата событий и маркера завершения.
- Интеграционный тест эндпоинтов: существующие API-тесты (TestClient + `dependency_overrides`) должны остаться зелёными — это покрывает AC-02 (неизменность контракта).
- Нагрузочный тест (AC-01) — ручной/скриптовый (например, 10 параллельных запросов к медленному эндпоинту с моком задержки), фиксируется как проверка при реализации.
- `asyncio_mode = "auto"` в `pyproject.toml` уже включён; для async-тестов при необходимости использовать `pytest.mark.asyncio` или `asyncio.run`.

## Risks / Trade-offs

- **Распространение `async def` по цепочке вызовов** (провайдер → сервис → хендлер) → затрагивает больше файлов, чем кажется на первый взгляд; компенсируется тем, что изменения механические и покрываются существующими тестами контракта.
- **Смешивание async-сети и sync-БД** остаётся до INF-03 → отзывчивость сети улучшается, но обращения к БД по-прежнему уходят в threadpool; при росте нагрузки threadpool может стать узким местом — осознанный этап, зафиксирован в Non-Goals.
- **`anyio` как транзитивная зависимость** → риск неявного использования; при желании зафиксировать в `pyproject.toml` прямыми зависимостями.
- **Async-тесты и версия `httpx`** (`0.25.2` без `ASGITransport`) → для чистых async-тестов приложения может не хватить `httpx.ASGITransport` (доступен с 0.27); существующие API-тесты используют `TestClient` и не затрагиваются. При необходимости поднять `httpx` — отдельное решение, не обязательное для этапа 1.
- **Поведение async-стрима OpenAI** (порядок чанков, закрытие) → сохраняем маркер `[DONE]` и тот же media-type, чтобы клиент не заметил разницы.

## Migration Plan

1. Перевести `app/core/openrouter.py` и `app/core/groq.py` на `AsyncOpenAI`.
2. Сделать `async` провайдеров LLM/STT и их вызывающих сервисов/хендлеров; внедрить offload (D2/D4/D5) в затронутых хендлерах.
3. Перевести `stream_chat` на async-генератор (D3).
4. Обновить/добавить тесты (D6), прогнать нагрузочную проверку AC-01.
5. Запустить `ruff check --fix . && ruff format .`, `mypy .`, `pytest -x -q`.

Схема БД не меняется — миграций Alembic не требуется. Откат — revert изменений кода; контракт эндпоинтов не менялся, поэтому обратная совместимость сохраняется автоматически.

## Open Questions

- Нужно ли фиксировать `anyio` в прямых зависимостях `pyproject.toml` — решается при реализации (на работу не влияет).
- Требуется ли поднимать `httpx` до `>=0.27` для async-тестов приложения — определяется при написании тестов.
