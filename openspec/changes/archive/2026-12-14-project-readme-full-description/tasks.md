## 1. Обзор продукта и возможностей

- [x] 1.1 Написать заголовок проекта и краткое описание продукта на английском: AI-репетитор с чатом, распознаванием речи (STT), озвучкой (TTS), деками/карточками и историями.
- [x] 1.2 Написать пользовательский обзор ключевых возможностей (для читателя-неразработчика): чат с репетитором, голосовой ввод через Groq Whisper, TTS браузерным Web Speech API, деки/карточки со spaced repetition (SM-2), истории с квизом на понимание, аутентификация, поддержка 7 языков (de, en, es, fr, it, ja, ru).

## 2. Архитектура, модули и стек

- [x] 2.1 Написать архитектурный обзор: фронтенд — один HTML (`app/templates/index.html`), бэкенд — FastAPI, БД — PostgreSQL.
- [x] 2.2 Написать карту backend-модулей с назначением каждого: `app/core/` (config, database, интеграции OpenRouter/Groq, security), `app/api/v1/` (routes + scheme), `app/ai_language_tutor/` (оркестратор, chat_generator, transcriber, prompts, response_parser, domain, services), `app/ai_language_tutor/languages/` (7 языковых пакетов), `app/templates/` (UI).
- [x] 2.3 Написать раздел стека технологий: FastAPI, SQLAlchemy 2, Alembic, Pydantic 2, PostgreSQL, OpenRouter (через OpenAI SDK), Groq (Whisper), pydub.
- [x] 2.4 Добавить ссылку на `docs/architecture.md` как источник доменных деталей (без дублирования его содержимого).

## 3. Getting Started

- [x] 3.1 Написать prerequisites: `docker`, `poetry`, `python 3.12`.
- [x] 3.2 Описать установку зависимостей (`poetry install`) и применение миграций (`cd app && alembic upgrade head`).
- [x] 3.3 Описать локальный запуск (`make run` → `startup.sh`: миграции + `poetry run python main.py`); команды брать из `Makefile`, не выдумывать.
- [x] 3.4 Описать запуск/остановку через Docker (`make run-dev`, `make stop-dev`, `make build-dev`), указав compose-файл и `.env`.
- [x] 3.5 Написать раздел тестов и линтеров: `ruff check --fix . && ruff format .`, `mypy .`, `pytest -x -q`, `pre-commit install`, `pip-audit` (команды из `AGENTS.md`/`.pre-commit-config.yaml`).

## 4. ENV и финальная проверка

- [x] 4.1 Составить таблицу ENV-переменных (только имена, без значений) из `.env_example`, сгруппировав по назначению (общие, БД, OpenRouter, Groq, auth/CORS) и указав различие префиксов (`BACKEND_*` для Docker, без префикса локально).
- [x] 4.2 Проверить README на соответствие AC: корректный рендеринг Markdown, отсутствие битых внутренних путей/ссылок, отсутствие секретов и значений ключей.
- [x] 4.3 Сверить все команды и имена ENV в README с `Makefile`, `AGENTS.md` и `.env_example`; не переносить устаревший путь `app/api/v1/ai_language_tutor/` из `docs/architecture.md` (реальный модуль — `app/ai_language_tutor/`).
