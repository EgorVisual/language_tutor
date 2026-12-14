# Design: Подробный фидбек с разбором ошибок в упражнении «Составь предложение» (sentence-composition-detailed-feedback)

## Context

- Тип `sentence_composition` уже реализован (`ExerciseType.SENTENCE_COMPOSITION`): задание даёт целевое слово (`front`), пользователь пишет предложение, LLM оценивает и возвращает `{"verdict": "correct|partial|incorrect", "hint": "..."}`.
- Сервис оценки: `app/ai_language_tutor/services/exercises/sentence_grading/`. `SentenceGrade` (`service.py:11-14`) — датакласс `verdict` + `hint`; `PROMPT_VERSION = "sentence_grading_v1"` (`service.py:8`); `sentence_grade_cache_key` = sha256 от `{PROMPT_VERSION}\n{word}\n{sentence}\n{hint_language}` (`service.py:28-30`). Реализация — `OpenRouterSentenceGradingService` (`openrouter_sentence_grading.py`), JSON извлекается через `parse_json_object` (`services/decks/utils/llm_json.py`).
- Сборка результата: `sentence_grade_result(verdict, hint)` (`services/exercises/service.py:291-297`) возвращает `{"correct": verdict in {"correct","partial"}, "correct_answer": None, "verdict": verdict, "hint": hint}`; `_check_sentence_composition` (`service.py:407-439`) пишет в кэш `{"verdict", "hint"}` и инкрементирует дневной счётчик.
- API: `ExerciseSubmitResponse` (`api/v1/scheme/exercises.py:25-29`) — `correct: bool`, `correct_answer: Any = None`, `verdict: str | None = None`, `hint: str | None = None`.
- Фронтенд: `showExerciseFeedback(task, result)` (`index.html:9894-9924`) — для `sentence_composition` показывает только вердикт и `hint`; `correct_answer` для этого типа не рендерится (всегда `None`).
- i18n: 7 пакетов `languages/*/ui.json` (`de`, `en`, `es`, `fr`, `it`, `ja`, `ru`), ключи `exercise.verdict.{correct,partial,incorrect}` и `exercise.hint`; паритет ключей относительно `en` обязателен.
- Мотивация — в `proposal.md`; требования — в дельта-спеке `deck-exercises`.

## Goals / Non-Goals

**Goals:**
- Расширить ответ LLM до подробного разбора: `errors[]`, `rule`, `corrected_sentence`, `natural_variant` — без изменения существующей логики вердикта и лимитов.
- Заполнить `correct_answer` корректным предложением для типа `sentence_composition`.
- Отрисовать подробный фидбек на фронте и локализовать новые строки во всех 7 пакетах.
- Сохранить фолбэк при невалидном JSON (ошибка проверки без сырого текста модели).

**Non-Goals:**
- Изменение логики засчитывания `partial` (остаётся `correct=true`).
- Фидбек чата (`Correction`/`Why`/`Upgrade`) и другие типы упражнений.
- Агрегация ошибок в профиль ошибок (`epic:mistakes`).
- Полный учёт токенов/стоимости (эпик AI).

## Decisions

### D1. Расширенная структура ответа LLM

Промпт (`build_sentence_grading_prompt`, `_SYSTEM_PROMPT` в `openrouter_sentence_grading.py`) требует вернуть JSON:

```json
{
  "verdict": "correct" | "partial" | "incorrect",
  "hint": "short feedback in the hint language",
  "errors": ["...", "..."],
  "rule": "short grammar rule explanation",
  "corrected_sentence": "...",
  "natural_variant": "..." | null
}
```

- `errors` — список ошибок по пунктам, максимум 3 элемента (лимит зафиксирован в промпте и контролируется при валидации); пуст при `correct`.
- `rule` — пояснение правила на языке подсказки; пусто при `correct`.
- `corrected_sentence` — корректное предложение; при `correct` совпадает с предложением пользователя или даёт его нормализованный вариант.
- `natural_variant` — опционально, `null`/отсутствует, когда улучшенного варианта нет.

**Альтернатива (отклонена):** выносить каждый пункт ошибки отдельным LLM-вызовом. Отклонено: лишние токены и задержка; один вызов уже покрывает потребность.

### D2. Расширение `SentenceGrade`

Датакласс `SentenceGrade` (`sentence_grading/service.py`) дополняется полями с дефолтами для обратной совместимости:

```python
@dataclass(frozen=True)
class SentenceGrade:
    verdict: str
    hint: str
    errors: tuple[str, ...] = ()
    rule: str = ""
    corrected_sentence: str = ""
    natural_variant: str | None = None
```

**Альтернатива (отклонена):** менять сигнатуру метода `grade` на словарь. Отклонено: типизированный датакласс сохраняет контракт и покрывается mypy.

### D3. Валидация и фолбэк расширенного JSON

`OpenRouterSentenceGradingService.grade` продолжает парсить через `parse_json_object` и дополнительно нормализует расширенные поля:

- `verdict` обязан быть в `VALID_VERDICTS`, иначе `SentenceGradingError`;
- `errors` приводится к списку строк (не-список → пустой список), обрезается до лимита пунктов;
- `rule`, `corrected_sentence` приводятся к строке (пустая при отсутствии);
- `natural_variant` — строка или `None`.

При невалидном JSON/вердикте генерируется `SentenceGradingError`, который уже в `_check_sentence_composition` отображается как `{"error": "llm_failed"}` → 503; сырой текст модели на фронт не попадает. Это закрывает AC-04 без нового пути ошибок.

### D4. `PROMPT_VERSION` и кэш

`PROMPT_VERSION` поднимается до `"sentence_grading_v2"`. Так как `sentence_grade_cache_key` включает версию промпта, старые закэшированные ответы v1 перестают читаться (ключ меняется) — инвалидация без миграции БД.

Кэш теперь хранит расширенный ответ целиком: `set_cache(cache_key, {"verdict", "hint", "errors", "rule", "corrected_sentence", "natural_variant"})`. Изменение структуры payload — внутренняя деталь (поведение кэша hit/miss описано в `ai-economy`, его спека не меняется).

### D5. Сборка результата и заполнение `correct_answer`

`sentence_grade_result` расширяется и возвращает:

```python
{
    "correct": verdict in {"correct", "partial"},
    "correct_answer": corrected_sentence or None,
    "verdict": verdict,
    "hint": hint,
    "errors": list(errors),
    "rule": rule,
    "natural_variant": natural_variant,
}
```

`correct_answer` заполняется `corrected_sentence` (AC-03): для `incorrect`/`partial` — исправленное предложение, для `correct` — нормализованный/исходный корректный вариант. Это же значение используется в отчёте по итогам сессии для заданий `sentence_composition`.

### D6. API-контракт

`ExerciseSubmitResponse` дополняется необязательными полями (для детерминированных типов отсутствуют, для `sentence_composition` заполняются):

- `errors: list[str] | None = None`
- `rule: str | None = None`
- `natural_variant: str | None = None`

`correct_answer` для `sentence_composition` больше не `None`, а корректное предложение. Поле `verdict`/`hint` не меняются. Маршрут `POST /{deck_id}/exercises/{session_id}/submit` уже пробрасывает результат `check_answer` — отдельные изменения маршрута не нужны.

### D7. Фронтенд

`showExerciseFeedback` (`index.html:9898-9908`) для `sentence_composition` расширяется: после вердикта и `hint` рендерятся блоки разбора ошибок (список `errors`), пояснение правила (`rule`), корректное предложение (`correct_answer`) и улучшенный вариант (`natural_variant`, при наличии). Для `correct` вердикта разбор ошибок и правило скрываются, показывается «верно» и (опционально) улучшенный вариант. Рендер остаётся безопасным (текстовые узлы, без `innerHTML` для данных модели).

Отчёт по итогам сессии (`renderExerciseReport`) для ошибок `sentence_composition` использует `correct_answer` (теперь непустой) как корректное предложение.

### D8. i18n

Новые ключи в неймспейсе `exercise.feedback.*` во всех 7 пакетах (паритет относительно `en`):

- `exercise.feedback.errors` — «Разбор ошибок» / "Error breakdown";
- `exercise.feedback.rule` — «Правило» / "Rule";
- `exercise.feedback.corrected_sentence` — «Правильное предложение» / "Correct sentence";
- `exercise.feedback.natural_variant` — «Более естественный вариант» / "A more natural way to say it".

Существующие `exercise.verdict.*` и `exercise.hint` не меняются.

## Risks / Trade-offs

- [Нестабильная структура расширенного JSON от LLM] → строгая нормализация полей в D3 и фолбэк `llm_failed` → 503 без сырого текста; лимит пунктов ограничивает разброс ответа.
- [Рост длины ответа и стоимости вызова] → лимит `errors` до 3 пунктов и короткие поля; `PROMPT_VERSION` v2 + кэш снижают повторные вызовы.
- [Накопление устаревших v1-записей кэша] → ключ меняется при бампе версии, старые записи не читаются; допустимо, очистка — вне рамок (можно вычистить отдельной задачей при необходимости).
- [Локализация 7 пакетов] → ключи добавляются атомарно во все пакеты, паритет проверяется существующим механизмом `validate_ui_parity`.
- [Изменение `correct_answer` для `sentence_composition`] → не влияет на детерминированные типы; для `sentence_composition` значение теперь несёт корректное предложение (совместимо с рендером отчёта).

## Migration Plan

- Чистое расширение: новые необязательные поля `ExerciseSubmitResponse`, расширенный датакласс `SentenceGrade` и промпт; существующие таблицы/маршруты не меняются. Миграция БД не требуется.
- Развёртывание: новый код бэкенда + обновлённый `index.html` + словари. Откат — откат коммита (старый код игнорирует новые поля, кэш v2 не мешает v1).
