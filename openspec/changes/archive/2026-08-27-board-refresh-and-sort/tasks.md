## 1. Backend: Сортировка карт

- [x] 1.1 Изменить порядок сортировки в `card_repository.py:fetch_all()` с `Card.created_at.desc()` на `Card.due_at.asc()`
- [x] 1.2 Проверить, что существующие тесты проходят (изменение может повлиять на порядок в `test_card_service.py`)

## 2. Frontend: CSS fade-анимация

- [x] 2.1 Добавить CSS transition для `.cards-list` (opacity 0.15s ease)
- [x] 2.2 Добавить CSS класс `.cards-list.fading` с `opacity: 0.3`

## 3. Frontend: Функция formatTimeLeft

- [x] 3.1 Добавить функцию `formatTimeLeft(dueAt)` после `formatDuration()` — вычисляет `due_at - now` в минутах, возвращает `"через " + formatDuration(minutes)` или `"готово"` если `due_at <= now`

## 4. Frontend: Обновление бейджа в buildCardItem

- [x] 4.1 Изменить логику расчёта бейджа в `buildCardItem()` — приоритеты: Новая → Просрочена → готово → На обучении → через <время>
- [x] 4.2 Заменить показ `interval_minutes` на `formatTimeLeft(card.due_at)` для.normal badge

## 5. Frontend: Editing guard

- [x] 5.1 Добавить переменную `var editingCardId = null;` рядом с `currentDeckId`
- [x] 5.2 Устанавливать `editingCardId = card.id` при клике на ✎ в `buildCardItem()`
- [x] 5.3 Сбрасывать `editingCardId = null` в обработчиках Save и Cancel

## 6. Frontend: Таймер автообновления

- [x] 6.1 Добавить переменную `var deckRefreshTimer = null;`
- [x] 6.2 Добавить функцию `startDeckRefreshTimer()` — `setInterval(loadDeckCards, 30000)` с проверкой conditions (deckView visible, decksModule hidden, editingCardId === null)
- [x] 6.3 Добавить функцию `stopDeckRefreshTimer()` — `clearInterval`
- [x] 6.4 Вызывать `startDeckRefreshTimer()` в `switchTab('deck')` и `stopDeckRefreshTimer()` в `switchTab('chat')`
- [x] 6.5 Останавливать таймер при进入 practice (`deckPracticeBtn` click handler) и возобновлять при exit

## 7. Frontend: Fade в loadDeckCards

- [x] 7.1 Обернуть `loadDeckCards()` — добавить guard `if (editingCardId !== null) return;`
- [x] 7.2 Добавить `list.classList.add('fading')` перед fetch и `list.classList.remove('fading')` после перерисовки (в then и catch)
