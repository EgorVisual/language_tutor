#!/usr/bin/env python3
"""Простой тест производительности импорта APKG файлов"""

import os
import sys
import time
import shutil
import sqlite3
import zipfile
import tempfile


print("=" * 60)
print("🧪 ОЦЕНКА ПРОИЗВОДИТЕЛЬНОСТИ ИМПОРТА")
print("=" * 60)

test_file = "cards_file/TOEFL__.apkg"

if not os.path.exists(test_file):
    print("❌ Тестовый файл не найден")
    sys.exit(1)

print(f"📁 Файл: {test_file}")
print(f"📊 Размер: {os.path.getsize(test_file) / 1024 / 1024:.1f} MB")

# Тест парсинга небольшого количества карточек
print("\n🔍 Тест парсинга 100 карточек...")

temp_dir = tempfile.mkdtemp()
tmp_path = os.path.join(temp_dir, "test.apkg")
shutil.copy2(test_file, tmp_path)

try:
    start_time = time.time()
    
    with zipfile.ZipFile(tmp_path, "r") as z:
        with z.open("collection.anki2") as f:
            db_data = f.read()
    
    db_path = os.path.join(temp_dir, "collection.anki2")
    with open(db_path, "wb") as db_file:
        db_file.write(db_data)
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    cursor.execute("SELECT flds FROM notes LIMIT 100")
    notes = cursor.fetchall()
    
    parse_start = time.time()
    
    parsed = 0
    for flds, in notes:
        fields = flds.split("\x1f")
        if len(fields) >= 15:  # TOEFL формат
            word = fields[0][:50] if fields[0] else ""
            definition = fields[3][:100] if len(fields) > 3 else ""
            example = fields[4][:100] if len(fields) > 4 else ""
            parsed += 1
    
    parse_time = time.time() - parse_start
    total_time = time.time() - start_time
    
    cursor.execute("SELECT COUNT(*) FROM notes")
    total_notes = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM cards")
    total_cards = cursor.fetchone()[0]
    
    conn.close()
    
    print("📊 Данные файла:")
    print(f"  • Заметок: {total_notes}")
    print(f"  • Карточек: {total_cards}")
    print(f"  • Отношение карточек/заметок: {total_cards/total_notes:.1f}")
    
    print("\n⏱️ Время парсинга:")
    print(f"  • 100 карточек: {parse_time:.3f} сек")
    print(f"  • Скорость: {100/parse_time:.0f} карточек/сек")
    print(f"  • Всего времени (с IO): {total_time:.3f} сек")
    
    # Оценка для всех карточек
    estimated_full_parse = total_notes * parse_time / 100
    print(f"\n📈 Оценка для всех {total_notes} карточек:")
    print(f"  • Время парсинга: ~{estimated_full_parse:.1f} сек")
    print(f"  • Общее время (с IO): ~{estimated_full_parse + 2:.1f} сек")
    
    if estimated_full_parse > 30:
        print("  ⚠️ Длительное выполнение (>30 секунд)")
        print("  💡 Рекомендация: асинхронная обработка с прогресс-баром")
    else:
        print("  ✅ Время выполнения приемлемо")
    
    print("\n✅ Тест производительности завершен")
    
finally:
    shutil.rmtree(temp_dir)
