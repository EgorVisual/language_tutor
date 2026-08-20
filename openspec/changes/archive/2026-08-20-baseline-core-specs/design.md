## Context

Это baseline-изменение, создающее спецификации (source-of-truth) для существующей функциональности. Никаких изменений в коде, API, БД или UI не требуется. specs созданы на основе анализа текущего поведения в кодовой базе (`app/` + `tests/`). См. proposal.md для мотивации.

**Текущее состояние кода:**
- Decks: `domain/models/deck.py`, `domain/repositories/deck_repository.py`, `services/decks/service.py`, `routes/decks.py`
- Conversations: `domain/models/conversation.py`, `domain/repositories/conversation_repository.py`, `services/conversations/service.py`, `routes/conversations.py`
- Cards: `domain/models/card.py`, `domain/repositories/card_repository.py`, `services/cards/service.py`, `routes/cards.py`, `services/cards/utils/scheduler.py`
- Frontend: один HTML-файл `templates/index.html` с двумя вкладками (Chat, Decks)

## Goals / Non-Goals

**Goals:**
- Зафиксировать текущее поведение трёх доменов в виде проверяемых specs.
- Выявить и зафиксировать расхождения между кодом и ожидаемым поведением в секциях "Risks and Open Questions".

**Non-Goals:**
- Любые изменения в реализации (код, API, БД, UI).
- Исправление обнаруженных багов (они зафиксированы в specs, но не реализуются в рамках этого изменения).
- Добавление новых функций.

## Decisions

### 1. Формат specs — baseline (ADDED)
Все требования описаны как `## ADDED Requirements`, так как это новые спецификации для существующего поведения. Никаких `## MODIFIED Requirements` не требуется, поскольку существующих specs нет.

### 2. Язык
Все артефакты написаны на русском языке согласно конфигурации `openspec/config.yaml`:
- Все OpenSpec-артефакты на русском языке.
- Английские имена файлов, пути, capability IDs и т.д. сохранены как есть.

### 3. Границы доменов
Домены разделены по ответственности:
- **Decks** — контейнеры для карт (CRUD колоды, stats, авто-назначение orphan-карт).
- **Conversations** — сессии чата с AI-репетитором (CRUD диалогов, профили, тогглы, история).
- **Cards** — flash-карты (CRUD, SRS SM-2, авто-создание из ответов тьютора).

### 4. Неиспользуемые DTO
В коде существуют DTO-модели (`CardDTO`, `DeckDTO`, `ConversationDTO`) в `services/.../schemes/`, но маршруты используют `dict[str, Any]` и локальные Pydantic-модели. Это зафиксировано в Risks, но не выносится за рамки baseline.

## Risks / Trade-offs

| Risk | Влияние | Mitigation |
|---|---|---|
| Сломанные тесты (битые импорты) | Тесты не запускаются, нельзя автоматически проверить baseline | Зафиксировано в specs/cards/spec.md — риски. Требует отдельного изменения для исправления. |
| DTO-модели не используются | Несоответствие между слоями | Зафиксировано в Risks каждого spec. Требует отдельного изменения для согласования. |
| N+1 запросы в deck stats | Производительность | Зафиксировано в Risks. Требует отдельного изменения для оптимизации. |
| Авто-создание диалога в ensure_conversation | Потенциальная утечка данных | Зафиксировано в Risks. |

## Migration Plan

Н/Д — изменение не требует миграций, поскольку не изменяет код или схему БД.

## Open Questions

Нет открытых вопросов — все выявленные неясности зафиксированы в секциях "Risки и неясности" соответствующих spec-файлов.
