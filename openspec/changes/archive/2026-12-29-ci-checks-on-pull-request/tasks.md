## 1. Workflow CI

- [x] 1.1 Создать `.github/workflows/ci.yml` с триггерами `on: pull_request` и `on: push: branches: [main]`, `concurrency` (группа по `github.ref`, `cancel-in-progress: true`) и `timeout-minutes: 10`
- [x] 1.2 Настроить job `checks`: `actions/checkout`, `actions/setup-python` с `python-version: 3.12`, установка Poetry `==2.1.4`, `poetry config virtualenvs.create false`
- [x] 1.3 Добавить кэш зависимостей (`actions/cache` для `~/.cache/pypoetry`, ключ по хэшу `poetry.lock`) и `poetry install`
- [x] 1.4 Задать env-переменные `Settings()` на уровне job: `PROJECT_NAME`, `VERSION`, `DEBUG`, `PORT`, `HOSTNAME` (значения-заглушки)
- [x] 1.5 Добавить шаги проверок без `continue-on-error`: `ruff check --no-fix .`, `ruff format --check .`, `mypy .`, `pytest -q`, `python app/scripts/check_ui_parity.py`

## 2. Проверка workflow

- [x] 2.1 Прогнать локально `ruff check --no-fix . && ruff format --check . && mypy . && pytest -q` в корне репозитория и убедиться, что команды зелёные (или зафиксировать текущие падения)
- [x] 2.2 Открыть PR и убедиться, что workflow запускается на `pull_request`
- [x] 2.3 Убедиться, что push в `main` триггерит workflow (после merge PR)
- [x] 2.4 Проверить, что падение проверки валит workflow (временная ошибка в ветке с последующим откатом)

## 3. Первый прогон и документация

- [x] 3.1 Зафиксировать результат первого прогона на текущем `main` в issue; выявленные падения оформить отдельными задачами
- [x] 3.2 Добавить в README раздел про CI (что проверяется и на каких событиях) и упоминание статус-чека в защите ветки `main`
