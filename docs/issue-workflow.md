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

## Labels

Тип работы:

| Label | Смысл |
|---|---|
| `story` | Обычная стори (большинство задач) |
| `spike` | Исследование/прототип с отчётом |
| `epic` | Родительская тема, объединяет стори |

Приоритет: `P0`, `P1`, `P2`, `P3`.

Расход ИИ: `ai:none`, `ai:low`, `ai:medium` (внешний LLM-вызов на ход).

Статус (lifecycle):

| Label | Смысл |
|---|---|
| `backlog` | Новая стори, не готова к работе |
| `ready` | Спека одобрена, можно реализовывать |
| `in-progress` | Идёт реализация |
| `done` | Готово, закоммичено, issue закрыто |

Issue types: `Task` (обычная работа), `Bug` (дефект), `Feature` (новая возможность).

## Формат стори

Заголовок: `{CODE}-{NN}: {Название}`, где `NN` — следующий номер в эпике.
Пример: `PH-05: Спайк: фонемная оценка произношения`.

Обязательный набор labels: `story` (или `spike`/`epic`) + `epic:{домен}` + `ai:{уровень}` + `P{0-3}` + `backlog`.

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
backlog ──(спека, approve)──> ready ──(/opsx-apply)──> in-progress ──(commit)──> done + закрыто
```

1. Стори создаётся с label `backlog`.
2. Когда берёмся — `/opsx-propose`, спека в `openspec/changes/`.
3. После approve label → `ready`.
4. `/opsx-apply` реализует код, label → `in-progress`.
5. После зелёных линтеров/тестов — коммит в `main`, label → `done`, issue закрывается с `state_reason: completed`.

## Правила для агента

- Перед созданием стори — `search_issues`, чтобы не плодить дубли; номер `NN` брать как следующий свободный в эпике.
- Не трогать чужие стори без явного запроса.
- Статус (`backlog`/`ready`/`in-progress`/`done`) меняется только через MCP, label не «додумывать».
- Закрытие issue — всегда с `state_reason` (`completed` — сделано, `not_planned` — отменено).
- Коммит делается через git CLI (SSH), не через MCP: токен MCP не имеет прав на запись кода.
- Статус на доске меняет MCP, код коммитит git — два разных канала.

## Настройка токена

MCP-сервер `github/github-mcp-server` (Docker, v2.1.0) читает токен из переменной
окружения `GITHUB_PERSONAL_ACCESS_TOKEN` (см. `~/.config/opencode/opencode.json`).

Требуется fine-grained PAT:
- Resource owner: `EgorVisual`
- Repository access: only `EgorVisual/language_tutor`
- Permissions: `Issues: read/write`, `Metadata: read` (авто)
- Expiration: 30–90 дней

Токен держать в `~/.zshrc` (`export GITHUB_PERSONAL_ACCESS_TOKEN=...`),
не в git-репозитории. После замены токена перезапустить opencode-сервис.
