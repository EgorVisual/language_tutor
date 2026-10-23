## Why

Сейчас истории получаются лингвистически «плоскими» и плохо масштабируются по уровню: глобальные `LEVEL_SPECS` дают абстрактное описание, а языковые `STORY_HINTS` одновременно требуют уровень A2–B1 и фиксированное время для всех уровней. В результате рост `level` почти не меняет синтаксис, времена и залоги, а жанр нельзя выбрать — он всегда случайный.

## What Changes

- Уровень истории становится операционным и задаётся отдельно для каждого языка: профиль уровня содержит целевой диапазон длины предложений, обязательные грамматические конструкции, характер синтаксиса, лексический диапазон и глубину повествования.
- Языковые `STORY_HINTS` переписываются: убирается привязка к A2–B1 и фиксированному времени, добавляется уровневое нарастание сложности (времена, залоги, придаточные, инверсия, номинализация и т.п. — по языку).
- Добавляется выбор жанра при генерации: набор предустановленных жанров (`everyday_dialogue`, `adventure`, `fantasy`, `sci_fi`, `detective`, `mystery`, `horror`, `romance`, `comedy`, `historical`, `travel`, `slice_of_life`, `fable`, `drama`, `thriller`) плюс `custom` со свободным пользовательским жанром/тематикой. При отсутствии выбора сохраняется случайная вариативность.
- Усиливается осмысленность истории: обязательная мотивация героя, препятствие, выбор с последствием, причинно-следственная связка сцен и явная развязка без морализаторства.
- Требование к целевым словам смягчается: каждое слово используется естественно минимум один раз, повтор допускается только по сюжетной необходимости; связность важнее частотности.
- Жанр сохраняется вместе с историей, возвращается в списке и полной истории и отображается в метаданных ридера.
- **BREAKING** (контракт API): `POST /api/v1/stories/` принимает новые поля `genre` и `genre_custom`; `StoryResponse` и `StorySummary` получают поле `genre`.
- Миграция БД добавляет nullable-колонку `stories.genre`; старые истории остаются без жанра.

## Capabilities

### New Capabilities

<!-- Нет новых capability. -->

### Modified Capabilities

- `story-generation`: меняются параметры генерации (жанр), требования к уровню, осмысленности, целевым словам, набору конструкций и структуре ответа; добавляется жанр в сохраняемую и возвращаемую историю.
- `story-reading`: меняются метаданные истории в режиме чтения — добавляется отображение жанра.

## Impact

- `app/ai_language_tutor/languages/base.py`, `registry.py` — `StoryLevelSpec`, `LanguagePack.story_levels`, загрузка профилей уровней.
- `app/ai_language_tutor/languages/{en,de,fr,es,it,ru,ja}/stories.py` — переписать `STORY_HINTS`, добавить `STORY_LEVELS` (5 уровней на язык).
- `app/ai_language_tutor/services/stories/generation/{generator,prompt,variety}.py` — новые поля запроса, уровневая секция промпта, контракт качества, канон жанров.
- `app/ai_language_tutor/services/stories/service.py`, `mappers/story_mapper.py` — проброс и сериализация жанра.
- `app/ai_language_tutor/domain/models/story.py`, `domain/repositories/story_repository.py`, `app/migrations/versions/` — колонка `genre` и миграция.
- `app/api/v1/scheme/stories.py`, `app/api/v1/routes/stories.py` — валидация и приём `genre`/`genre_custom`.
- `app/templates/index.html` — селектор жанра и поле своего жанра в story-modal, отображение жанра в метаданных.
- `app/ai_language_tutor/languages/*/ui.json` — ключи `story.genre.*` во всех 7 пакетах (паритет ключей обязателен).
- `openspec/specs/story-generation/spec.md`, `openspec/specs/story-reading/spec.md` — дельта-спеки.
- Тесты: `tests/integration/test_stories_api.py`, `tests/integration/test_story_service.py`, новые unit-тесты на сборку промпта и загрузку уровневых профилей.
