## 1. Модель и миграция

- [x] 1.1 Добавить поле `part_of_speech = Column(String, nullable=True)` в `app/ai_language_tutor/domain/models/card.py`
- [x] 1.2 Создать Alembic-ревизию (`alembic revision --autogenerate -m "add part_of_speech to cards"` в `app/`) и убедиться, что `alembic upgrade head` применяет её

## 2. TxtParser: классификация полей

- [x] 2.1 Добавить поле `part_of_speech: str | None = None` в `TxtCard`
- [x] 2.2 Добавить словарь POS и функцию `_is_pos_field(value)` (noun, verb, adjective, adverb, preposition, conjunction, pronoun, interjection, article, determiner, numeral — точное совпадение в нижнем регистре)
- [x] 2.3 Реализовать распознавание примера: сигнал `<b>…</b>` на сыром поле ДО `_clean_html`; если не найден — «предложение» (≥4 слов, заглавная первая буква, терминальная пунктуация) с позицией строго ПОСЛЕ описания; результат — ровно один `example`
- [x] 2.4 Собрать `back` из: описания (первое читабельное поле после слова/POS, не пример) + производная форма (одиночное слово в нижнем регистре после примера, отдельной строкой `\n\n`) + остальные неклассифицированные читабельные поля через `\n\n`; исключить из `back` слово, IPA, POS и пример
- [x] 2.5 Реализовать отбрасывание секционных маркеров: поле, точно совпадающее с `Word List \d+` (с учётом краевых пробелов), не попадает в `back` и не классифицируется
- [x] 2.6 Проверить, что `_classify_fields` возвращает `example` и `part_of_speech`, а порядок сигналов соответствует дизайну (POS до описания, example после описания, `<b>`-маркер раньше эвристики «предложения»)

## 3. Сервисы, репозиторий, mapper, API

- [x] 3.1 Прокинуть `part_of_speech` через `create_card` и `update_card` в `app/ai_language_tutor/services/cards/service.py`
- [x] 3.2 Добавить аргумент `part_of_speech` в `CardRepository.create` (`app/ai_language_tutor/domain/repositories/card_repository.py`)
- [x] 3.3 Включить `part_of_speech` в сериализацию `CardMapper.to_dict` (`app/ai_language_tutor/services/cards/mappers/card_mapper.py`)
- [x] 3.4 Добавить `part_of_speech: str | None = Field(default=None, max_length=50)` в `CreateCardRequest` и передать его в POST `/` и PUT `/{card_id}` (`app/api/v1/scheme/cards.py`, `app/api/v1/routes/cards.py`)
- [x] 3.5 В `import_txt` (`app/ai_language_tutor/services/decks/service.py`) передавать `example=txt_card.example` и `part_of_speech=txt_card.part_of_speech` в `create_card`

## 4. Фронтенд (app/templates/index.html)

- [x] 4.1 Добавить бейдж части речи на лицевую сторону практической карты (элемент рядом с бейджами категории/сложности, `hidden` при `null`) и заполнять его в обработчике загрузки карты
- [x] 4.2 Отображать бейдж `part_of_speech` у `front` в списке карт (`buildCardItem`)
- [x] 4.3 Добавить поле `part_of_speech` в форму добавления и в редактор карты (input/text), отправлять его в POST/PUT и учитывать в `nullIfBlank`
- [x] 4.4 Добавить CSS-стили бейджа части речи (общий с остальными бейджами стиль, размер шрифта, отступы)

## 5. Проверка

- [x] 5.1 Прогнать `poetry run ruff check .` и `poetry run mypy app/` — без новых ошибок
- [x] 5.2 Импортировать тестовый файл `cards_file/All Decks.txt` (4 типа заметок): 1000 BEW → front/IPA/POS/back(+derived)/example; 4000 EEW → front/IPA/back/example (POS=null); TOEFL → front/IPA/back(без `Word List`)/example, слитый POS в back; Basic → front/back
- [x] 5.3 Проверить регрессию на «простой» колоде (слово + определение): `part_of_speech=null`, `example=null`, `back` не изменился
- [x] 5.4 Прогнать `openspec validate` для change-артефактов