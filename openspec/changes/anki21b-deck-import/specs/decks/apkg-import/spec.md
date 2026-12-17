## ADDED Requirements

### Requirement: Импорт колод формата collection.anki21b
Система MUST импортировать карточки из `.apkg`-файлов, содержащих базу `collection.anki21b` (zstd-сжатый SQLite нормализованной схемы Anki 2.1.50+): распаковывать zstd, читать таблицу `notes` (колонки `id`, `flds`) и формировать карточки существующим позиционным маппингом полей (одна карточка на успешно отмапленную заметку).

#### Scenario: Успешный импорт колоды с collection.anki21b
- **WHEN** пользователь импортирует `.apkg`-файл, содержащий `collection.anki21b`
- **THEN** система распаковывает zstd, читает `notes` и импортирует карточки позиционным маппингом полей; `total_notes` равен числу заметок в `anki21b`, а число карточек равно числу успешно отмапленных заметок

#### Scenario: Игнорирование заглушки collection.anki2
- **WHEN** `.apkg`-файл содержит `collection.anki21b` и рядом `collection.anki2`-заглушку («Please update to the latest Anki version…»)
- **THEN** система использует `collection.anki21b` и не выдаёт ошибку «requires Anki update»

### Requirement: Обратная совместимость импорта collection.anki2
Система MUST сохранять прежнее поведение импорта для `.apkg`-файлов, содержащих только `collection.anki2`.

#### Scenario: Импорт колоды только с collection.anki2
- **WHEN** пользователь импортирует `.apkg`-файл, содержащий только `collection.anki2`
- **THEN** система парсит `collection.anki2` и импортирует карточки с прежним поведением
