# AI Language Tutor

An interactive AI-powered English tutor. It combines a chat with an AI tutor, voice input (speech-to-text), spoken answers (text-to-speech), and a structured learning flow with decks, flashcards, and stories. The project is built around free, VPN-free APIs and is mobile-first.

## Features

- **Tutor chat** — practice English in a dialogue with an AI tutor.
- **Voice input** — speak instead of typing; speech is transcribed with Groq Whisper.
- **Spoken answers** — the tutor's replies are read aloud using the browser's native Web Speech API (no backend TTS).
- **Decks and flashcards** — spaced repetition (SM-2) for vocabulary and phrases.
- **Stories** — read a short story and check comprehension with a quiz.
- **Authentication** — user accounts with session-based auth.
- **7 languages** — learning and support in `de`, `en`, `es`, `fr`, `it`, `ja`, `ru`.

## Architecture

- **Frontend** — a single HTML file served by the backend: `app/templates/index.html` (plain JavaScript + Jinja2, mobile-first).
- **Backend** — FastAPI application.
- **Database** — PostgreSQL.

### Backend module map

- `app/core/` — configuration, database, OpenRouter/Groq integrations, security, logging.
- `app/api/v1/` — HTTP routes and Pydantic schemas (`routes/`, `scheme/`).
- `app/ai_language_tutor/` — domain logic: orchestrator, `chat_generator`, `transcriber`, `prompts`, `response_parser`, `domain`, `services`.
- `app/ai_language_tutor/languages/` — 7 language packages (`en`, `de`, `es`, `fr`, `it`, `ja`, `ru`).
- `app/templates/` — the web UI.

For detailed domain design (tutor profiles, chat contract, decks and flashcards) see [docs/architecture.md](docs/architecture.md).

## Tech stack

- **Backend**: Python 3.12, FastAPI, SQLAlchemy 2, Alembic, Pydantic 2, pydub
- **Chat LLM**: OpenRouter (`openrouter/free`) via the OpenAI SDK
- **Speech-to-text**: Groq Whisper (`whisper-large-v3-turbo`) via the OpenAI SDK
- **Text-to-speech**: native Web Speech API in the browser (no backend)
- **Database**: PostgreSQL

## Getting started

### Prerequisites

- `docker`
- `poetry`
- `python 3.12`

### Setup

1. Copy the environment template and fill in the values:

   ```bash
   cp .env_example .env
   ```

2. Install dependencies:

   ```bash
   poetry install
   ```

3. Apply database migrations:

   ```bash
   cd app && alembic upgrade head
   ```

### Run locally

```bash
make run
```

`make run` executes `startup.sh`, which applies the migrations and starts the server with `poetry run python main.py`.

### Run with Docker

```bash
make build-dev
make run-dev
make stop-dev
```

These targets use `infrastructure/docker_composes/docker-compose.yml` and the environment file at `infrastructure/environments/.env`.

## Tests and linters

```bash
ruff check --fix . && ruff format .
mypy .
pytest -x -q
```

Install pre-commit hooks:

```bash
pre-commit install
```

Audit dependencies:

```bash
pip-audit
```

## Continuous integration

Every pull request and every push to `main` runs CI checks via `.github/workflows/ci.yml`:

- `ruff check --no-fix .` — lint
- `ruff format --check .` — formatting
- `mypy .` — static type checking
- `pytest -q` — tests
- `python app/scripts/check_ui_parity.py` — UI locale parity

Enable the `ci` status check as a required check in the branch protection rules for `main` so that changes cannot be merged while checks are failing.

## Environment variables

Only variable names are listed here; set the values in your `.env` file. In Docker, the same variables are passed with a `BACKEND_` prefix (for example `BACKEND_DB_NAME`), while locally they are used without a prefix.

| Group | Variables |
| --- | --- |
| General | `PROJECT_NAME`, `VERSION`, `DEBUG`, `PORT`, `HOSTNAME`, `WORKERS`, `GRACEFUL_SHUTDOWN_TIMEOUT` |
| Database | `DB_NAME`, `DB_SCHEMA`, `DB_USER`, `DB_PASSWORD`, `DB_HOSTNAME`, `DB_PORT` |
| OpenRouter | `OPENROUTER_API_KEY`, `OPENROUTER_BASE_URL`, `OPENROUTER_DEFAULT_MODEL`, `OPENROUTER_DEFAULT_MAX_TOKENS`, `OPENROUTER_DEFAULT_TEMPERATURE`, `OPENROUTER_DEFAULT_TOP_P`, `OPENROUTER_DEFAULT_FREQUENCY_PENALTY`, `OPENROUTER_DEFAULT_PRESENCE_PENALTY` |
| Groq | `GROQ_API_KEY`, `GROQ_BASE_URL`, `GROQ_DEFAULT_MODEL`, `GROQ_LANGUAGE` |
| Auth / CORS / Admin | `SESSION_COOKIE_NAME`, `SESSION_TTL_DAYS`, `CORS_ORIGINS`, `COOKIE_SECURE`, `ADMIN_EMAILS` |

## Documentation

Domain details — architecture, language packages, tutor profiles, chat contract, authentication, decks and flashcards — live in [docs/architecture.md](docs/architecture.md).
