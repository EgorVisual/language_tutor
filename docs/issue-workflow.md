# Workflow: стори → issue → SDD → done

Как идеи превращаются в готовый код через GitHub Issues и OpenSpec SDD.

## Эпики

Каждая стори относится к эпику. Код эпика — префикс в заголовке.

| Код | Label | Название |
|---|---|---|
| `PH` | `epic:phonetics` | Фонетика |
| `GM` | `epic:games` | Игры |
| `WF` | `epic:word-forms` | Формы слов |
| `GR` | `epic:grammar` | Грамматика |
| `AI` | `epic:ai-economy` | Экономия ИИ |
| `ERR` | `epic:mistakes` | Ошибки |
| `PR` | `epic:profile` | Профиль и статистика |
| `INF` | `epic:infra` | Инфраструктура и производительность |
| `ST` | `epic:stories` | Истории |

## Labels

Тип работы:

| Label | Смысл |
|---|---|
| `story` | Обычная стори (большинство задач) |
| `spike` | Исследование/прототип с отчётом |
| `epic` | Родительская тема, объединяет стори |

Приоритет: `P0`, `P1`, `P2`, `P3`.

Расход ИИ: `ai:none`, `ai:low`, `ai:medium` (внешний LLM-вызов на ход).

Статус (lifecycle) — поле `Status` на kanban-доске Projects V2 «language_tutor»:

| Статус доски | Смысл |
|---|---|
| `Idea` | Новая стори, не готова к работе |
| `Ready` | Спека одобрена / взята в работу |
| `In progress` | Идёт реализация |
| `Done` | Готово, закоммичено, issue закрыто |

Доска содержит и другие значения `Status` (`Discussion`, `Proposed`) — пайплайн их не использует.

Issue types: `Task` (обычная работа), `Bug` (дефект), `Feature` (новая возможность).

## Формат стори

Заголовок: `{CODE}-{NN}: {Название}`, где `NN` — следующий номер в эпике.
Пример: `PH-05: Спайк: фонемная оценка произношения`.

Обязательный набор labels: `story` (или `spike`/`epic`) + `epic:{домен}` + `ai:{уровень}` + `P{0-3}`.
Статус lifecycle в labels не хранится — он живёт на доске (поле `Status`, начальное значение `Idea`).

Тело — по шаблону `.github/ISSUE_TEMPLATE/story.md`:

```
# {CODE}-{NN}. {Название}

**Эпик:** … · **Приоритет:** P… · **Расход ИИ:** … · **Зависит от:** #N (CODE-NN)

## История
## Контекст в коде
## Что входит
## Критерии приёмки
```

## Жизненный цикл

```
Idea ──(/opsx-propose, approve)──> Ready ──(/opsx-apply)──> In progress ──(commit)──> Done + закрыто
```

1. Стори создаётся: статус доски `Idea`.
2. Когда берёмся — `/opsx-propose`, спека в `openspec/changes/`.
3. После approve статус доски → `Ready`.
4. `/opsx-apply` реализует код, статус → `In progress`.
5. После зелёных линтеров/тестов — коммит в `main`, статус → `Done`, issue закрывается с `state_reason: completed`.

## Правила для агента

- Перед созданием стори — `search_issues`, чтобы не плодить дубли; номер `NN` брать как следующий свободный в эпике.
- Не трогать чужие стори без явного запроса.
- Статус (`Idea`/`Ready`/`In progress`/`Done`) меняется только через MCP (`projects_write`, поле `Status` доски), не «додумывать».
- Закрытие issue — всегда с `state_reason` (`completed` — сделано, `not_planned` — отменено).
- Коммит делается через git CLI (SSH), не через MCP: токен MCP не имеет прав на запись кода.
- Статус на доске меняет MCP, код коммитит git — два разных канала.

## Настройка токена и тулсета

MCP-сервер `github/github-mcp-server` (Docker, v2.1.0) читает токен из переменной
окружения `GITHUB_PERSONAL_ACCESS_TOKEN` (см. `~/.config/opencode/opencode.json`).

Для доступа к kanban-доске нужен **classic PAT** (`ghp_…`) со скоупами:
- `repo` — issues, код;
- `project` — доска Projects V2.

Fine-grained PAT не подходит: разрешение `Projects` у него есть только на уровне
организации, а `EgorVisual` — личный аккаунт, поэтому доску им не открыть.

Инструменты доски (`projects_list`, `projects_get`, `projects_write`) живут в
тулсете `projects`, который **не входит в дефолтный набор** MCP-сервера
(дефолт — `context, copilot, issues, pull_requests, repos, users`). Чтобы они
появились, в `~/.config/opencode/opencode.json` в команде запуска сервера должен
быть флаг `--toolsets=default,projects`:

```json
"command": [
  "docker", "run", "-i", "--rm", "-e", "GITHUB_PERSONAL_ACCESS_TOKEN",
  "ghcr.io/github/github-mcp-server:v2.1.0",
  "--toolsets=default,projects"
]
```

Токен держать в `~/.zshrc` (`export GITHUB_PERSONAL_ACCESS_TOKEN_PAT=...`),
не в git-репозитории. После изменения токена или команды запуска перезапустить
opencode-сервис: конфиг MCP читается при старте и не перезагружается на лету.
