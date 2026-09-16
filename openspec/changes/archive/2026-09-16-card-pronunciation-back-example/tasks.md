## 1. Разметка панели тренировки (HTML)

- [x] 1.1 Заменить единственный `card-back` на два блока: `card-back` (back) и `card-example` (example), каждый со вложенным `span` для текста и кнопкой "♪" (`speak-front-btn`), оба с `hidden` по умолчанию; старый текстовый контент `cardBackEl.textContent` удалить
- [x] 1.2 Добавить CSS для вложенности `span` и кнопки "♪" внутри каждого блока (flex-row, align-items: center, gap), убедиться что `speak-front-btn` сохраняет существующий вид

## 2. Логика отображения карты (JS)

- [x] 2.1 В `showNextCard()` (строка 3915): заполнять `cardBackText.textContent = card.back`, `cardExampleText.textContent = card.example`; показывать/скрывать блок `card-example` в зависимости от наличия `card.example`; скрывать оба блока при загрузке новой карты
- [x] 2.2 В обработчике раскрытия `cardRevealBtn` (строка 3953): добавить снятие `hidden` с `cardBackEl` и `cardExampleEl` (если пример есть)

## 3. Озвучивание back и example (JS)

- [x] 3.1 Добавить обработчик клика на `cardSpeakBackBtn`: вызов `toggleSpeech(card.back, cardSpeakBackBtn)` с проверкой наличия карты в очереди
- [x] 3.2 Добавить обработчик клика на `cardSpeakExampleBtn`: вызов `toggleSpeech(card.example, cardSpeakExampleBtn)` с проверкой наличия карты в очереди

## 4. Переочередование и восстановление (JS)

- [x] 4.1 В блоке переочередования "again" (строка 3989) убедиться, что объект переносит `back` и `example`; подтвердить, что `showNextCard()` корректно заполнит раздельные блоки
- [ ] 4.2 Ручная проверка: протестировать сессию с картами, у которых `example = null` и с заполненным `example`; убедиться что ♪ кнопка работает для каждого блока; убедиться что автовоспроизведения нет