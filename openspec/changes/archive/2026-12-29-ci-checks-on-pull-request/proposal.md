**Issue:** #90 (TECH-01)

## Why

Изменения в проекте проверяются только вручную через pre-commit, который можно обойти флагом `--no-verify`. Единственный GitHub Actions workflow (`cd-develop.yml`) собирает и деплоит Docker-образ, но не выполняет проверок качества, поэтому ошибки линтера, типов и тестов могут попасть в `main` незамеченными. Нужен автоматический прогон проверок на каждый pull request и push в `main`.

## What Changes

- Новый workflow `.github/workflows/ci.yml`, запускаемый на `pull_request` и `push` в `main`.
- Установка зависимостей по `poetry.lock` с кэшем.
- Последовательные шаги проверок: `ruff check .`, `ruff format --check .`, `mypy .`, `pytest -q`.
- Ограничение параллелизма (`concurrency`) с отменой устаревших прогонов и `timeout-minutes`.
- Раздел в README про CI и упоминание статус-чека в защите ветки `main`.

## Capabilities

### New Capabilities

- `continuous-integration`: автоматический прогон проверок качества (ruff, mypy, pytest) на pull request и push в `main`, с гарантией, что падение любой проверки валит workflow.

### Modified Capabilities

<!-- нет -->

## Impact

- **Инфраструктура CI**: новый файл `.github/workflows/ci.yml`. Существующий `cd-develop.yml` и логика деплоя не изменяются.
- **Конфигурация**: `pyproject.toml` (pytest/mypy/ruff) используется как есть, без изменений.
- **Документация**: `README.md` — раздел про CI и упоминание статус-чека в защите ветки `main`.
- **Код приложения**: не изменяется.
