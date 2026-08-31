#!/usr/bin/env python3
"""Сравнение дельта-спецификации и основной спецификации"""

import sys
import os

def read_file(path):
    with open(path, 'r', encoding='utf-8') as f:
        return f.read()

def compare_specs():
    delta_path = "openspec/changes/add-apkg-import/specs/decks/apkg-import/spec.md"
    main_path = "openspec/specs/decks/apkg-import/spec.md"
    
    if not os.path.exists(delta_path):
        print(f"❌ Дельта-спецификация не найдена: {delta_path}")
        return False
    
    if not os.path.exists(main_path):
        print(f"❌ Основная спецификация не найдена: {main_path}")
        return False
    
    delta_content = read_file(delta_path)
    main_content = read_file(main_path)
    
    print("📊 СРАВНЕНИЕ СПЕЦИФИКАЦИЙ")
    print("=" * 60)
    
    # Проверяем Purpose
    delta_has_purpose = "## Purpose" in delta_content
    main_has_purpose = "## Purpose" in main_content
    
    print(f"✓ Purpose: {'Есть в дельте' if delta_has_purpose else 'Нет в дельте'} → {'Есть в основной' if main_has_purpose else 'Нет в основной'}")
    
    # Проверяем требования
    delta_requirements = delta_content.count("### Requirement:")
    main_requirements = main_content.count("### Requirement:")
    
    print(f"✓ Требований: {delta_requirements} в дельте → {main_requirements} в основной")
    
    # Проверяем сценарии
    delta_scenarios = delta_content.count("#### Scenario:")
    main_scenarios = main_content.count("#### Scenario:")
    
    print(f"✓ Сценариев: {delta_scenarios} в дельте → {main_scenarios} в основной")
    
    # Проверяем ключевое содержимое
    print("\n🔍 Ключевое содержание:")
    
    # Проверяем наличие ключевых требований
    key_requirements = [
        "Импорт APKG файлов в существующую колоду",
        "Базовый маппинг полей APKG", 
        "UI для импорта APKG файлов",
        "Ограничения и безопасность импорта",
        "Статистика и результаты импорта"
    ]
    
    for req in key_requirements:
        delta_has = req in delta_content
        main_has = req in main_content
        status = "✅" if delta_has and main_has else "❌"
        print(f"  {status} Требование '{req}': {'✓' if delta_has else '✗'} → {'✓' if main_has else '✗'}")
    
    # Проверяем наличие ключевых сценариев
    print("\n🔍 Ключевые сценарии:")
    key_scenarios = [
        "Успешный импорт APKG файла",
        "Импорт с обработкой ошибок",
        "Игнорирование дубликатов",
        "Маппинг стандартных полей TOEFL колоды",
        "Ограничение размера файла"
    ]
    
    for scen in key_scenarios:
        delta_has = scen in delta_content
        main_has = scen in main_content
        status = "✅" if delta_has and main_has else "❌"
        print(f"  {status} Сценарий '{scen}': {'✓' if delta_has else '✗'} → {'✓' if main_has else '✗'}")
    
    print("\n" + "=" * 60)
    
    if delta_requirements == main_requirements and delta_scenarios == main_scenarios:
        print("✅ Дельта-спецификация полностью синхронизирована с основной!")
        return True
    else:
        print("⚠️  Есть различия между дельтой и основной спецификацией")
        print(f"   Требований: {delta_requirements} vs {main_requirements}")
        print(f"   Сценариев: {delta_scenarios} vs {main_scenarios}")
        return False

if __name__ == "__main__":
    success = compare_specs()
    sys.exit(0 if success else 1)