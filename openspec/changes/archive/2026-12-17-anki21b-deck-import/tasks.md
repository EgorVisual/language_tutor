## 1. Зависимость

- [x] 1.1 Добавить `zstandard` в `[tool.poetry.dependencies]` (`pyproject.toml`) и обновить `poetry.lock` (`poetry lock`)

## 2. Определение формата и распаковка

- [x] 2.1 В `APKGParser.parse()` (`apkg_parser.py:31-121`) определить наличие `collection.anki21b` в `namelist()` и, при его наличии, направить поток на чтение `anki21b` вместо `collection.anki2` (D1)
- [x] 2.2 Реализовать декомпрессию zstd через `zstandard` с лимитом распакованного размера (`max_output_size`) (D3)

## 3. Чтение нормализованной схемы

- [x] 3.1 Подключить `sqlite3` к распакованному `collection.anki21b` и прочитать `notes` (колонки `id`, `flds`), не трогая `tags` (collation `unicase`) и protobuf-колонки `config` (D4)
- [x] 3.2 Переиспользовать существующий позиционный маппинг `_parse_note_fields`/`_try_*_mapping` для `flds` из `anki21b` (D4)
- [x] 3.3 Сформировать `ApkgImportResult` с `total_notes`, равным числу заметок `anki21b`, и `cards` из успешно отмапленных заметок

## 4. Заглушка и информация

- [x] 4.1 Сохранить логику распознавания заглушки (`apkg_parser.py:71-82`) только для пути `collection.anki2`; при наличии `anki21b` этот блок не выполняется (D5)
- [x] 4.2 Обновить `get_apkg_info` (`apkg_parser.py:203-219`) для отражения наличия `collection.anki21b` (D6)

## 5. Тесты

- [x] 5.1 Юнит-тест: синтетический `collection.anki21b` (sqlite3 + zstandard) импортируется, число карточек = числу заметок (AC-01)
- [x] 5.2 Юнит-тест: `.apkg` с `collection.anki21b` и `anki2`-заглушкой не вызывает ошибку «requires Anki update» (AC-03)
- [x] 5.3 Регрессионный тест: `.apkg` только с `collection.anki2` импортируется с прежним поведением (AC-02)
- [x] 5.4 Тест `get_apkg_info` на корректное отражение `collection.anki21b`

## 6. Проверка

- [x] 6.1 Ручная проверка на фикстуре `cards_file/4000 Essential English Words.apkg`: `total_notes` = 3873 (заметки читаются из `anki21b`), ошибки «requires Anki update» нет; карточки формируются из успешно отмапленных заметок (AC-01)
- [x] 6.2 Линтеры, типы и тесты зелёные: `ruff check --fix . && ruff format .`, `mypy .`, `pytest -x -q`
