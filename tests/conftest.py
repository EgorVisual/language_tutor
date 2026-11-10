"""Pytest configuration and fixtures for API, service and APKG import tests"""

import os
from types import SimpleNamespace
import sqlite3
import zipfile
import tempfile
from collections.abc import Callable, Iterator, AsyncIterator

from httpx import AsyncClient, ASGITransport
import pytest
from fastapi import FastAPI
from core.database import Base
from sqlalchemy.pool import StaticPool
from core.dependecies.auth import get_current_user
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
import ai_language_tutor.domain  # noqa: F401  (register ORM models on Base.metadata)


@pytest.fixture
async def db_engine() -> AsyncIterator[AsyncEngine]:
    """In-memory async SQLite engine with the full ORM schema created."""
    engine = create_async_engine("sqlite+aiosqlite://", poolclass=StaticPool)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest.fixture
def session_maker(db_engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(db_engine, expire_on_commit=False)


@pytest.fixture
async def db_session(session_maker: async_sessionmaker[AsyncSession]) -> AsyncIterator[AsyncSession]:
    async with session_maker() as session:
        yield session


@pytest.fixture
def fake_user() -> SimpleNamespace:
    """Lightweight stand-in for an authenticated user."""
    return SimpleNamespace(id="user-1", email="user@example.com", support_language="ru")


@pytest.fixture
def async_client_factory(fake_user: SimpleNamespace) -> Callable[[FastAPI], AsyncClient]:
    """Return a factory that builds an AsyncClient with auth dependency overridden."""

    def build(app: FastAPI) -> AsyncClient:
        app.dependency_overrides[get_current_user] = lambda: fake_user
        return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")  # type: ignore[arg-type]

    return build


@pytest.fixture
def sample_apkg_content() -> Iterator[bytes]:
    """Create sample APKG file content for testing"""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "collection.anki2")
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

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

        fields = [
            "word",
            "[pronunciation]",
            "[sound:sound.mp3]",
            "definition",
            "example sentence",
            "translation",
            "",
            "",
            "",
            "",
            "",
            "",
            "",
            "",
            "",
            "",
        ]
        flds = "\x1f".join(fields)

        cursor.execute("INSERT INTO notes (flds) VALUES (?)", (flds,))
        cursor.execute("INSERT INTO cards (nid) VALUES (1)")
        cursor.execute("INSERT INTO col (crt) VALUES (1234567890)")

        conn.commit()
        conn.close()

        apkg_path = os.path.join(tmpdir, "test.apkg")
        with zipfile.ZipFile(apkg_path, "w") as z:
            z.write(db_path, "collection.anki2")
            z.writestr("media", "{}")

        with open(apkg_path, "rb") as f:
            content = f.read()

        yield content
