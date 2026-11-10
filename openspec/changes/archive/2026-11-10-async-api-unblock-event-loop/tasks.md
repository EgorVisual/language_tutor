## 1. Async-клиенты

- [x] 1.1 Заменить `OpenAI` на `AsyncOpenAI` в `app/core/openrouter.py`
- [x] 1.2 Заменить `OpenAI` на `AsyncOpenAI` в `app/core/groq.py`
- [x] 1.3 Добавить тест создания async-клиентов (тип `AsyncOpenAI`, корректные `api_key`/`base_url`)

## 2. LLM-провайдеры и сервисы

- [x] 2.1 Сделать `async` метод `OpenRouterChatGenerator.generate_dialogue` и перевести вызов `chat.completions.create` на `await` (`app/ai_language_tutor/chat_generator/openrouter_chat_generator/openrouter_chat_generator.py`)
- [x] 2.2 Сделать `async` метод `OpenRouterTranslator.translate_batch` (`app/ai_language_tutor/services/decks/translation/openrouter_translator.py`)
- [x] 2.3 Сделать `async` метод `OpenRouterScorer.score_batch` (`app/ai_language_tutor/services/decks/difficulty_scoring/openrouter_scorer.py`)
- [x] 2.4 Сделать `async` метод `OpenRouterGenerator.generate` (`app/ai_language_tutor/services/stories/generation/openrouter_generator.py`)
- [x] 2.5 Сделать `async` метод `AILanguageTutor.generate_answer` и пробросить `await` (`app/ai_language_tutor/ai_language_tutor.py`)
- [x] 2.6 Обновить вызывающие хендлеры/сервисы для `await` новых async-методов

## 3. Транскрибация (STT + pydub offload)

- [x] 3.1 Сделать `async` метод `GroqTranscriber.transcribe` (`app/ai_language_tutor/transcriber/groq_transcriber.py`)
- [x] 3.2 Вынести pydub-декодирование (`AudioSegment.from_file` + `.export`) в sync-функцию и выполнять через `await anyio.to_thread.run_sync(...)`
- [x] 3.3 Перевести сетевой вызов Groq на `await groq_client.audio.transcriptions.create(...)`
- [x] 3.4 Обновить роут `transcriber.py` на `await transcriber.transcribe(...)`

## 4. Чат и SSE-стриминг

- [x] 4.1 Перевести `stream_chat` на `async def`-генератор с `async for` по async-стриму OpenAI (`app/api/v1/routes/language_tutor.py`)
- [x] 4.2 Сохранить формат событий `data: {...}\n\n` и маркер `data: [DONE]\n\n`
- [x] 4.3 Обернуть блокирующие sync-вызовы сервисов/БД в хендлере чата (`conv_service`, `card_service`) через `await anyio.to_thread.run_sync(...)`
- [x] 4.4 Обновить нестриминговый путь чата на `await language_tutor.generate_answer(...)`

## 5. Тесты

- [x] 5.1 Юнит-тест `OpenRouterChatGenerator` с моком async-клиента (проверка аргументов и возврата)
- [x] 5.2 Юнит-тест `GroqTranscriber`: pydub-декодирование вызывается в threadpool, Groq-вызов через `await`
- [x] 5.3 Тест SSE-генератора `stream_chat`: чанки и маркер завершения
- [x] 5.4 Проверить существующие API-тесты (контракт эндпоинтов не изменился)
- [x] 5.5 Нагрузочная проверка AC-01 (10 параллельных запросов к медленному эндпоинту не блокируют друг друга)

## 6. Качество и проверка

- [x] 6.1 `ruff check --fix . && ruff format .`
- [x] 6.2 `mypy .`
- [x] 6.3 `pytest -x -q`
- [x] 6.4 Проверить AC-03 (pydub вне event loop), AC-04 (SSE работает), AC-05 (нет блокирующего sync-кода в `async def` без offload)
