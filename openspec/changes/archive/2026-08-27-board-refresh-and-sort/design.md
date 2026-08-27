## Context

Доска карт (Decks tab) currently refreshes only on user actions (tab switch, deck select, CRUD operations). Card statuses and `due_at` timestamps become stale as time passes. The sort order (`created_at DESC`) does not surface cards ready for review.

Key constraints:
- Frontend is a single `index.html` file (vanilla JS, no framework)
- Backend API already returns `due_at` and all necessary fields — no new endpoints needed
- All refresh logic must be frontend-only (30s polling via `fetch`)

## Goals / Non-Goals

**Goals:**
- Sort cards by `due_at ASC` so ready/overdue cards appear first
- Auto-refresh card list every 30s with silent fade animation
- Guard refresh when user is editing a card
- Display time-left until next repetition instead of interval duration

**Non-Goals:**
- No backend changes beyond sort order (1 line in repository)
- No WebSocket/SSE — 30s polling is sufficient
- No visual indicator for refresh (silent by design)
- No refresh during practice mode or on Chat tab

## Decisions

### 1. Сортировка: `due_at ASC` в repository

**Решение**: Изменить `card_repository.py:79` с `Card.created_at.desc()` на `Card.due_at.asc()`.

**Альтернативы**:
- Добавить query parameter `sort` — избыточно, сортировка по due_at唯一语义上有意义
- Сортировка на фронте — ненадёжно при большом количестве карт

**Почему ASC**: просроченные и готовые карты (due_at <= now) оказываются вверху — это то, что нужно пользователю.

### 2. Автообновление: `setInterval` + guard

**Решение**: Глобальный таймер `deckRefreshTimer` с интервалом 30000ms. Вызывает `loadDeckCards()` при выполнении условий:
- `deckView` видим (вкладка Decks)
- `decksModule` не hidden (не в режиме practice)
- `editingCardId === null` (нет активного редактирования)

**Альтернативы**:
- `MutationObserver` — избыточно, таймер проще
- Отдельный endpoint для "has changes" — сложнее без выигрыша

**Управление таймером**:
- `startDeckRefreshTimer()` — при переключении на вкладку Decks
- `stopDeckRefreshTimer()` — при переключении на Chat,进入/выход из practice
- Таймер останавливается при进入 practice и возобновляется при exit

### 3. Editing guard: `editingCardId` state variable

**Решение**: Глобальная переменная `editingCardId = null`. Устанавливается при клике на ✎, сбрасывается при Save/Cancel.

**Альтернатива**: DOM query (проверка наличия `.card-edit-form`) — менее надёжно при параллельных DOM-операциях.

### 4. Fade-анимация: CSS class toggle

**Решение**: CSS transition на `.cards-list` (opacity 0.15s). При обновлении: добавить class `fading` (opacity 0.3), перерисовать список, убрать class `fading`.

**Альтернативы**:
- JS `animate()` — избыточно для простого fade
- Без анимации — merцание заметно при 30s интервале

### 5. Time-left badge: `formatTimeLeft(dueAt)`

**Решение**: Новая функция, вычисляет `due_at - now` в минутах, форматирует через `formatDuration()` с префиксом `"через "`.

**Логика приоритетов бейджа**:
1. `reps === 0 && interval === 0` → "Новая"
2. `due_at <= now && reps > 0` → "Просрочена"
3. `due_at <= now` → "готово"
4. `reps === 0 && interval > 0` → "На обучении"
5. Иначе → `"через " + formatTimeLeft(due_at)`

## Risks / Trade-offs

- **[Мерцание при обновлении]** → Fade-анимация (opacity 0.3→1 за 0.15s) делает переход незаметным
- **[Потеря данных при редактировании]** → Guard `editingCardId` предотвращает обновление во время редактирования
- **[N+1 запрос при refresh]** → `loadDeckCards` делает 1 запрос, `loadDecks` (бейджи на чипах) обновляется отдельно — приемлемо для 30s интервала
- **[Конфликт с ручным обновлением]** → `loadDeckCards` можно вызвать и вручную; fade-анимация одинакова для обоих случаев

## Migration Plan

Изменения применяются立即 без миграции данных:
1. Deploy backend (изменение сортировки)
2. Deploy frontend (timer, badge, fade)
3. Нет обратной совместимости — фронт и бэкенд обновляются вместе
