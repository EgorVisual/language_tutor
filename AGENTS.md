# AI Language Tutor

Интерактивный AI-репетитор английского языка. Чат, голосовой ввод (распознавание речи), озвучка ответов (TTS), история диалогов. Бесплатные API без VPN.

## Стек

- **Backend**: Python 3.12, FastAPI 0.116, SQLAlchemy 2, Alembic, Pydantic 2 (v1-классы в `config.py`), psycopg2-binary, pydub
- **Chat LLM**: OpenRouter (`openrouter/free`) через OpenAI SDK (`openai==1.102`)
- **Speech-to-Text**: Groq Whisper (`whisper-large-v3-turbo`) через OpenAI SDK
- **TTS**: нативный Web Speech API браузера (без бэкенда)
- **DB**: PostgreSQL 16
- **Frontend**: один HTML-файл (`app/templates/index.html`), чистый JS + Jinja2, mobile-first
- **Deploy**: Docker + nginx (SSL), только на сервере
- **Качество**: ruff, mypy, pytest, pre-commit, pip-audit

## Команды проекта

- Линт и форматирование: `ruff check --fix . && ruff format .`
- Типы: `mypy .`
- Тесты: `pytest -x -q`
- Аудит зависимостей: `pip-audit`
- Полная проверка: линтеры + mypy + тесты, всё зелёное до коммита

## Правила делегирования (обязательно)

- Любой поиск по кодовой базе — через @explore. Не читай файлы целиком сам.
- Ревью и безопасность — через @review перед коммитом и после /opsx-apply.
- Рутину (boilerplate, summaries, черновики) — через @general.
- @review никогда не правит код — только отчёт.

## Правила кода

- Никаких SQL-строк с f-строками — только параметризованные запросы.
- Изменение схемы БД — только через миграции; перед изменением покажи план.
- Новые функции и эндпоинты типизированы и покрыты тестом.
- Не трогай код вне рамок задачи. Увидел проблему рядом — запиши её в отчёт, не чини молча.
- Конфиг: `pyproject.toml` (ruff: line-length 120, mypy: strict_optional и т.д.)
- `--noqa: B008` для `Depends()` в дефолтах FastAPI, `type: ignore` где нужно
- Комментарии в коде не добавлять
- ENV-переменные с префиксом `BACKEND_` для Docker, без префикса для локального `.env`
- После написания кода и после `/opsx-apply` всегда запускай линтеры и тесты: `ruff check --fix . && ruff format .`, `mypy .`, `pytest -x -q`.

## Экономия токенов

- В ответах указывай путь:строки, не выводи файлы целиком.
- Одна сессия — одна задача. После завершения задачи предложи /new.
- Прикрепляй к промпту путь и диапазон строк, а не весь файл.

## OpenSpec / SDD

- Изменение начинается с `/opsx-propose` (агент plan, рассуждения high).
- Реализация — `/opsx-apply` (агент build) в НОВОЙ сессии после approve спеки.
- Перед apply прочитай proposal/design/tasks из openspec/changes/.
- После apply — запусти линтеры и тесты, затем `/opsx-archive` и @review.
- Explore-фаза — через @explore, не через основную модель.

## Запуск

```bash
# Локально
cd app && alembic upgrade head && poetry run python main.py   # alembic.ini в app/

# Docker (сервер)
cd infrastructure/docker_composes && docker compose up --build
```

- Локальный `.env` — копия `.env_example` (нужны `DB_*`, `OPENROUTER_API_KEY`, `GROQ_API_KEY`).
- Схема БД — только через Alembic (`app/alembic.ini`, `app/migrations/`); ревизия: `alembic revision --autogenerate -m "<msg>"` в `app/`, перед стартом — `alembic upgrade head`.
- Сервер: Docker DNS `/etc/docker/daemon.json` → `"dns": ["8.8.8.8", "8.8.4.4"]` (иначе падает `apt-get update`). Порты 80/8443. Микрофон требует HTTPS (mkcert-сертификаты в `infrastructure/nginx/certs/`).

## Стори и GitHub Issues

Стори живут в issues проекта `EgorVisual/language_tutor` и проходят путь
`Idea → Ready → In progress → Done` (статус на kanban-доске). Формат, labels и правила — см. `docs/issue-workflow.md`.
Шаблон — `.github/ISSUE_TEMPLATE/story.md`. Перед созданием стори ищи дубли через MCP `github`
(`search_issues`); статус на доске меняет MCP, коммиты идут через git CLI (SSH), токен MCP не пишет код.
- Пайплайн «идея → стори → issue»: формируй стори скиллом `create-user-story`, сразу после
  согласования создавай/обновляй issue на её основе скиллом `create-story-issue`.
  Не оставляй стори только в чате.

## Пайплайн «идея → готовый код»

Полный путь задачи с обязательными точками согласования (гейтами):

1. Стори — скилл `create-user-story`: роль, ценность, границы, BR, AC.
2. Issue — скилл `create-story-issue`: публикация в `EgorVisual/language_tutor` (гейт: подтверждение).
3. Спека — `/opsx-propose`: proposal/design/tasks в `openspec/changes/<name>/`.
4. Approve спеки — label `ready` (гейт).
5. Реализация — `/opsx-apply` в НОВОЙ сессии.
6. Линтеры, mypy, тесты зелёные → `/opsx-archive` (commit+push) → @review.

«Сразу создать и реализовать»: скилл `create-story-issue` в конце может передать стори в
`/opsx-propose`. `/opsx-apply` всегда идёт отдельным шагом в новой сессии после approve —
сквозной автопилот без approve не допускается.

## Документация домена

Архитектура, языковые пакеты, профили tutor, контракт чата, аутентификация, деки/карточки — см. `docs/architecture.md`.
