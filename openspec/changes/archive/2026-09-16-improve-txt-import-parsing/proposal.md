## Why

При импорте TXT-колод Anki с раздельными колонками (например, «1000 Basic English Words»): слово / транскрипция / часть речи / определение / пример / производная форма — текущий парсер сплющивает всю структуру в одно поле `back`. Определение, часть речи и пример оказываются склеены, отдельное поле `example` не заполняется, `verb`/`noun` негде хранить. Это ухудшает и карточку (нет отдельных блоков определения и примера на практике), и качество импорта в целом.

## What Changes

- Переработана классификация полей в `TxtParser`: слово → `front`, транскрипция → `transcription`, часть речи → новое поле `part_of_speech`, определение → `back`, пример → `example`, производная форма → отдельной строкой в `back`.
- Новое необязательное поле `part_of_speech` в модели `Card` (nullable, строка) с Alembic-миграцией.
- Импорт TXT (`import_txt`) и создание/редактирование карточек прокидывают `part_of_speech` и `example` сквозь repository → mapper → API.
- Фронтенд: бейдж части речи на лицевой стороне карты при тренировке и в списке карт; поле в формах создания/редактирования карты.
- Поведение импорта без части речи / без примера не ломается: поля остаются `null`, содержимое попадает в `back` как раньше.

## Capabilities

### New Capabilities

Нет.

### Modified Capabilities

- `txt-import`: изменение динамической классификации полей — вводятся роли `part_of_speech` и `example`, производная форма отделяется в `back`; уточняются сигналы распознавания примера (HTML-маркер `<b>…</b>`, признак предложения).
- `cards`: добавление поля `part_of_speech` в модель и API карточки, отображение части речи на карте при тренировке и в списке.

## Impact

- `app/ai_language_tutor/services/decks/utils/txt_parser.py` — классификация полей, распознавание POS/example/производной формы.
- `app/ai_language_tutor/services/decks/service.py` — `import_txt`: передача `example` и `part_of_speech` в `create_card`.
- `app/ai_language_tutor/domain/models/card.py` — новое поле `part_of_speech`.
- `app/ai_language_tutor/domain/repositories/card_repository.py` — `create`.
- `app/ai_language_tutor/services/cards/service.py` — `create_card` / `update_card`.
- `app/ai_language_tutor/services/cards/mappers/card_mapper.py` — сериализация `part_of_speech`.
- `app/api/v1/scheme/cards.py` — тело `POST`/`PUT` `/api/v1/cards/...`.
- `app/migrations/` — новая Alembic-ревизия (добавление колонки `cards.part_of_speech`).
- `app/templates/index.html` — бейдж части речи и поля форм.
- OpenSpec-спеки `openspec/specs/txt-import/spec.md` и `openspec/specs/cards/spec.md` (delta).