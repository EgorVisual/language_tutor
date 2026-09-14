# Design: add-card-difficulty

## Context

См. proposal.md — Why. Текущее состояние, на которое опирается дизайн:

- **Данные**: `Card` (`app/ai_language_tutor/domain/models/card.py`) — `front`, `back`, `example`, `transcription`, SR-поля, без поля сложности. Схема БД управляется только через Alembic (`app/migrations/`, сейчас одна baseline-миграция).
- **Карты**: `CardService` → `CardRepository` → `CardMapper.card_to_dict`. Контракты: `api/v1/scheme/cards.py` (`CreateCardRequest`, `ReviewCardRequest` — один класс используется и для POST, и для PUT), `api/v1/routes/cards.py`.
- **Колоды**: `DeckService.list_decks()` → `DeckRepository.fetch_with_stats()` возвращает `(deck, card_count, due_count)` → `DeckMapper.to_dict(deck, card_count, due_count)`. Контракт `DeckDTO` в `services/decks/schemes/deck_schemes.py`.
- **UI** (один `app/templates/index.html`): заголовок колоды `deck-detail-header` (кнопки `deck-rename/delete/import/import-txt/practice`), рендер карточки в `buildCardItem(card, editing)`, тренировка в `showNextCard()`, прогресс-бар импорта `import-progress` — готовый паттерн для индикации.
- **LLM**: уже есть OpenRouter-клиент (`core/openrouter.py`, SDK OpenAI), модель по умолчанию — `SETTINGS.OPENROUTER.DEFAULT_MODEL`, используется ChatGPT-генератором.
- Слоёность проекта: routes → service → repository → models; сервисы возвращают dict'ы.

## Goals / Non-Goals

**Goals:**
- Поле `difficulty` (1–10, nullable) у карты, прокинутое через все слои (БД → контракты → UI).
- Массовая AI-оценка с минимальными затратами: батчи в LLM, пропуск нераспарсенных, без пере-запросов.
- Сводная статистика сложности в списке колод и в заголовке колоды.
- Отображение сложности: бейдж на карточке в списке и при тренировке.

**Non-Goals:**
- Связь `difficulty` с алгоритмом SM-2 / интервалами повторения.
- Отдельный источник оценки (AI vs manual) — не храним.
- Фоновая очередь заданий (job queue) — оценка синхронная.
- Фильтрация/сортировка карт по сложности в UI.

## Decisions

### D1. Поле `difficulty` — nullable `Integer` 1–10, `NULL` = «нет оценки»

`Card.difficulty = Column(Integer, nullable=True)`. Миграция через Alembic (`alembic revision --autogenerate`).

Rationale: `NULL` как «нет оценки» согласуется с `example`/`transcription` (также nullable). Отдельное значение 0 не используем, чтобы шкала была строго 1–10. Колонку-флаг «кто оценил» не добавляем — она не влияет на наблюдаемое поведение, а `rescore_all` перезаписывает всё (включая ручные правки) по требованию.

### D2. Контракты карт

- `CardMapper.to_dict` → добавляет `difficulty: card.difficulty`.
- `CardDTO` → `difficulty: int | None`.
- `CreateCardRequest` / `UpdateCardRequest` (общий класс в `scheme/cards.py`) → `difficulty: int | None = Field(default=None, ge=1, le=10)`.
- Валидация диапазона 1–10 на уровне Pydantic (`ge/le`); `null` принимается. UI-селектор отправляет `null` для «no score».

### D3. `CardService` — проброс параметра

`create_card(...)` и `update_card(...)` получают необязательный параметр `difficulty: int | None = None` и проставляют его на объекте. `create` в `CardRepository` принимает `difficulty`. Никакой бизнес-логики в сервисе карт не добавляется.

### D4. Сводная статистика колод — расширение `fetch_with_stats`

`DeckRepository.fetch_with_stats(now)` дополнительно возвращает `(deck, card_count, due_count, avg_difficulty, scored_count, unscored_count)`.

Агрегаты считаются SQL/выражениями по `cards` для каждой колоды в том же цикле: `AVG(difficulty)`, `COUNT(difficulty IS NOT NULL)`, `COUNT(difficulty IS NULL)` — переиспользуем существующий паттерн пер-дек-подсчёта. `avg_difficulty = None`, если оценённых карт 0.

`DeckMapper.to_dict(deck, card_count, due_count, avg_difficulty, scored_count, unscored_count)` и `DeckDTO` дополняются.

### D5. Новый модуль AI-скоринга

Новый пакет `app/ai_language_tutor/services/decks/difficulty_scoring/`:

```
difficulty_scoring/
  __init__.py
  service.py        # DifficultyScoringService: оркестрация
  scorer.py         # абстракция DifficultyScorer
  openrouter_scorer.py  # OpenRouterDifficultyScorer: батчи + парсинг
  prompt.py         # промпт (условные constants)
```

**DifficultyScoringService** (зависит от `CardRepository` + `DifficultyScorer`):
1. Загружает карты колоды: при `rescore_all=false` — только `difficulty IS NULL`, при `true` — все.
2. `total=0` → ранний выход без вызова LLM.
3. Разбивает на батчи, для каждого батча вызывает скорер.
4. Для каждого успешно распарсенного результата сохраняет `difficulty` (метод `CardRepository.update_difficulty(card_id, value)`).
5. Собирает `{scored, failed, total, rescore_all}`.

**OpenRouterDifficultyScorer**:
- Использует существующий `openrouter_client` и `SETTINGS.OPENROUTER.DEFAULT_MODEL`.
- `BATCH_SIZE = 50` (константа).
- Промпт: инструкция оценить сложность для изучающего английский (носитель русского), шкала 1–10, вернуть строго JSON-массив `[{"word": "...", "score": N}]`; в запрос включаются `front` и `back` каждой карты.
- Парсинг: извлекаем JSON-массив из ответа (обрезка до первого `[` и последнего `]` — толерантно к markdown-обёртке); сопоставляем по полю `word` (fallback — по индексу); `score` приводится к `int` и нормализуется в `max(1, min(10, x))`.
- Карта, чья оценка не распознана/не распарсена, — просто пропускается и считается в `failed`.
- Никаких ретраев (экономия).

**DI**: новый провайдер `get_difficulty_scoring_service` в `core/dependecies/decks.py`.

### D6. Эндпоинт

`POST /api/v1/decks/{deck_id}/score-complexity`, тело `ScoreComplexityRequest {rescore_all: bool = False, limit: int | None = Field(default=None, ge=1, le=1000)}`.

В `routes/decks.py`. Валидация: колода не найдена → 404. Ответ — `ScoreComplexityResponse {scored, failed, total, rescore_all}`. `limit` ограничивает число оцениваемых карт только при `rescore_all=false` (игнорируется при переоценке).

### D7. UI

- **Кнопка оценки**: одна кнопка в `deck-detail-header` рядом с импортами, id `deck-difficulty-btn` (иконка «⚡»). Повторный клик во время обработки игнорируется (кнопка disabled).
- **Выбор количества**: по нажатию кнопки раскрывается панель `difficulty-panel` с ползунком выбора числа оцениваемых карт (максимум — число неоценённых, но не более 1000); запуск с `rescore_all=false` и выбранным `limit`.
- **Переоценка**: когда неоценённых карт нет, кнопка запускает режим `rescore_all=true` после `confirm()`.
- **Прогресс**: переиспользуем контейнер `import-progress` (обобщаем тексты) либо добавляем аналогичный индикатор.
- **Бейдж сложности**: функция `difficultyBadge(difficulty)` → цветной чип `N/10` по шкале:
  - 1–2 зелёный, 3–4 голубой, 5–6 жёлтый, 7–8 оранжевый, 9–10 красный.
  - В `buildCardItem` — в строке фронта рядом с транскрипцией/бейджем статуса.
  - В `showNextCard` — в панели тренировки рядом с `front`.
- **Формы**: селектор сложности (option «no score» → `null`, 1–10 с подписями «trivial…nearly impossible») в форме добавления (`add-card-form`) и в `buildCardItem(card, true)`.
- **Сводка колоды**: строка под заголовком (`deck-detail-header`) вида «N карт · M к тренировке · сложность X.X (оценено A из N)»; данные берутся из загруженного `decks[]` (т.к. `GET /decks/` уже отдаёт агрегаты). Обновляется в `renderDeckDetail`/`loadDeckCards`.

## Risks / Trade-offs

- **[Нестабильный JSON от бесплатной модели]** → толерантный парсинг (foldback по марк-дауну, сопоставление по `word`), пропуск нераспарсенных без ретраев; пользователь может пере-запустить оценку.
- **[Долгая синхронная оценка больших колод]** → батчи 50 и пропуск уже оценённых; индикатор прогресса + disabled-кнопка; граница «не беспокоить» — сотни карт, для тысяч при желании позже можно добавить фоновую задачу (вне этого change).
- **[`rescore_all` затирает ручные правки]** → явное `confirm()` на фронте перед переоценкой; спецификация требует именно перезаписи.
- **[Расхождение агрегатов в `list_decks` при очень большом числе карт]** → агрегаты считаются SQL-выражениями в одном цикле с существующими `COUNT` (паттерн уже применяется), главное — не плодить N+1 запросов; текущий подход это учитывает.

## Migration Plan

1. Правим модель `Card` → `difficulty`.
2. `cd app && alembic revision --autogenerate -m "add card difficulty"` + `alembic upgrade head` (локально вручную, в Docker — `startup.sh` выполняет `upgrade head` автоматически).
3. Откат: `alembic downgrade -1` (удаляет колонку). Данные `difficulty` не сохраняются при откате — необратимая операция, что приемлемо (оценку всегда можно пере-сгенерировать кнопкой).

## Open Questions

- Точные тексты подписей селектора («trivial/easy/basic/...») и label кнопки — косметика, финализируется на фронте без влияния на спецификации.
- Целевой batch size (50) и модель — константы, при необходимости корректируются без изменения поведения.