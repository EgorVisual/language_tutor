## Context

Мотивация и перечень изменений — в `proposal.md`. Здесь — технические решения по удалению ИИ-скоринга сложности карточек и по доработке перевода.

Текущее состояние:
- `POST /api/v1/decks/{deck_id}/process` принимает `operations` из `["score", "translate"]`, `overwrite_all`, `limit`; сервис `DeckProcessingService` инжектирует `DifficultyScorer` (пакет `services/decks/difficulty_scoring/*`) и `WordTranslator` (`services/decks/translation/*`).
- `Card.difficulty` (Integer, nullable) — AI-оценка 1–10; от неё зависят: `difficulty_focus` в `GET /cards/session`, бейдж «Сложность (ИИ)», сводка колоды (`avg_difficulty`/`scored_count`/`unscored_count`), экспорт.
- Фактическая сложность `again_percent` вычисляется из `review_count`/`lapses` и от `difficulty` не зависит (`domain/difficulty.py`).

## Goals / Non-Goals

**Goals:**
- Полностью удалить AI-оценку сложности: пакет скорринга, поле `Card.difficulty`, операцию `score`, фильтр `difficulty_focus`, ручную правку сложности, экспорт поля.
- Сохранить и доработать перевод: один вызов `translate` переводит все карточки без перевода.
- Не затронуть фактическую сложность, self-оценки SM-2 и генерацию историй.

**Non-Goals:**
- Не заменять `difficulty` на другой механизм (например, перенос `difficulty_focus` на `again_percent`).
- Не трогать операцию перевода отдельной карты (`POST /cards/{id}/translate`) и перевод фрагментов (`from-selection`).
- Не менять `translations`/мультиязычность и импорт/экспорт (кроме удаления поля `difficulty` из экспорта).

## Decisions

1. **Удалить `difficulty`, а не заменять.** Фактическая сложность уже существует отдельно (`again_percent`) и покрывает потребность «насколько карточка сложна». Альтернатива «перенести `difficulty_focus` на фактическую сложность» отклонена — это расширяет scope и меняет семантику фильтра.

2. **Операция `translate` остаётся в `DeckProcessingService`.** Из сервиса удаляются только `DifficultyScorer`, операция `score` и ветка `_score_cards`; `WordTranslator` и `_translate_cards` сохраняются. `VALID_OPERATIONS` сокращается до `["translate"]`.

3. **Убрать `limit` из `ProcessDeckRequest`.** После удаления `score` параметр `limit` больше не нужен: перевод при `overwrite_all=false` обрабатывает все карточки без перевода (батчами `DEFAULT_BATCH_SIZE = 50`). Альтернатива «оставить `limit` с большим дефолтом» отклонена — требованию нужны «все карты», а не «N карт».

4. **Разделить `domain/difficulty.py`.** Сохраняются `again_percent` (фактическая сложность) и всё, что от неё зависит. Удаляются `classify_difficulty`, `difficulty_rank`, `difficulty_rank_expression`, `again_rank`, `again_rank_expression`, `FOCUS_ANY`, `VALID_FOCUSES` — они использовались только для `difficulty_focus` и сортировки сессии по сложности.

5. **Одна миграция Alembic** — `drop column cards.difficulty`. Плюс удаление `difficulty` из admin-панели (`domain/card/admin.py`), мапперов и схем.

## Risks / Trade-offs

- [Безвозвратная потеря данных `difficulty`] → Приемлемо: оценки признаны бесполезными; до применения ревизия имеет корректный `downgrade` (восстановление колонки).
- [Изменение порядка карт в сессии] → После удаления `difficulty_focus` очередь формируется как при прежнем `difficulty_focus=any` (New → Learning по `due_at`), то есть поведение по умолчанию не меняется.
- [`llm_json.parse_json_array` используется и переводом, и историями] → Модуль `services/decks/utils/llm_json.py` НЕ удалять.
- [Старые клиенты шлют `difficulty`/`difficulty_focus`] → Фронт и бэк обновляются вместе в одном репо; лишние поля в запросах отбрасываются/игнорируются схемами.

## Migration Plan

1. Добавить ревизию Alembic (например, `remove_card_difficulty`) с `op.drop_column("cards", "difficulty")` и обратным `add_column` в `downgrade`.
2. Перед стартом — `alembic upgrade head` (в `app/`, как описано в AGENTS.md).
3. Деплой приложения и миграции выполняются в рамках существующего пайплайна; откат на предыдущую версию до применения миграции возвращает колонку.

## Open Questions

<!-- нет -->
