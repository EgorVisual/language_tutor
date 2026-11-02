"""Pytest configuration and fixtures for API, service and APKG import tests"""

import os
from types import SimpleNamespace
import sqlite3
import zipfile
import tempfile
from unittest.mock import Mock
from collections.abc import Callable, Iterator, Generator

import pytest
from fastapi import FastAPI
from sqlalchemy import create_engine
from core.database import Base
from sqlalchemy.pool import StaticPool
from sqlalchemy.engine import Engine
from core.dependecies.auth import get_current_user
import ai_language_tutor.domain.models  # noqa: F401  (register ORM models on Base.metadata)
from ai_language_tutor.services.cards.service import CardService
from ai_language_tutor.services.decks.service import DeckService


@pytest.fixture
def db_engine() -> Generator[Engine, None, None]:
    """In-memory SQLite engine with the full ORM schema created.

    Uses a single shared connection so the schema survives across the worker
    thread used by ``TestClient``.
    """
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def fake_user() -> SimpleNamespace:
    """Lightweight stand-in for an authenticated user."""
    return SimpleNamespace(id="user-1", email="user@example.com", support_language="ru")


@pytest.fixture
def auth_client_factory(fake_user: SimpleNamespace) -> Callable[[FastAPI], object]:
    """Return a factory that builds a TestClient with auth dependency overridden."""
    from fastapi.testclient import TestClient

    def build(app: FastAPI) -> TestClient:
        app.dependency_overrides[get_current_user] = lambda: fake_user
        return TestClient(app)

    return build


@pytest.fixture
def sample_apkg_content() -> Iterator[bytes]:
    """Create sample APKG file content for testing"""
    # Create a temporary directory
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create SQLite database
        db_path = os.path.join(tmpdir, "collection.anki2")
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # Create tables
        cursor.execute("""
            CREATE TABLE notes (
                id INTEGER PRIMARY KEY,
                flds TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE cards (
                id INTEGER PRIMARY KEY,
                nid INTEGER
            )
        """)

        cursor.execute("""
            CREATE TABLE col (
                id INTEGER PRIMARY KEY,
                crt INTEGER
            )
        """)

        # Insert test data
        # TOEFL format: 15 fields
        fields = [
            "word",  # 0: front
            "[pronunciation]",  # 1: pronunciation
            "[sound:sound.mp3]",  # 2: sound
            "definition",  # 3: back/definition
            "example sentence",  # 4: example
            "translation",  # 5: translation
            "",
            "",
            "",
            "",
            "",
            "",
            "",
            "",
            "",  # remaining empty fields
        ]
        flds = "\x1f".join(fields)

        cursor.execute("INSERT INTO notes (flds) VALUES (?)", (flds,))
        cursor.execute("INSERT INTO cards (nid) VALUES (1)")
        cursor.execute("INSERT INTO col (crt) VALUES (1234567890)")

        conn.commit()
        conn.close()

        # Create ZIP file
        apkg_path = os.path.join(tmpdir, "test.apkg")
        with zipfile.ZipFile(apkg_path, "w") as z:
            z.write(db_path, "collection.anki2")
            z.writestr("media", "{}")

        # Read content
        with open(apkg_path, "rb") as f:
            content = f.read()

        yield content


@pytest.fixture
def mock_deck_service() -> Mock:
    """Mock DeckService for testing"""
    service = Mock(spec=DeckService)
    service.list_decks.return_value = []
    service.create_deck.return_value = {"id": 1, "name": "Test Deck"}
    service.rename_deck.return_value = True
    service.delete_deck.return_value = True
    return service


@pytest.fixture
def mock_card_service() -> Mock:
    """Mock CardService for testing"""
    service = Mock(spec=CardService)
    service.create_card.return_value = {"id": 1}
    service.update_card.return_value = True
    service.delete_card.return_value = True
    service.get_due_cards.return_value = []
    service.record_review.return_value = {"success": True}
    return service


@pytest.fixture
def mock_apkg_parser() -> Mock:
    """Mock APKGParser for testing"""
    parser = Mock()
    parser.parse.return_value = [Mock(front="word", back="definition", example="example sentence", raw_fields=[])]
    parser.get_apkg_info.return_value = {"is_valid": True, "has_media": False, "file_count": 2}
    return parser
