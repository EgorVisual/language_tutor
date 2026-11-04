## 1. Локализация

- [x] 1.1 Добавить ключ `story.read_aloud` во все языковые пакеты `app/ai_language_tutor/languages/*/ui.json` (en, ru, de, fr, es, it, ja) с корректным переводом
- [x] 1.2 Запустить проверку parity `python app/scripts/check_ui_parity.py` и убедиться, что наборы ключей совпадают

## 2. Фронтенд: разметка и стили

- [x] 2.1 Добавить CSS для `.story-sentence-head` (flex-строка текст + кнопка) в `app/templates/index.html` рядом с блоком `.story-sentence`
- [x] 2.2 В `renderStorySentences()` обернуть `.story-sentence-en` и новую кнопку озвучки в `.story-sentence-head`

## 3. Фронтенд: кнопка озвучки и обработчик

- [x] 3.1 В `renderStorySentences()` создавать кнопку `button.speak-btn` с текстом `♪`, `title` через `t('story.read_aloud')`
- [x] 3.2 Навесить обработчик клика, вызывающий `toggleSpeech(sentence.text, btn, currentStory.language)`

## 4. Проверка

- [x] 4.1 Прогнать линтеры и типы: `ruff check --fix . && ruff format .` и `mypy .`
- [x] 4.2 Запустить тесты `pytest -x -q`
- [ ] 4.3 Вручную проверить: озвучка предложения, остановка повторным кликом, переключение между предложениями, отсутствие раскрытия перевода при озвучке
