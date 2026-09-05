## 1. Категория сессии

- [x] 1.1 Добавить клиентскую функцию `cardCategory(card)`, возвращающую `new` / `learning` / `review` по состоянию SM-2 (см. design.md, Decision 1)
- [x] 1.2 В `startReview()` аннотировать каждую карту очереди полем `category = cardCategory(card)` при присвоении `dueQueue` и `sessionCardsAll` (снапшот на момент формирования)
- [x] 1.3 В объект ре-очереди после оценки «Again» в обработчике grade-кнопок добавить `category: current.category`, чтобы переставленная карта не теряла бейдж

## 2. Тумблер превью в настройках

- [x] 2.1 Добавить строку `checkbox` «Show preview of session cards before starting» в `#session-settings-modal` (стиль `.session-setting`)
- [x] 2.2 Добавить поле `previewEnabled` (default `true`) в `loadSessionSettings()` и `saveSessionSettings()`
- [x] 2.3 В `openSessionSettings()` проставлять состояние чекбокса; добавить обработчик `change` для записи в `sessionSettings.previewEnabled`

## 3. Модалка-превью

- [x] 3.1 Добавить разметку `#session-preview-modal` (`modal-overlay` + список + кнопки «Begin practice» / «Cancel») и CSS (скролл списка по высоте, цвета категорий по зонам слайдера)
- [x] 3.2 Реализовать `renderPreviewSession()`: заголовок с названием деки и общим количеством, группы «Новые» → «На обучении» → «Повторение» с цветной точкой, названием, количеством и списком `front`; пустые группы скрывать
- [x] 3.3 Добавить обработчики: «Begin practice» → закрыть модалку и вызвать `showNextCard()`; «Cancel» → закрыть модалку и вернуться на доску (декст-модуль, как кнопка «Back to Decks»)

## 4. Бейдж категории на активной карте

- [x] 4.1 Добавить `<span id="card-category-badge">` на лицевую сторону `.review-card` и CSS-классы `.card-category-badge.new` / `.learning` / `.review` по цветам зон слайдера
- [x] 4.2 В `showNextCard()` устанавливать текст («Новая» / «На обучении» / «Повторение») и класс бейджа по `card.category`; при карте без категории бейдж скрывать

## 5. Поток запуска практики

- [x] 5.1 В `startReview()` при непустой очереди: если `sessionSettings.previewEnabled` — открыть модалку-превью вместо `showNextCard()`; иначе — `showNextCard()` сразу (пустая очередь и так уходит в существующий empty-state)

## 6. Проверка

- [x] 6.1 Ручная проверка в браузере: превью включено (по умолчанию) / выключено, пустая очередь, три категории в превью и на бейдже, «Again»-ре-очередь сохраняет бейдж, «Cancel» возвращает на доску
- [x] 6.2 Проверить, что изменение не задело логику бейджей на доске (доска не изменялась)