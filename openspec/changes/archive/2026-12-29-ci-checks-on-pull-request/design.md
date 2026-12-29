## Context

Мотивация и scope — в `proposal.md` (Why / What Changes). Здесь — только архитектурные решения по CI-workflow.

Текущее состояние кода:

- Единственный workflow — `.github/workflows/cd-develop.yml` (134 строки): триггер только `on: push: branches: [main]` (`cd-develop.yml:3-6`), `concurrency: cancel-in-progress: false` (14–16), три job (`set_short_sha`, `build_and_push_app`, `deploy_app`) без проверок качества. CI-workflow (lint/type/test) отсутствует.
- Проверки живут только в `.pre-commit-config.yaml`: четыре local-хука `ruff-format`, `ruff`, `mypy`, `ui-parity` (`fail_fast: true`, строка 36). Хук `ui-parity` запускает `python app/scripts/check_ui_parity.py` (28–33).
- Менеджер зависимостей — Poetry (`package-mode = false`), Python `^3.12`, lock-файл `poetry.lock` (сгенерирован Poetry 2.1.4). Dev-зависимости (`ruff 0.12.11`, `mypy 1.13.0`, `pytest`, `pytest-asyncio`, `aiosqlite`) — в `[tool.poetry.group.dev.dependencies]`.
- `[tool.ruff]` имеет `fix = true` (`pyproject.toml:75`) — при `ruff check .` линтер молча правит файлы вместо падения.
- Тесты не требуют внешней БД: `tests/conftest.py:23` создаёт in-memory `sqlite+aiosqlite://`. Redis не требуется (мок `AsyncMock` / `cache_stub.py`).
- `app/core/config.py:53-57` задаёт `PROJECT_NAME`, `VERSION`, `DEBUG`, `PORT`, `HOSTNAME` без дефолтов; `Settings()` создаётся на уровне модуля (`app/core/config.py:93`), поэтому без `.env` тесты падают уже на этапе collection. Локально выручает `load_dotenv()`; в CI нужно задать эти переменные явно.
- `README.md` имеет раздел `## Tests and linters` (строка 85), но раздела про CI/статус-чеки нет.

## Goals / Non-Goals

**Goals:**

- Единый workflow `ci.yml`, запускающий проверки на `pull_request` и `push` в `main`.
- Падение любой проверки (ruff, ruff format, mypy, pytest, ui-parity) валит workflow.
- Прогон без внешних сервисов (БД/Redis), с кэшем зависимостей и таймаутом.

**Non-Goals:**

- Изменение `cd-develop.yml` и логики деплоя.
- Гейт по проценту покрытия и публикация отчётов о покрытии.
- Добавление сервисного контейнера postgres в CI (тесты работают на aiosqlite).

## Decisions

### D1. Один job `checks` с последовательными шагами без `continue-on-error`

Структура: `checkout` → `setup-python` (3.12) → установка Poetry → `poetry install` → четыре проверки + ui-parity последовательно. Без `continue-on-error`, чтобы первая же ошибка останавливала и валила job (fail-fast), как требует «Логика реализации» стори.

Альтернатива: отдельные job на каждую проверку — отвергнута (больше накладных расходов на переустановку зависимостей, не нужна для данной конфигурации).

### D2. `ruff check --no-fix .` вместо `ruff check .`

`pyproject.toml:75` задаёт `fix = true`, поэтому `ruff check .` в CI молча правил бы рабочее дерево и не падал на исправимых проблемах, что противоречит AC-02. Используем `ruff check --no-fix .` — проверка не мутирует файлы и валит workflow при любой проблеме. `ruff format --check .` уже работает в режиме проверки без правок.

### D3. Явные env-переменные для `Settings()`

`Settings()` инстанцируется при импорте `core.config` и требует `PROJECT_NAME`, `VERSION`, `DEBUG`, `PORT`, `HOSTNAME` (без дефолтов). В CI задаём их на уровне job/step env (значения-заглушки: `PROJECT_NAME=language_tutor`, `VERSION=0.0.0`, `DEBUG=true`, `PORT=8000`, `HOSTNAME=localhost`), по аналогии с `tests/integration/test_graceful_shutdown.py:52-62`. Без этого `pytest` падает на collection.

### D4. `ui-parity` как отдельный шаг

Хук `ui-parity` запускает `python app/scripts/check_ui_parity.py` (вставляет `app/` в `sys.path`, вызывает `validate_ui_parity()`). Скрипт не требует дополнительных зависимостей, поэтому по Q-01 стори добавляем его отдельным шагом после pytest, зеркаля набор pre-commit. Он дублируется тестом `tests/unit/test_language_registry.py` (`test_ui_key_parity_between_packs`), но отдельный шаг даёт более явную диагностику расхождений.

### D5. Python 3.12 и Poetry 2.1.4

`actions/setup-python@v5` с `python-version: 3.12`. Poetry ставим через `pip install poetry==2.1.4` (версия зафиксирована в `poetry.lock` и `Dockerfile:5`), затем `poetry config virtualenvs.create false` и `poetry install` (dev-группа ставится по умолчанию — нужна для ruff/mypy/pytest).

Альтернатива: `snok/install-poetry` — отвергнута ради меньшего числа сторонних actions.

### D6. Кэш зависимостей по `poetry.lock`

Кэшируем `~/.cache/pypoetry` через `actions/cache@v4` с ключом по хэшу `poetry.lock`, чтобы повторные прогоны не переустанавливали зависимости. Инвалидация — при изменении lock-файла.

### D7. `concurrency` с отменой и `timeout-minutes`

`concurrency: group: ci-${{ github.ref }}, cancel-in-progress: true` — отменяем устаревшие прогоны того же ref (в отличие от `cd-develop.yml`, где `cancel-in-progress: false`). `timeout-minutes: 10` как жёсткий предохранитель; целевой ориентир AC-03 — 5 минут с тёплым кэшем.

### D8. Триггеры

`on: pull_request:` (все PR) и `on: push: branches: [main]`. Push в feature-ветки без PR не триггерит workflow. `workflow_dispatch` не добавляем — вне scope стори.

### D9. Документация в README

В README добавляем краткий раздел про CI (что проверяется и на каких событиях) и упоминание статус-чека в защите ветки `main`. Сама настройка branch protection — вручную в настройках репозитория, вне файлового изменения.

## Risks / Trade-offs

- **[`ruff fix = true` в CI молча правит файлы]** → смягчено D2 (`--no-fix`).
- **[`Settings()` без `.env` валит pytest на collection]** → смягчено D3 (env-заглушки в workflow).
- **[Тест `test_graceful_shutdown` медленный (subprocess + ожидание до ~70 с)]** → занимает заметную долю бюджета в 5 минут и чувствителен к окружению; если окажется флаки в CI, разбираем отдельной задачей, в scope этого изменения не трогаем тест.
- **[Расхождение версий Poetry]** → смягчено D5 (пин `2.1.4`).
- **[Первый прогон на текущем `main` может выявить уже существующие падения]** → по AC-04 фиксируем результат в issue и оформляем выявленные проблемы отдельными задачами, не чиним их в рамках этой стори.
- **[Fail-fast показывает только первую ошибку]** → контрибьютор видит одну проблему за прогон; приемлемый компромисс ради простоты и соответствия «Логике реализации».

## Open Questions

Нет. Q-01 стори (отдельный шаг `ui-parity`) решён в D4.
