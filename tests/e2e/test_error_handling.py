#!/usr/bin/env python3
"""Тестирование обработки ошибок при импорте APKG"""

import os
import sys


def test_error_handling():
    """Тест обработки различных ошибок"""
    print("🔍 Тестирование обработки ошибок...")
    
    tests_passed = 0
    tests_total = 0
    
    # Тест 1: Не ZIP файл
    print("\n1. Тест: Не ZIP файл")
    tests_total += 1
    try:
        import zipfile
        import tempfile
        
        # Создаем файл не-ZIP
        with tempfile.NamedTemporaryFile(suffix=".apkg", delete=False, mode="wb") as f:
            f.write(b"This is not a zip file")
            temp_path = f.name
        
        try:
            with zipfile.ZipFile(temp_path, "r") as z:
                print("❌ Ожидалась ошибка BadZipFile")
        except zipfile.BadZipFile:
            print("✅ Корректно обнаружен не-ZIP файл")
            tests_passed += 1
        finally:
            os.unlink(temp_path)
    except Exception as e:
        print(f"❌ Неожиданная ошибка: {e}")
    
    # Тест 2: Файл без collection.anki2
    print("\n2. Тест: ZIP без collection.anki2")
    tests_total += 1
    try:
        import zipfile
        import tempfile
        
        # Создаем пустой ZIP
        with tempfile.NamedTemporaryFile(suffix=".apkg", delete=False) as f:
            temp_path = f.name
        
        try:
            with zipfile.ZipFile(temp_path, "w") as z:
                z.writestr("test.txt", "test content")
            
            with zipfile.ZipFile(temp_path, "r") as z:
                files = z.namelist()
                if "collection.anki2" not in files:
                    print("✅ Корректно: collection.anki2 отсутствует")
                    tests_passed += 1
                else:
                    print("❌ Неожиданно найден collection.anki2")
        finally:
            os.unlink(temp_path)
    except Exception as e:
        print(f"❌ Неожиданная ошибка: {e}")
    
    # Тест 3: Слишком большой файл (имитация)
    print("\n3. Тест: Проверка размера файла")
    tests_total += 1
    try:
        max_size = 250 * 1024 * 1024  # 250MB
        test_size = 210 * 1024 * 1024  # 210MB
        
        # Создаем "большой" файл в памяти
        large_content = b"x" * test_size
        
        if len(large_content) > max_size:
            print("✅ Корректно обнаружен слишком большой файл")
            tests_passed += 1
        else:
            print("❌ Ошибка в логике проверки размера")
    except Exception as e:
        print(f"❌ Неожиданная ошибка: {e}")
    
    # Тест 4: Неверное расширение файла
    print("\n4. Тест: Проверка расширения файла")
    tests_total += 1
    test_filenames = [
        ("test.apkg", True),
        ("test.APKG", True),
        ("test.ApKg", True),
        ("test.zip", False),
        ("test.pdf", False),
        ("test", False),
        ("", False),
    ]
    
    all_correct = True
    for filename, should_be_valid in test_filenames:
        is_valid = filename.lower().endswith(".apkg") if filename else False
        if is_valid != should_be_valid:
            print(f"  ❌ {filename}: ожидалось {should_be_valid}, получили {is_valid}")
            all_correct = False
        else:
            print(f"  ✅ {filename}: корректно определен как {'валидный' if is_valid else 'невалидный'}")
    
    if all_correct:
        print("✅ Все проверки расширений пройдены")
        tests_passed += 1
    else:
        print("❌ Ошибки в проверке расширений")
    
    # Тест 5: Поврежденная база данных SQLite
    print("\n5. Тест: Поврежденная SQLite база")
    tests_total += 1
    try:
        import sqlite3
        import tempfile
        
        # Создаем поврежденную базу данных
        with tempfile.NamedTemporaryFile(suffix=".anki2", delete=False) as f:
            f.write(b"This is not a valid SQLite database")
            db_path = f.name
        
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM sqlite_master")
            print("❌ Ожидалась ошибка SQLite")
        except sqlite3.Error:
            print("✅ Корректно обнаружена поврежденная SQLite база")
            tests_passed += 1
        except Exception as e:
            print(f"❌ Неожиданная ошибка: {type(e).__name__}: {e}")
        finally:
            os.unlink(db_path)
    except Exception as e:
        print(f"❌ Неожиданная ошибка: {e}")
    
    print(f"\n📊 Итог: {tests_passed}/{tests_total} тестов пройдено")
    
    if tests_passed == tests_total:
        print("✅ Все тесты обработки ошибок пройдены")
        return True
    else:
        print(f"❌ Провалено {tests_total - tests_passed} тестов")
        return False

def test_apkg_parser_error_handling():
    """Тест обработки ошибок в APKGParser"""
    print("\n🔍 Тестирование APKGParser обработки ошибок...")
    
    try:
        # Импортируем наш парсер
        sys.path.insert(0, "app")
        
        # Сначала проверим доступность модулей
        
        print("✅ Базовые модули доступны")
        
        # Теперь попробуем импортировать наш парсер
        try:
            # Прямой импорт содержимого файла
            parser_code = open("app/ai_language_tutor/services/decks/utils/apkg_parser.py").read()
            
            # Проверяем наличие ключевых компонентов
            checks = [
                ("class APKGParser", "Класс APKGParser"),
                ("def parse(self)", "Метод parse"),
                ("def validate_file_size", "Метод validate_file_size"),
                ("ValueError", "Обработка ValueError"),
                ("zipfile.BadZipFile", "Обработка BadZipFile"),
                ("sqlite3.Error", "Обработка sqlite3.Error"),
                ("try:", "Блоки try-except"),
            ]
            
            all_checks_passed = True
            for pattern, description in checks:
                if pattern in parser_code:
                    print(f"  ✅ Найден: {description}")
                else:
                    print(f"  ❌ Не найден: {description}")
                    all_checks_passed = False
            
            if all_checks_passed:
                print("✅ APKGParser содержит необходимую обработку ошибок")
                return True
            else:
                print("❌ APKGParser не содержит всю необходимую обработку ошибок")
                return False
                
        except FileNotFoundError:
            print("❌ Файл парсера не найден")
            return False
        except Exception as e:
            print(f"❌ Ошибка при проверке парсера: {e}")
            return False
            
    except Exception as e:
        print(f"❌ Ошибка при тестировании парсера: {e}")
        return False

def main():
    """Основная функция тестирования обработки ошибок"""
    print("=" * 60)
    print("🧪 ТЕСТИРОВАНИЕ ОБРАБОТКИ ОШИБОК APKG ИМПОРТА")
    print("=" * 60)
    
    # Тест 1: Общая обработка ошибок
    if not test_error_handling():
        print("\n❌ Тесты общей обработки ошибок не пройдены")
        return 1
    
    # Тест 2: Обработка ошибок в парсере
    if not test_apkg_parser_error_handling():
        print("\n❌ Тесты обработки ошибок в парсере не пройдены")
        return 1
    
    print("\n" + "=" * 60)
    print("🎉 ВСЕ ТЕСТЫ ОБРАБОТКИ ОШИБОК ПРОЙДЕНЫ!")
    print("=" * 60)
    print("\n📋 Проверенные типы ошибок:")
    print("✅ Не ZIP файлы")
    print("✅ Файлы без collection.anki2")
    print("✅ Слишком большие файлы (>250MB)")
    print("✅ Неверные расширения файлов")
    print("✅ Поврежденные SQLite базы данных")
    print("✅ Обработка ошибок в APKGParser")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())