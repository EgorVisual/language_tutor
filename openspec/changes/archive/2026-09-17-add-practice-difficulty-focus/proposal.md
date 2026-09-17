## Why

Сложность карт (`difficulty`, шкала 1–10) уже оценивается через AI и вручную, но при сборке сессии практики не используется: очередь строится только по категориям New / Learning / Review и по `due_at`. Пользователь не может целенаправленно прорабатывать слова выбранной сложности, хотя данные для этого уже есть.

## What Changes

- Новый параметр запроса `difficulty_focus` (`any` | `hard` | `medium` | `low`, по умолчанию `any`) в `GET /api/v1/cards/session`.
- Приоритет сложности при **отборе** карт в квоты категорий и **глобальная пересортировка** итоговой очереди по слоям сложности.
- Полосы сложности: Hard = 8–10, Medium = 4–7, Low = 1–3, `difficulty = null` — отдельный последний слой.
- Логика приоритета «на убывание»: выбранная полоса → более низкие полосы → `null`; полосы выше выбранной уходят в крайний резерв.
- `difficulty_focus = any` полностью сохраняет текущее поведение (сортировка только по `due_at`, блок-порядок New → Learning → Review).
- Новый сегментированный селектор `Any · Hard · Medium · Low` в модалке практики, дефолт `any`.
- Настройка сохраняется в `localStorage` вместе с остальными настройками сессии, без записи в БД.
- **BREAKING**: нет.

## Capabilities

### New Capabilities

Нет.

### Modified Capabilities

- `cards`: формирование сессии (`GET /api/v1/cards/session`) учитывает `difficulty_focus` — приоритет отбора карт по слоям сложности и глобальная пересортировка очереди; `any` сохраняет прежнее поведение.
- `practice-session`: добавлен селектор сложности практики, его сохранение в `localStorage` и передача `difficulty_focus` на сервер; порядок показа очереди отражает выбранный приоритет.

## Impact

- Backend: `app/api/v1/routes/cards.py`, `app/ai_language_tutor/services/cards/service.py`, `app/ai_language_tutor/domain/repositories/card_repository.py`.
- Frontend: `app/templates/index.html` (модалка практики, `sessionSettings`, запрос сессии).
- API: `GET /api/v1/cards/session` — новый query-параметр `difficulty_focus`.
- Спек-файлы: `openspec/specs/cards/spec.md`, `openspec/specs/practice-session/spec.md`.
