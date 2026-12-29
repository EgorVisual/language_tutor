# continuous-integration Specification

## Purpose

Определяет поведение автоматической проверки качества кода (CI) в репозитории: какие события запускают проверки, какой набор команд выполняется и как workflow реагирует на ошибки, таймауты и параллельные прогоны.

## Requirements

### Requirement: Запуск проверок на pull request и push в main

Workflow CI SHALL запускаться на каждое открытие, обновление и синхронизацию pull request, а также на каждый push в ветку `main`.

- Workflow SHALL быть объявлен в `.github/workflows/ci.yml`.
- Push в ветки, отличные от `main`, без pull request SHALL не запускать workflow.

#### Scenario: Открытие pull request

- **WHEN** в репозиторий открывается pull request
- **THEN** запускается CI-workflow с проверками качества

#### Scenario: Push в main

- **WHEN** в ветку `main` отправляется push
- **THEN** запускается CI-workflow с проверками качества

#### Scenario: Push в feature-ветку без pull request

- **WHEN** push отправляется в ветку, отличную от `main`, и pull request для неё не открыт
- **THEN** CI-workflow не запускается

### Requirement: Состав проверок качества

Workflow CI SHALL выполнять проверки качества последовательно в одном job: `ruff check --no-fix .`, `ruff format --check .`, `mypy .`, `pytest -q` и `python app/scripts/check_ui_parity.py`.

- Проверки SHALL выполняться после установки зависимостей по `poetry.lock`.
- Линтер SHALL запускаться с флагом `--no-fix`, чтобы проверка не правила файлы молча, а сообщала об ошибке.
- Порядок проверок SHALL соответствовать перечисленному: ruff check, ruff format, mypy, pytest, ui-parity.

#### Scenario: Прогон полного набора проверок

- **WHEN** CI-workflow запускается на ветке или pull request
- **THEN** выполняются команды `ruff check --no-fix .`, `ruff format --check .`, `mypy .`, `pytest -q` и `python app/scripts/check_ui_parity.py`

### Requirement: Падение любой проверки валит workflow

Workflow CI SHALL завершаться с ошибкой, если любая из проверок (`ruff check`, `ruff format --check`, `mypy`, `pytest`) возвращает ненулевой код.

- Шаги проверок SHALL выполняться без `continue-on-error`, чтобы ошибка любого шага останавливала и валила workflow.

#### Scenario: Ошибка линтера

- **WHEN** `ruff check --no-fix .` возвращает ненулевой код выхода
- **THEN** CI-workflow завершается с ошибкой

#### Scenario: Ошибка типов

- **WHEN** `mypy .` возвращает ненулевой код выхода
- **THEN** CI-workflow завершается с ошибкой

#### Scenario: Падение тестов

- **WHEN** `pytest -q` возвращает ненулевой код выхода
- **THEN** CI-workflow завершается с ошибкой

#### Scenario: Все проверки проходят

- **WHEN** все четыре проверки возвращают нулевой код выхода
- **THEN** CI-workflow завершается успешно

### Requirement: Отмена устаревших прогонов

Workflow CI SHALL отменять предыдущий незавершённый прогон для того же pull request или ветки при запуске нового прогона.

- Workflow SHALL использовать механизм `concurrency` с отменой устаревших прогонов (`cancel-in-progress`).

#### Scenario: Новый push во время незавершённого прогона

- **WHEN** для того же ref запускается новый прогон, а предыдущий ещё не завершён
- **THEN** предыдущий прогон отменяется и выполняется только новый

### Requirement: Ограничение длительности прогона

Workflow CI SHALL иметь ограничение по времени выполнения, чтобы зависший прогон не занимал runner бесконечно.

- Workflow SHALL задавать `timeout-minutes`.
- Прогон с тёплым кэшем зависимостей SHALL завершаться в пределах 5 минут.

#### Scenario: Зависший прогон

- **WHEN** прогон превышает заданный лимит времени
- **THEN** workflow принудительно завершается

#### Scenario: Прогон с тёплым кэшем

- **WHEN** зависимости уже закэшированы и запускается повторный прогон
- **THEN** workflow завершается в пределах 5 минут

### Requirement: Кэширование зависимостей

Workflow CI SHALL кэшировать установленные зависимости между прогонами, чтобы сократить время установки.

- Установка SHALL выполняться по `poetry.lock`, а кэш SHALL инвалидироваться при изменении lock-файла.

#### Scenario: Повторный прогон использует кэш

- **WHEN** `poetry.lock` не изменился с прошлого прогона
- **THEN** зависимости берутся из кэша, а не устанавливаются заново с нуля

#### Scenario: Изменение lock-файла инвалидирует кэш

- **WHEN** `poetry.lock` изменился
- **THEN** кэш зависимостей инвалидируется и зависимости устанавливаются заново
