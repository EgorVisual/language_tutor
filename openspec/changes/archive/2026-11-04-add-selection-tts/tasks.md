## 1. Фронтенд (`app/templates/index.html`)

- [x] 1.1 Добавить кнопку `#frag-speak-btn` в разметку панели `#frag-panel` с классами `frag-btn speak-btn` и атрибутом `data-i18n="selection.read_aloud"` рядом с существующими кнопками `#frag-translate-btn` и `#frag-save-btn`
- [x] 1.2 Получить ссылку на кнопку (`var fragSpeakBtn = document.getElementById('frag-speak-btn');`) в блоке инициализации панели рядом с `fragTranslateBtn`/`fragSaveBtn`
- [x] 1.3 Добавить обработчик `fragSpeakBtn.addEventListener('click', ...)`, вызывающий `toggleSpeech(selectionText, fragSpeakBtn, selectionSurface ? selectionSurface.language() : null)` с ранним выходом при пустом `selectionText` или `selectionSurface`
- [x] 1.4 Убедиться, что повторный клик по кнопке останавливает озвучку (поведение `toggleSpeech`) и что класс `.speaking` корректно снимается при отмене через другие кнопки

## 2. Локализация

- [x] 2.1 Добавить ключ `selection.read_aloud` (значение «Read aloud») во все 7 пакетов `app/ai_language_tutor/languages/*/ui.json` (en, ru, de, fr, es, it, ja)
- [x] 2.2 Запустить `python app/scripts/check_ui_parity.py` и убедиться в отсутствии расхождений ключей между пакетами

## 3. Проверка качества

- [x] 3.1 `ruff check --fix . && ruff format .`
- [x] 3.2 `mypy .`
- [x] 3.3 `pytest -x -q` (включая тест паритета ключей `test_ui_key_parity_between_packs`)
