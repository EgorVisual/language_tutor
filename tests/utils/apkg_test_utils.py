"""Common utilities for APKG import testing"""

import os
import tempfile
import zipfile
import sqlite3
import json
from typing import List, Dict, Any


def create_test_apkg_file(
    notes: List[Dict[str, Any]], 
    include_media: bool = False,
    filename: str = "test.apkg"
) -> bytes:
    """
    Create a test APKG file in memory.
    
    Args:
        notes: List of note dictionaries with 'fields' key
        include_media: Whether to include media file
        filename: Output filename
        
    Returns:
        APKG file content as bytes
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create SQLite database
        db_path = os.path.join(tmpdir, 'collection.anki2')
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Create Anki tables
        cursor.execute("""
            CREATE TABLE notes (
                id INTEGER PRIMARY KEY,
                guid TEXT,
                mid INTEGER,
                mod INTEGER,
                usn INTEGER,
                tags TEXT,
                flds TEXT,
                sfld INTEGER,
                csum INTEGER,
                flags INTEGER,
                data TEXT
            )
        """)
        
        cursor.execute("""
            CREATE TABLE cards (
                id INTEGER PRIMARY KEY,
                nid INTEGER,
                did INTEGER,
                ord INTEGER,
                mod INTEGER,
                usn INTEGER,
                type INTEGER,
                queue INTEGER,
                due INTEGER,
                ivl INTEGER,
                factor INTEGER,
                reps INTEGER,
                lapses INTEGER,
                left INTEGER,
                odue INTEGER,
                odid INTEGER,
                flags INTEGER,
                data TEXT
            )
        """)
        
        cursor.execute("""
            CREATE TABLE col (
                id INTEGER PRIMARY KEY,
                crt INTEGER,
                mod INTEGER,
                scm INTEGER,
                ver INTEGER,
                dty INTEGER,
                usn INTEGER,
                ls INTEGER,
                conf TEXT,
                models TEXT,
                decks TEXT,
                dconf TEXT,
                tags TEXT
            )
        """)
        
        # Insert configuration
        config = {
            "id": 1,
            "crt": 1234567890,
            "mod": 1234567890,
            "scm": 1234567890,
            "ver": 11,
            "dty": 0,
            "usn": 0,
            "ls": 0,
            "conf": "{}",
            "models": "{}",
            "decks": "{}",
            "dconf": "{}",
            "tags": "{}"
        }
        
        cursor.execute("""
            INSERT INTO col (id, crt, mod, scm, ver, dty, usn, ls, conf, models, decks, dconf, tags)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, tuple(config.values()))
        
        # Insert notes
        for i, note in enumerate(notes, 1):
            fields = note.get('fields', [])
            flds = "\x1f".join(fields)
            
            cursor.execute(
                "INSERT INTO notes (flds) VALUES (?)",
                (flds,)
            )
            
            note_id = cursor.lastrowid
            
            # Insert card for note
            cursor.execute("""
                INSERT INTO cards (nid, did, ord, mod, usn, type, queue, due, ivl, factor, reps, lapses)
                VALUES (?, 1, 0, 0, 0, 0, 0, 0, 0, 2.5, 0, 0)
            """, (note_id,))
        
        conn.commit()
        conn.close()
        
        # Create ZIP file
        apkg_path = os.path.join(tmpdir, filename)
        with zipfile.ZipFile(apkg_path, 'w') as z:
            z.write(db_path, 'collection.anki2')
            
            if include_media:
                media_data = {}
                z.writestr('media', json.dumps(media_data))
        
        # Read content
        with open(apkg_path, 'rb') as f:
            content = f.read()
        
        return content


def create_toefl_apkg(num_cards: int = -1) -> bytes:
    """
    Create a TOEFL format APKG file.
    
    Args:
        num_cards: Number of cards to create (-1 for random 1-10)
        
    Returns:
        APKG file content as bytes
    """
    if num_cards < 0:
        import random
        num_cards = random.randint(1, 10)
    
    notes = []
    for i in range(num_cards):
        notes.append({
            'fields': [
                f"word_{i}",  # 0: front
                f"[pronunciation_{i}]",  # 1: pronunciation
                f"[sound:sound_{i}.mp3]",  # 2: sound
                f"definition for word_{i}",  # 3: back/definition
                f"Example sentence for word_{i}.",  # 4: example
                f"Translation {i}",  # 5: translation
                "", "", "", "", "", "", "", "", ""  # remaining empty fields
            ]
        })
    
    return create_test_apkg_file(notes)


def create_basic_apkg(num_cards: int = -1) -> bytes:
    """
    Create a basic format APKG file.
    
    Args:
        num_cards: Number of cards to create (-1 for random 1-10)
        
    Returns:
        APKG file content as bytes
    """
    if num_cards < 0:
        import random
        num_cards = random.randint(1, 10)
    
    notes = []
    for i in range(num_cards):
        notes.append({
            'fields': [
                f"word_{i}",
                f"Definition with spaces for word {i}",
                f"Example: This is word_{i} in a sentence."
            ]
        })
    
    return create_test_apkg_file(notes)


def create_invalid_apkg() -> bytes:
    """
    Create an invalid APKG file (not a valid ZIP).
    
    Returns:
        Invalid APKG content as bytes
    """
    return b"This is not a valid ZIP file"


def create_empty_apkg() -> bytes:
    """
    Create an empty APKG file (valid ZIP but no database).
    
    Returns:
        Empty APKG content as bytes
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        apkg_path = os.path.join(tmpdir, 'empty.apkg')
        with zipfile.ZipFile(apkg_path, 'w') as z:
            z.writestr('test.txt', 'empty')
        
        with open(apkg_path, 'rb') as f:
            content = f.read()
        
        return content


def create_large_apkbrowser(size_mb: int) -> bytes:
    """
    Create a large APKG file for performance testing.
    
    Args:
        size_mb: Size in megabytes
        
    Returns:
        APKG file content as bytes
    """
    # Create a minimal valid APKG
    base_content = create_toefl_apkg(1)
    
    # Pad with zeros to reach desired size
    padding_size = (size_mb * 1024 * 1024) - len(base_content)
    if padding_size > 0:
        return base_content + b"\0" * padding_size
    else:
        return base_content