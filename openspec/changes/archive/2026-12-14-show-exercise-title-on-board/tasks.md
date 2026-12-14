## 1. Реализация шапки задания

- [x] 1.1 В `renderExerciseTask()` (`app/templates/index.html:9705-9752`) поднять вычисление `var type = task.type;` в начало функции — выше строки прогресса (`:9709-9712`) — и переиспользовать переменную `type` для шапки и последующего ветвления
- [x] 1.2 Заменить заполнение `#exercises-progress` на составную строку: `exercisesProgressEl.textContent = t('exercise.type.' + type) + ' · ' + t('exercise.progress', { current: exerciseSession.index + 1, total: exerciseSession.tasks.length })`

## 2. Проверка критериев приёмки

- [x] 2.1 При старте сессии в шапке рядом с прогрессом видно название типа текущего задания
- [x] 2.2 При переходе к заданию другого типа название обновляется (через `advanceExercise()` → `renderExerciseTask()`)
- [x] 2.3 Название отображается для всех семи типов и на текущем языке интерфейса (ключи `exercise.type.*` уже есть во всех 7 пакетах)
- [x] 2.4 Для типа `spelling` видно «Правописание на слух», промпт задания остаётся подсказкой

## 3. Проверка качества

- [x] 3.1 Прогнать `ruff check --fix . && ruff format .`
- [x] 3.2 Прогнать `mypy .`
- [x] 3.3 Прогнать `pytest -x -q` — все тесты зелёные (включая `test_ui_key_parity_between_packs`; ключи не меняются)
