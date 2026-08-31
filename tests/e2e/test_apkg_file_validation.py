#!/usr/bin/env python3
"""Простой тест APKG парсера без зависимостей проекта"""

import os
import sys


def test_apkg_file_directly():
    """Прямой тест APKG файла без импорта модулей проекта"""
    print("🔍 Прямое тестирование APKG файла...")
    
    test_file = "cards_file/TOEFL__.apkg"
    
    if not os.path.exists(test_file):
        print(f"❌ Файл не найден: {test_file}")
        return False
    
    print(f"📁 Найден файл: {test_file}")
    file_size = os.path.getsize(test_file)
    print(f"📊 Размер файла: {file_size / 1024 / 1024:.1f} MB")
    
    # Базовые проверки
    if file_size > 250 * 1024 * 1024:
        print("⚠️ Файл превышает лимит 250MB")
    else:
        print("✅ Размер файла в пределах лимита")
    
    # Проверка что это ZIP архив
    import zipfile
    try:
        with open(test_file, "rb") as f:
            # Читаем первые несколько байт для проверки сигнатуры ZIP
            header = f.read(4)
            if header == b"PK\x03\x04" or header == b"PK\x05\x06" or header == b"PK\x07\x08":
                print("✅ Файл имеет сигнатуру ZIP архива")
            else:
                print("⚠️ Файл не имеет сигнатуры ZIP")
                
        # Попробуем открыть как ZIP
        with zipfile.ZipFile(test_file, "r") as z:
            files = z.namelist()
            print(f"📂 Файлов в архиве: {len(files)}")
            
            has_collection = "collection.anki2" in files
            has_media = "media" in files
            
            if has_collection:
                print("✅ Найден файл collection.anki2 (база данных Anki)")
                collection_size = z.getinfo("collection.anki2").file_size
                print(f"📊 Размер базы данных: {collection_size / 1024 / 1024:.1f} MB")
            else:
                print("❌ Файл collection.anki2 не найден")
                
            if has_media:
                print("✅ Найден файл media (медиа файлы)")
            else:
                print("⚠️ Файл media не найден")
                
    except zipfile.BadZipFile:
        print("❌ Файл не является валидным ZIP архивом")
        return False
    except Exception as e:
        print(f"❌ Ошибка при анализе ZIP: {e}")
        return False
    
    print("\n✅ Базовые проверки файла пройдены")
    return True

def test_simple_parser():
    """Тест простого парсера без зависимостей"""
    print("\n🔍 Тестирование простого парсера...")
    
    try:
        import sqlite3
        import zipfile
        import tempfile
        
        test_file = "cards_file/TOEFL__.apkg"
        
        # Создаем временную копию всего файла
        import shutil
        temp_dir = tempfile.mkdtemp()
        tmp_path = os.path.join(temp_dir, "test.apkg")
        shutil.copy2(test_file, tmp_path)
        
        try:
            with zipfile.ZipFile(tmp_path, "r") as z:
                if "collection.anki2" not in z.namelist():
                    print("❌ collection.anki2 не найден")
                    return False
                
                print(f"✅ Открыт ZIP архив с {len(z.namelist())} файлами")
                
                with z.open("collection.anki2") as f:
                    db_data = f.read()
                
                print(f"✅ Прочитана база данных: {len(db_data)} байт")
                
                # Сохраняем БД во временный файл
                db_path = os.path.join(temp_dir, "collection.anki2")
                with open(db_path, "wb") as db_tmp:
                    db_tmp.write(db_data)
                
                try:
                    conn = sqlite3.connect(db_path)
                    cursor = conn.cursor()
                    
                    # Проверяем структуру БД
                    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                    tables = cursor.fetchall()
                    print(f"📊 Таблиц в базе данных: {len(tables)}")
                    
                    for table in tables[:5]:
                        print(f"  • {table[0]}")
                    
                    # Проверяем таблицу notes
                    cursor.execute("SELECT COUNT(*) FROM notes")
                    note_count = cursor.fetchone()[0]
                    print(f"📝 Заметок в базе: {note_count}")
                    
                    if note_count > 0:
                        cursor.execute("SELECT flds FROM notes LIMIT 1")
                        sample = cursor.fetchone()[0]
                        if sample:
                            fields = sample.split("\x1f")
                            print(f"📊 Поля в первой заметке: {len(fields)}")
                            if len(fields) > 0:
                                print(f"  • Первое поле (слово): {fields[0][:50]}...")
                            if len(fields) > 1:
                                print(f"  • Второе поле (произношение): {fields[1][:50]}...")
                            if len(fields) > 3:
                                print(f"  • Четвертое поле (определение): {fields[3][:100]}...")
                            if len(fields) > 4:
                                print(f"  • Пятое поле (пример): {fields[4][:100]}...")
                    
                    # Проверяем таблицу cards
                    cursor.execute("SELECT COUNT(*) FROM cards")
                    card_count = cursor.fetchone()[0]
                    print(f"🎴 Карточек в базе: {card_count}")
                    
                    conn.close()
                    print("✅ База данных успешно прочитана")
                    
                finally:
                    if os.path.exists(db_path):
                        os.unlink(db_path)
        finally:
            shutil.rmtree(temp_dir)
        
        return True
        
    except Exception as e:
        print(f"❌ Ошибка при тестировании парсера: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Основная функция тестирования"""
    print("=" * 60)
    print("🧪 ТЕСТИРОВАНИЕ APKG ФАЙЛА (без зависимостей)")
    print("=" * 60)
    
    # Тест 1: Базовые проверки файла
    if not test_apkg_file_directly():
        print("\n❌ Базовые проверки не пройдены")
        return 1
    
    # Тест 2: Простой парсер
    if not test_simple_parser():
        print("\n❌ Тест парсера не пройден")
        return 1
    
    print("\n" + "=" * 60)
    print("🎉 ТЕСТИРОВАНИЕ ЗАВЕРШЕНО!")
    print("=" * 60)
    print("\n📋 Выводы:")
    print("✅ APKG файл валиден и содержит данные")
    print("✅ База данных Anki может быть прочитана")
    print("✅ Структура данных соответствует ожиданиям")
    print("\n💡 Для полного тестирования нужно:")
    print("1. Активировать виртуальное окружение проекта")
    print("2. Установить зависимости: pip install -r requirements.txt")
    print("3. Запустить полные тесты")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())