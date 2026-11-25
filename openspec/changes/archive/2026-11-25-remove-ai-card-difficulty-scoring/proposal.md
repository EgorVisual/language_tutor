**Issue:** #73 (AI-06)

## Why

AI-оценка сложности карточек (поле `difficulty` 1–10, выставляемое через OpenRouter по кнопке «Rate difficulty») даёт бессмысленные, ненадёжные оценки и только сбивает пользователя с толку, а заодно тратит ИИ-бюджет. Полезная механика — «фактическая сложность» (доля ошибок `again`, вычисляемая из статистики повторений) и self-оценки Again/Hard/Good/Easy — от ИИ не зависит и остаётся. Попутно чиним ИИ-перевод карточек, чтобы один вызов покрывал все непереведённые карты, а не только первые N.

## What Changes

- **BREAKING** Удаляется ИИ-скоринг сложности карточек целиком: пакет `difficulty_scoring`, операция `score` эндпоинта `POST /api/v1/decks/{deck_id}/process`, поле `Card.difficulty` (миграция удаляет колонку `cards.difficulty`), бейдж «Сложность (ИИ): N/10», пункт меню «Rate difficulty».
- **BREAKING** Удаляется фильтр практики «Difficulty focus» (`difficulty_focus` в `GET /api/v1/cards/session`) и ручная правка сложности 1–10 в редакторе карты.
- **BREAKING** Из контрактов убирается `difficulty`: список карт, создание/редактирование карты, сводка колоды (`avg_difficulty`/`scored_count`/`unscored_count`), экспорт деки.
- Операция `translate` эндпоинта `/process` сохраняется и дорабатывается: один вызов переводит все карточки без перевода на текущий язык поддержки (снимается ограничение `limit`, из-за которого часть новых карточек оставалась непереведённой).
- Фактическая сложность (бейдж «Сложность: N/M (P%)»), self-оценки SM-2 и генерация историй не меняются.

## Capabilities

### New Capabilities

<!-- нет -->

### Modified Capabilities

- `cards`: удаление поля `difficulty`, бейджа «Сложность (ИИ)», ручной правки сложности и требования «Приоритет сложности при формировании сессии» (`difficulty_focus`).
- `decks`: удаление `avg_difficulty`/`scored_count`/`unscored_count` из сводки колоды, удаление сложности из форм/карточек, добавление требования «Перевод карт деки» (перенос операции `translate` с покрытием всех непереведённых карт).
- `practice-session`: удаление селектора «Настройка сложности практики» и ссылок на `difficulty_focus`.
- `decks/export-import`: удаление поля `difficulty` из экспорта деки.
- `decks/difficulty-scoring`: capability удаляется полностью (все требования).

## Impact

- Бэкенд: `services/decks/difficulty_scoring/*`, `services/decks/processing/service.py`, `core/dependecies/decks.py`, `domain/card/model.py`, `domain/difficulty.py`, `domain/repositories/{card_repository,deck_repository}.py`, `services/cards/*`, `api/v1/routes/{decks,cards}.py`, `api/v1/scheme/{decks,cards}.py`, `domain/card/admin.py`.
- БД: миграция Alembic — удаление колонки `cards.difficulty`.
- Фронтенд: `templates/index.html` (бейдж, панель Process, фильтр Difficulty focus, ручная правка, экспорт, сводка), i18n-ключи `languages/*/ui.json`.
- API: `POST /api/v1/decks/{deck_id}/process` (удаляется `score`), `GET /api/v1/cards/` и `GET /api/v1/cards/session` (убирается `difficulty`/`difficulty_focus`), `GET /api/v1/decks/` (убираются `avg_difficulty`/`scored_count`/`unscored_count`), `POST/PUT /api/v1/cards/` (убирается `difficulty`), `POST /api/v1/decks/{deck_id}/export` (убирается поле `difficulty`).
