## Context

См. proposal.md — мотивация. Ключевые технические ограничения, влияющие на подход:

- Модели (`Conversation`, `Message`, `Deck`, `Card`) — единый источник истины схемы,
  реэкспортируются через `app/ai_language_tutor/domain/models/__init__.py`
  (`__all__ = ["Base", "Card", "Conversation", "Deck", "Message"]`).
- `Base.metadata` и `engine` живут в `app/core/database.py`.
- Прод-БД пересоздаётся целиком — не нужны ни перенос данных, ни `stamp`.
- Запуск из `startup.sh`, который выполняет `cd app` перед запуском приложения.
  Alembic-команды будут выполняться из директории `app/` (там же `alembic.ini`).
- В приложении всего 1 воркер (`workers=1`), миграции в `startup.sh` запускаются
  один раз на старте контейнера — гонок быть не может.

## Goals / Non-Goals

**Goals:**
- Перенести всю логику управления схемой БД из рантайм-кода репозиториев в
  версионируемые Alembic-миграции.
- Единая точка запуска миграций — `startup.sh` перед стартом приложения.
- Возможность чисто создать схему на пустой БД (`upgrade head`).

**Non-Goals:**
- Не сохранять прод-данные (подтверждено, что их можно потерять).
- Не вводить `stamp`-механику, оркестрацию миграций как отдельного сервиса,
  multi-worker согласование.
- Не менять сущности/колонки/контракты — только механику применения.

## Decisions

### 1. Инструктирование `env.py`: импорт моделей через `domain.models`

`env.py` получает `target_metadata` через импорт `ai_language_tutor.domain.models`
(который тащит `Base.metadata` и регистрирует все таблицы). Это единая точка
метаданных, уже используемая в проекте. `alembic.ini` → `script_location = migrations`
относительно `app/`, чтобы `env.py` и `versions/` лежали внутри приложения и были
доступны в Docker-образе (копируется `COPY . .` в `app/`).

Альтернатива не использована: писать `target_metadata` вручную (дублирование схемы)
— хрупко и противоречит единому источнику.
Альтернатива автогенации против живой БД — отклонена, т.к. БД пересоздаётся
с нуля.

### 2. Baseline-ревизия от `--autogenerate`

`alembic revision --autogenerate` против пустой (свежесозданной) БД сгенерирует
`versions/0001_*.py` (CREATE для `conversations`, `messages`, `decks`, `cards`).
Поскольку прод-БД пересоздаётся, автоген от моделей даёт полную и точную схему,
включая FK и индексы. Миграция отражает Python-дефолты (`default=_now`) как
поведение ORM, а не `server_default` БД.

Применение: на пустой БД `alembic upgrade head` создаст схему целиком.

### 3. Python-дефолты остаются как есть (без `server_default`)

Модели используют `default=_now` / `default=SM2Scheduler.INITIAL_EASE_FACTOR` —
Python-side. Alembic autogenerate их в `server_default` не превращает, и этого
достаточно: все записи создаются через ORM-репозитории, которые применяют
Python-дефолты. Принудительный перенос в `server_default` менял бы схему без
необходимости.

### 4. Удаление миграционной логики из репозиториев

- `ConversationRepository.__init__` — удалить `create_all` + 3 `ALTER`.
- `CardRepository.__init__` — удалить `create_all`, `ALTER`-блоки и
  DO-конвертацию `interval_days → interval_minutes` + `DROP CONSTRAINT`.
- `DeckRepository.__init__` — удалить `create_all`, `ALTER cards.deck_id`,
  `_assign_orphan_cards()`.

Бизнес-логика, которая НЕ миграция и остаётся:
- `DeckRepository.get_or_create_default()` и `_get_or_create` — используются
  `CardService.collect_from_exchange` для создания дефолтной деки.
- `_assign_orphan_cards` удаляется полностью — сиротских карточек не будет,
  т.к. БД создаётся с нуля и все `Card.deck_id` заполняются осознанно.

### 5. `startup.sh`: `alembic upgrade head` перед `main.py`

```
cd app
alembic upgrade head
poetry run python main.py
```

Выбран рантайм-запуск в entrypoint как единственный шаг (задача пользователя:
"миграции перед стартом приложения"). Т.к. воркер один и контейнер стартует
после `depends_on: db: service_healthy`, ALTER/CREATE выполняются до появления
приложения, а idempotent `upgrade head` безопасен при перезапусках.

## Risks / Trade-offs

- **[Отсутствие `server_default` у `created_at`/`updated_at`/`due_at`/`ease_factor`]**
  → Python-дефолты покрывают все пути записи через ORM; директивные SQL-вставки
  вне приложения не предполагаются. Приемлемо для проекта.
- **[`_assign_orphan_cards` удаляется, легаси-карточки теряются]** → Прод-БД
  пересоздаётся, данных нет — потеря неактуальна, поведение приложения не
  зависит от этой легаси-логики.
- **[Миграции в `startup.sh` выполняются при каждом старте контейнера]** →
  `upgrade head` идемпотентен, применяет только новые ревизии; при 1 воркере и
  healthcheck-зависимости от БД риск отсутствует.
- **[Если же кто-то поднимет >1 app-воркера/реплики — одновременный `upgrade head`]**
  → Вне scope (проект использует 1 реплику, `deploy.replicas: 1`). При будущем
  масштабировании потребуется вынос миграций из entrypoint. Отмечено как
  ограничение.

## Migration Plan

1. Установить `alembic` (`pyproject.toml`), сгенерировать `alembic.ini` +
   `app/migrations/`.
2. Настроить `env.py` на `target_metadata` из `domain.models` и `engine` из
   `core.database` (URL берётся из `SETTINGS.DB.database_url`).
3. Создать свежую пустую БД, выполнить `alembic revision --autogenerate` →
   baseline `versions/0001_*.py`, проверить содержимое.
4. Убрать `create_all` / `ALTER` / DO-блоки из трёх репозиториев и
   `_assign_orphan_cards`.
5. Обновить `startup.sh`: `alembic upgrade head` перед `main.py`.
6. На проде: пересоздать БД (схему), запустить деплой — `upgrade head` создаст
   схему.

Откат: при проблемах достаточно пересоздать БД заново (данные не критичны) и
вновь выполнить `upgrade head`; поведенческих регрессий в API не ожидается.
