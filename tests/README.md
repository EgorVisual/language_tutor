# Тесты импорта APKG файлов

Структура тестов организована по типам тестирования и уровням абстракции.

## Структура каталогов

```
tests/
├── conftest.py                    # Общие фикстуры pytest
├── unit/                          # Юнит-тесты
│   ├── test_apkg_parser_unit.py   # Тесты APKGParser (обновлённые)
│   ├── test_apkg_parser.py        # Существующие тесты парсера
│   └── test_scheduler.py          # Тесты планировщика spaced repetition
├── integration/                   # Интеграционные тесты
│   ├── test_api_apkg_import.py    # Тесты API эндпоинта импорта
│   ├── test_card_service.py       # Тесты CardService
│   ├── test_deck_service.py       # Тесты DeckService
│   └── test_deck_service_apkg.py  # Тесты импорта APKG в DeckService
├── e2e/                           # End-to-end тесты
│   ├── test_apkg_file_validation.py  # Тесты валидации APKG файлов
│   ├── test_api_integration.py    # Тесты интеграции API
│   ├── test_error_handling.py     # Тесты обработки ошибок
│   ├── test_field_mapping.py      # Тесты маппинга полей
│   ├── test_final_integration.py  # Финальные интеграционные тесты
│   ├── test_frontend_error_handling.py # Тесты фронтенд обработки ошибок
│   └── test_performance.py        # Тесты производительности
└── fixtures/                      # Утилиты и помощники для тестов
    ├── apkg_test_utils.py         # Утилиты для работы с APKG файлами
    └── performance_test_utils.py  # Утилиты для тестов производительности
```

## Типы тестов

### 1. Юнит-тесты (`tests/unit/`)
Тестируют отдельные модули и функции в изоляции:
- **APKGParser**: Парсинг APKG файлов, маппинг полей, очистка HTML
- **Scheduler**: Алгоритм spaced repetition (SM-2)

### 2. Интеграционные тесты (`tests/integration/`)
Тестируют взаимодействие между компонентами:
- **DeckService**: Логика работы с деками, импорт APKG
- **CardService**: Управление карточками, spaced repetition
- **API эндпоинты**: Обработка HTTP запросов, валидация

### 3. End-to-End тесты (`tests/e2e/`)
Тестируют полный поток операций:
- Валидация APKG файлов
- Обработка ошибок на всех уровнях
- Маппинг полей в различных форматах
- Производительность импорта больших файлов
- Интеграция фронтенда и бэкенда

### 4. Тестовые фикстуры (`tests/fixtures/`)
Утилиты и помощники для тестирования:
- Создание тестовых APKG файлов
- Измерение производительности
- Вспомогательные функции

## Запуск тестов

### Все тесты:
```bash
pytest tests/
```

### Конкретный тип тестов:
```bash
# Только юнит-тесты
pytest tests/unit/

# Только интеграционные тесты  
pytest tests/integration/

# Только E2E тесты
pytest tests/e2e/
```

### Конкретный файл тестов:
```bash
pytest tests/unit/test_apkg_parser_unit.py
```

### С отчётом о покрытии:
```bash
pytest tests/ --cov=app --cov-report=html
```

## Тестовые данные

### Тестовый APKG файл:
`cards_file/TOEFL__.apkg` (78MB, 4127 карточек)

### Создание тестовых APKG файлов:
Используйте фикстуру `sample_apkg_content` из `conftest.py` для создания тестовых файлов в памяти.

## Примечания

### Зависимости тестов:
- `pytest`: Фреймворк тестирования
- `pytest-asyncio`: Для асинхронных тестов
- `pytest-mock`: Для мокинга
- `ruff`: Для проверки стиля кода (запускать отдельно)

### Конфигурация тестов:
- Все тесты должны быть независимыми
- Не полагаться на внешние сервисы
- Использовать моки для зависимостей
- Очищать тестовые данные после выполнения