## Context

Мотивация — см. proposal.md. Реализация опирается на существующую функциональность выделения в историях (`app/templates/index.html`, блок `// --- Story reading ---`, функции `getSelectionInfo`/`showStoryFragPanel`/`hideStoryFragPanel`/`handleStorySelection`) и на уже имеющийся бэкенд: `POST /api/v1/translate/` (`routes/stories.py`), `WordTranslator.translate_batch` (`services/decks/translation/openrouter_translator.py`), `CardService.create_card` (`services/cards/service.py`) и `CardService.collect_from_exchange`.

Ключевое ограничение: диалог уже имеет поле `deck_id`, но фронтенд его не заполняет (`createConversation()` в `index.html` не шлёт `deck_id`), поэтому `collect_from_exchange` всегда падает в дефолтную деку языка. Схема БД менять не нужно — всё необходимое уже в модели.

## Goals / Non-Goals

**Goals:**
- Один общий эндпоинт «переведи + создай карточку» вместо story-специфичного `save-card`.
- Дека — единственный источник целевой деки и языка перевода во всех четырёх поверхностях.
- Переиспользуемая на фронтенде логика выделения и всплывающей панели.

**Non-Goals:**
- Не меняем `POST /api/v1/translate/` — он уже универсален.
- Не трогаем `collect_from_exchange` — он заработает сам после привязки `deck_id`.
- Не добавляем кликабельные чипы `new_words` в чате — слова попадают в деку автоматически.
- Не меняем поведение автоматически созданного диалога (первое сообщение без модалки): у него нет привязки к деке и он использует дефолтный язык/деку.

## Decisions

### 1. Общий эндпоинт `POST /api/v1/cards/from-selection`

Новый маршрут в `routes/cards.py`, схема `CreateCardFromSelectionRequest` в `scheme/cards.py`:

```
{ front: str (1..200), sentence: str | None (<=1000), deck_id: int }
```

Поток: `resolve deck` → 404 при отсутствии/чужой деке → `translate_batch([(front, sentence or "")], source_language=deck.language, target_language=support_language)` → 502 при пустом переводе → `create_card(...)` → 409 при дубликате.

Логика «переведи + создай» переносится из `StoryService.save_card` в новый метод `CardService.create_card_from_selection(...)`: `CardService` уже держит `_translator` и `_deck_repository`, поэтому метод ложится в него естественно, без новых зависимостей.

**Альтернативы:**
- Два запроса с фронта (`translate` + `POST /cards/`) — отклонено: гонка, лишний round-trip, дублирование `deck.language` на клиенте.
- Оставить `save-card` и добавить параллельный эндпоинт — отклонено: дублирование логики, чего мы как раз избегаем.

### 2. Язык всегда из деки

`from-selection` берёт исходный язык из `deck.language` (не из истории/диалога/карточки). Это унифицирует все поверхности и убирает рассинхронизацию.

Для диалога: `ConversationService.create_conversation` уже валидирует деку при переданном `deck_id`; расширяем его так, чтобы при `deck_id` язык диалога подставлялся из `deck.language` (переданный `language` игнорируется/перезаписывается). Схема `CreateConversationRequest` остаётся совместимой: `deck_id` уже есть, поле `language` остаётся, но при наличии `deck_id` не используется.

**Альтернатива:** фронт сам шлёт `language = deck.language` при создании — отклонено: источник истины уезжает на клиент и легко расходится.

### 3. Обобщение фронтенда

- `#story-frag-panel` переименовывается в общий `#frag-panel`; обработчики `mouseup`/`touchend` и `getSelectionInfo` параметризуются контейнером и селектором «предложения-примера» вместо хардкода `#story-reader-body` и `.story-sentence`.
- Вводится контекст выделения `{ deckId, language }`, который заполняется от поверхности: чат — `conversation.deck_id` + `conversation.language`; список карт и практика — `currentDeckId` + `currentDeckLanguage()`.
- «В деку» всегда шлёт `{ front, sentence, deck_id }` в `from-selection`; «Перевести» — `{ text, language }` в `/translate/`.
- Поля, запрещённые к выделению (перевод и транскрипция), помечаются CSS-классом, который проверяется в `getSelectionInfo` (аналог существующей проверки принадлежности контейнеру).
- Селектор языка в модалке создания диалога заменяется селектором деки; `createConversation()` шлёт `deck_id` и больше не шлёт `language`.

### 4. Локализация

Строки действий выделения консолидируются под общим неймспейсом `selection.*` (`translate`, `to_deck`, `add_confirm`, `added`, `already_exists`, `add_failed`, `translation_failed`, `translate_loading`) во всех 7 пакетах `ui.json`. Существующие story-специфичные ключи выделения (`story.translate`, `story.to_deck` и т.п.) удаляются, история переключается на `selection.*`. Паритет ключей между пакетами проверяется тестом и pre-commit-хуком `ui-parity`.

### 5. Удаление story-специфичного сохранения

`POST /api/v1/stories/{story_id}/save-card`, `SaveCardRequest` и `StoryService.save_card` удаляются; фронтенд историй вызывает `from-selection` с `deck_id = story.deck_id`. Исключения `StoryTranslationUnavailableError`/`StoryNotFoundError` удаляются, если после рефакторинга не используются.

## Risks / Trade-offs

- **Рассинхронизация языка истории и деки** → `from-selection` берёт язык из деки, а `Story.language` — снапшот на момент генерации. Для истории, привязанной к деке, они совпадают; язык непустой деки неизменяем, поэтому расхождение маловероятно. → Митigation: язык всегда из деки как каноничный источник.
- **Удаление `save-card` ломает существующие тесты** → обновляем тесты историй в том же изменении; фронтенд — единственный клиент, меняется синхронно.
- **Конфликт выделения и раскрытия** → в чате blur раскрывается кнопкой 👁, в практике — кнопкой Show answer, поэтому тап по тексту не раскрывает и не конфликтует с выделением. Для историй сохраняется существующая логика разграничения на touch.
- **Дубликат при «В деку»** → 409 обрабатывается на фронте сообщением «уже в деке» (как в историях), без создания карточки.

## Migration Plan

- Схема БД не меняется — миграции не нужны.
- `save-card` и `from-selection` сосуществуют в пределах одного изменения (фронт переключается в том же PR), затем `save-card` удаляется.
- Откат: восстановление `save-card` из истории git; данные не затрагиваются.
