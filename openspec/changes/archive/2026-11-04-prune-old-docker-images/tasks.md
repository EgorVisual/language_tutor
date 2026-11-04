## 1. CD-пайплайн — последовательность деплоев

- [x] 1.1 Добавить блок `concurrency` (group: `cd-develop`, `cancel-in-progress: false`) в `.github/workflows/cd-develop.yml`

## 2. CD-пайплайн — очистка старых образов

- [x] 2.1 Добавить SSH-шаг `Prune Old Images via SSH` после шага `Post Deploy via SSH` в `.github/workflows/cd-develop.yml`
- [x] 2.2 Реализовать в шаге команду очистки: фильтр по `${DOCKER_USERNAME}/${DOCKER_REPO}`, сортировка по `CreatedAt`, пропуск двух самых новых (`tail -n +3`), удаление по `Repository:Tag` через `docker rmi` с `set +e` / `|| true`

## 3. Документация — процедура отката

- [x] 3.1 Добавить в `docs/architecture.md` (раздел Deploy) процедуру ручного отката: подмена `DOCKER_TAG` на тег предыдущей версии и `docker compose up -d`

## 4. Проверка

- [x] 4.1 `openspec validate prune-old-docker-images` — проходит без ошибок
- [x] 4.2 Проверить синтаксис YAML в `.github/workflows/cd-develop.yml` (например, `actionlint` или ручная проверка структуры)
