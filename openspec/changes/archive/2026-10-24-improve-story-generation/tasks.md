## 1. Доменная модель и языковые пакеты

- [x] 1.1 Добавить `StoryLevelSpec` и поле `story_levels: dict[int, StoryLevelSpec]` в `LanguagePack` (`app/ai_language_tutor/languages/base.py`)
- [x] 1.2 Загружать и валидировать `STORY_LEVELS` из `languages/<code>/stories.py` в реестре (`app/ai_language_tutor/languages/registry.py`), с приведением ключей к `int`
- [x] 1.3 Добавить базовый профиль `DEFAULT_STORY_LEVELS` (5 уровней) для fallback в `generation/prompt.py`
- [x] 1.4 Добавить `genre: str | None` и `genre_custom: str | None` в `Story` (`domain/models/story.py`) и в `StoryRepository.create` (`domain/repositories/story_repository.py`)
- [x] 1.5 Создать Alembic-ревизию с `down_revision = "c7e2b4a91d38"`, добавляющую nullable-колонки `stories.genre` и `stories.genre_custom`

## 2. Профили уровней по языкам

- [x] 2.1 Переписать `STORY_HINTS` без фиксации A2–B1 и одного времени, добавить `STORY_LEVELS` для `en`
- [x] 2.2 Добавить `STORY_LEVELS` для `de` (Präteritum/Perfekt → Passiv → Konjunktiv II → Konjunktiv I → Nominalisierung)
- [x] 2.3 Добавить `STORY_LEVELS` для `fr` (passé composé/imparfait → plus-que-parfait → subjonctif → conditionnel passé/gérondif → subjonctif passé/inversion)
- [x] 2.4 Добавить `STORY_LEVELS` для `es` (pretérito/imperfecto → perfecto/pluscuamperfecto → subjuntivo → condicional compuesto/pasiva → perífrasis/estilo indirecto)
- [x] 2.5 Добавить `STORY_LEVELS` для `it` (passato prossimo/imperfetto → trapassato → congiuntivo → periodo ipotetico → passivo/impersonale/nominalizzazione)
- [x] 2.6 Добавить `STORY_LEVELS` для `ru` (виды/глаголы движения → причастия/деепричастия → условное наклонение → сложные союзы/инверсия → парцелляция/номинализация)
- [x] 2.7 Добавить `STORY_LEVELS` для `ja` (です/ます → て/た-форма → ば/たら/と, 受身 → 使役, 敬語 → 複文/省略); длина — в символах и клаузах
- [x] 2.8 Проверить монотонность: каждый уровень сложнее предыдущего, наборы `grammar` не пустые

## 3. Жанры и сборка промпта

- [x] 3.1 Ввести канон `GENRE_IDS`, `RANDOM_GENRES` и `GENRE_PROMPTS` в `generation/variety.py`; `pick_variety()` не должен возвращать `custom`
- [x] 3.2 Добавить `genre` и `genre_custom` в `StoryRequest` (`generation/generator.py`)
- [x] 3.3 Переписать `build_story_prompt`: секция `LEVEL PROFILE` из `pack.story_levels[level]`, общий `QUALITY CONTRACT`, блок жанра (preset/custom в кавычках), случайные `setting`/`tone`
- [x] 3.4 Смягчить требование к целевым словам: минимум один раз, повтор только по сюжетной необходимости, приоритет связности
- [x] 3.5 Убедиться, что JSON-контракт `{title, sentences:[{text, translation}]}` и язык деки/перевода не изменились
- [x] 3.6 Прокинуть `genre`/`genre_custom` из `StoryService.generate` в `StoryRequest` и `StoryRepository.create`, обновить `story_to_dict` и `story_summary_to_dict`

## 4. API

- [x] 4.1 Добавить `genre` (`Literal` по каталогу, optional) и `genre_custom` (≤120, optional) в `GenerateStoryRequest` (`api/v1/scheme/stories.py`)
- [x] 4.2 Добавить валидатор: `genre == "custom"` требует непустой `genre_custom`; лишний `genre_custom` игнорируется
- [x] 4.3 Добавить `genre`/`genre_custom` в `StoryResponse` и `StorySummary`
- [x] 4.4 Обновить `routes/stories.py`: передавать жанр в сервис, сохранить коды 404/422/502

## 5. Фронтенд и локализация

- [x] 5.1 Добавить в story-modal блок выбора жанра (chips из `story.genre.*` + `custom`) и поле своего жанра
- [x] 5.2 Отправлять `genre`/`genre_custom` в `POST /api/v1/stories/`; значение по умолчанию — `genre: null`
- [x] 5.3 Показывать жанр в списке историй и метаданных ридера (preset — локализованно, custom — текст, null — скрыто)
- [x] 5.4 Добавить ключи `story.genre.*` (включая `random` и `custom`) во все 7 `ui.json` с сохранением паритета
- [x] 5.5 Прогнать `python app/scripts/check_ui_parity.py` и тест паритета ключей

## 6. Тесты

- [x] 6.1 Unit: реестр загружает `STORY_LEVELS`, fallback работает при отсутствии профиля
- [x] 6.2 Unit: промпт уровня 5 содержит грамматику/длину уровня 5, уровня 1 — простые требования
- [x] 6.3 Unit: preset и custom жанр попадают в промпт; custom не отменяет формат/уровень
- [x] 6.4 Unit: формулировка целевых слов — «минимум один раз»
- [x] 6.5 Integration: API принимает preset/custom, 422 на неизвестный жанр и пустой custom
- [x] 6.6 Integration: жанр сохраняется и возвращается в списке и по id; история без жанра читается без ошибок
- [x] 6.7 Обновить существующие `tests/integration/test_stories_api.py`, `tests/integration/test_story_service.py`, `tests/unit/test_story_selection.py` под новые поля
- [x] 6.8 Запустить `poetry run ruff check .`, `poetry run mypy app/` и весь набор тестов (проверено; pre-existing ruff/mypy/test-failures вне изменений)
