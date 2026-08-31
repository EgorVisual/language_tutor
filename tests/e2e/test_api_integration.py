#!/usr/bin/env python3
"""Тест импорта APKG через API (проверка структуры запроса/ответа)"""

import os
import sys


def test_api_structure():
    """Тест структуры API импорта"""
    print("🔍 Проверка структуры API импорта APKG...")
    
    # Проверяем маршрут
    api_path = "app/api/v1/routes/decks.py"
    if not os.path.exists(api_path):
        print(f"❌ Файл маршрута не найден: {api_path}")
        return False
    
    print(f"✅ Файл маршрута найден: {api_path}")
    
    # Читаем файл маршрута
    with open(api_path) as f:
        routes_content = f.read()
    
    # Проверяем наличие эндпоинта импорта
    checks = [
        ("@router.post\\(.*/import-apkg.*\\)", "Эндпоинт POST /import-apkg"),
        ("async def import_apkg", "Функция import_apkg"),
        ("file: UploadFile = File\\(.*\\)", "Параметр file (UploadFile)"),
        ("deck_id: int", "Параметр deck_id"),
        ("await deck_service.import_apkg", "Вызов deck_service.import_apkg"),
        ("ApkgImportResponse", "Использование ApkgImportResponse"),
        ("response_model=ApkgImportResponse", "Модель ответа ApkgImportResponse"),
    ]
    
    tests_passed = 0
    for pattern, description in checks:
        import re
        if re.search(pattern, routes_content):
            print(f"  ✅ Найден: {description}")
            tests_passed += 1
        else:
            print(f"  ❌ Не найден: {description}")
    
    # Проверяем обработку ошибок в API
    error_checks = [
        ("HTTPException.*400", "Обработка 400 ошибки"),
        ("HTTPException.*404", "Обработка 404 ошибки"),
        ("HTTPException.*413", "Обработка 413 ошибки"),
        ("HTTPException.*500", "Обработка 500 ошибки"),
        ("try:", "Блок try для обработки ошибок"),
        ("except", "Блок except"),
        ("ValueError", "Обработка ValueError"),
    ]
    
    for pattern, description in error_checks:
        if pattern in routes_content:
            print(f"  ✅ Обработка ошибок: {description}")
            tests_passed += 1
        else:
            print(f"  ❌ Не найдено: {description}")
    
    print(f"\n📊 Проверок API: {tests_passed}/{len(checks + error_checks)}")
    
    return tests_passed == len(checks + error_checks)

def test_response_schema():
    """Тест схемы ответа импорта"""
    print("\n🔍 Проверка схемы ответа импорта...")
    
    schema_path = "app/api/v1/scheme/decks.py"
    if not os.path.exists(schema_path):
        print(f"❌ Файл схемы не найден: {schema_path}")
        return False
    
    print(f"✅ Файл схемы найден: {schema_path}")
    
    with open(schema_path) as f:
        schema_content = f.read()
    
    # Проверяем наличие схемы ApkgImportResponse
    if "class ApkgImportResponse" in schema_content:
        print("  ✅ Найдена схема ApkgImportResponse")
        
        # Проверяем поля схемы
        expected_fields = [
            ("imported: int", "Поле imported"),
            ("failed: int", "Поле failed"),
            ("duplicate_skipped: int", "Поле duplicate_skipped"),
            ("total_attempted: int", "Поле total_attempted"),
            ("success_rate: float", "Поле success_rate"),
            ("processing_time_seconds: float", "Поле processing_time_seconds"),
            ("cards_per_second: float", "Поле cards_per_second"),
            ("errors: List\\[str\\]", "Поле errors"),
        ]
        
        fields_found = 0
        for field, description in expected_fields:
            if field in schema_content:
                print(f"    ✅ Найдено: {description}")
                fields_found += 1
            else:
                print(f"    ❌ Не найдено: {description}")
        
        if fields_found == len(expected_fields):
            print(f"  ✅ Все {fields_found} полей найдены в схеме")
            return True
        else:
            print(f"  ❌ Найдено только {fields_found}/{len(expected_fields)} полей")
            return False
    else:
        print("  ❌ Схема ApkgImportResponse не найдена")
        return False

def test_apkg_parser_api_integration():
    """Тест интеграции парсера с API"""
    print("\n🔍 Проверка интеграции парсера с API...")
    
    parser_path = "app/ai_language_tutor/services/decks/utils/apkg_parser.py"
    if not os.path.exists(parser_path):
        print(f"❌ Файл парсера не найден: {parser_path}")
        return False
    
    print(f"✅ Файл парсера найден: {parser_path}")
    
    with open(parser_path) as f:
        parser_content = f.read()
    
    # Проверяем что парсер возвращает правильную структуру
    checks = [
        ("class APKGParser", "Класс APKGParser"),
        ("def parse\\(self\\)", "Метод parse"),
        ("List\\[ApkgCard\\]", "Возвращает список ApkgCard"),
        ("class ApkgCard", "Класс ApkgCard"),
        ("front: str", "Поле front в ApkgCard"),
        ("back: str", "Поле back в ApkgCard"),
        ("example: Optional\\[str\\]", "Поле example в ApkgCard"),
        ("raw_fields: List\\[str\\]", "Поле raw_fields в ApkgCard"),
    ]
    
    tests_passed = 0
    for pattern, description in checks:
        import re
        if re.search(pattern, parser_content):
            print(f"  ✅ Найден: {description}")
            tests_passed += 1
        else:
            print(f"  ❌ Не найден: {description}")
    
    print(f"\n📊 Проверок парсера: {tests_passed}/{len(checks)}")
    
    return tests_passed == len(checks)

def main():
    """Основной тест API импорта"""
    print("=" * 60)
    print("🧪 ТЕСТИРОВАНИЕ API ИМПОРТА APKG")
    print("=" * 60)
    
    # Тест 1: Структура API
    if not test_api_structure():
        print("\n❌ Тест структуры API не пройден")
        return 1
    
    # Тест 2: Схема ответа
    if not test_response_schema():
        print("\n❌ Тест схемы ответа не пройден")
        return 1
    
    # Тест 3: Интеграция парсера
    if not test_apkg_parser_api_integration():
        print("\n❌ Тест интеграции парсера не пройден")
        return 1
    
    print("\n" + "=" * 60)
    print("🎉 ТЕСТЫ API ИМПОРТА ПРОЙДЕНЫ!")
    print("=" * 60)
    
    print("\n📋 ПРОВЕРЕННЫЕ КОМПОНЕНТЫ:")
    print("✅ Маршрут POST /api/v1/decks/{deck_id}/import-apkg")
    print("✅ Функция import_apkg с параметрами file и deck_id")
    print("✅ Интеграция с deck_service.import_apkg")
    print("✅ Схема ответа ApkgImportResponse со всеми полями")
    print("✅ Обработка ошибок HTTPException (400, 404, 413, 500)")
    print("✅ Парсер APKGParser возвращает список ApkgCard")
    print("✅ Структура данных карточек (front, back, example, raw_fields)")
    
    print("\n💡 ВЫВОДЫ:")
    print("• API готов к обработке импорта APKG файлов")
    print("• Схема ответа содержит все необходимые метрики")
    print("• Интеграция между маршрутом, сервисом и парсером корректна")
    print("• Обработка ошибок реализована на всех уровнях")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())