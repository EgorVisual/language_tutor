from types import SimpleNamespace
from typing import TypeVar
from pathlib import Path
from datetime import datetime, timezone, timedelta
from collections.abc import AsyncIterator

from httpx import AsyncClient, ASGITransport
import pytest
from fastapi import FastAPI
from sqlalchemy import create_engine
from core.config import SETTINGS
from core.database import Base
from core.security import verify_password
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from ai_language_tutor.domain.card import Card
from ai_language_tutor.domain.deck import Deck
from ai_language_tutor.domain.admin import setup_admin
from ai_language_tutor.domain.story import Story
from ai_language_tutor.domain.session import Session as SessionModel
from ai_language_tutor.domain.conversation import Message, Conversation
from ai_language_tutor.domain.story_preset import StoryPreset
from ai_language_tutor.services.auth.service import AuthService
from ai_language_tutor.domain.gamification.model import XpCoefficient
from ai_language_tutor.domain.repositories.user_repository import UserRepository
from ai_language_tutor.domain.repositories.session_repository import SessionRepository


AdminContext = SimpleNamespace
_ModelT = TypeVar("_ModelT")


@pytest.fixture
async def admin_ctx(tmp_path: Path) -> AsyncIterator[AdminContext]:
    db_path = tmp_path / "admin.db"
    sync_engine = create_engine(f"sqlite:///{db_path}")
    Base.metadata.create_all(sync_engine)
    sync_session_maker = sessionmaker(bind=sync_engine)
    async_engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}")

    async def _dispose() -> None:
        await async_engine.dispose()
        sync_engine.dispose()

    ctx = AdminContext(
        sync_engine=sync_engine,
        async_engine=async_engine,
        sync_session_maker=sync_session_maker,
        async_session_maker=async_sessionmaker(async_engine, expire_on_commit=False),
        dispose=_dispose,
    )
    yield ctx
    await _dispose()


def _build_admin_app(ctx: AdminContext) -> FastAPI:
    app = FastAPI()
    setup_admin(app, session_maker=ctx.sync_session_maker, async_session_factory=ctx.async_session_maker)
    return app


async def _register(ctx: AdminContext, email: str, password: str) -> tuple[str, str]:
    async with ctx.async_session_maker() as session:
        service = AuthService(UserRepository(session), SessionRepository(session))
        user, token = await service.register(email, password, None)
        return str(user.id), token


async def _set_admin(ctx: AdminContext, user_id: str) -> None:
    async with ctx.async_session_maker() as session:
        await UserRepository(session).set_is_admin(user_id, is_admin=True)


def _create_deck(session_maker_: sessionmaker, name: str = "Deck") -> Deck:
    with session_maker_() as session:
        deck = Deck(name=name, language="en")
        session.add(deck)
        session.commit()
        session.refresh(deck)
        return deck


def _create_conversation(session_maker_: sessionmaker) -> Conversation:
    with session_maker_() as session:
        conversation = Conversation(title="Conversation")
        session.add(conversation)
        session.commit()
        session.refresh(conversation)
        return conversation


def _get_by_id(session_maker_: sessionmaker, model: type[_ModelT], identifier: object) -> _ModelT | None:
    with session_maker_() as session:
        return session.get(model, identifier)  # type: ignore[no-any-return]


async def _admin_client(ctx: AdminContext) -> AsyncClient:
    app = _build_admin_app(ctx)
    _admin_user_id, admin_token = await _register(ctx, "admin@example.com", "secret123")
    await _set_admin(ctx, _admin_user_id)
    client = AsyncClient(transport=ASGITransport(app=app), base_url="http://test")  # type: ignore[arg-type]
    client.cookies.set(SETTINGS.SESSION_COOKIE_NAME, admin_token)
    return client


async def test_admin_panel_access_control(admin_ctx: AdminContext) -> None:
    app = _build_admin_app(admin_ctx)
    admin_user_id, admin_token = await _register(admin_ctx, "admin@example.com", "secret123")
    await _set_admin(admin_ctx, admin_user_id)
    _, normal_token = await _register(admin_ctx, "user@example.com", "secret123")

    guest = AsyncClient(transport=ASGITransport(app=app), base_url="http://test")  # type: ignore[arg-type]
    response = await guest.get("/admin/user/list", follow_redirects=False)
    assert response.status_code == 307
    assert response.headers["location"] == "/"

    normal_client = AsyncClient(transport=ASGITransport(app=app), base_url="http://test")  # type: ignore[arg-type]
    normal_client.cookies.set(SETTINGS.SESSION_COOKIE_NAME, normal_token)
    response = await normal_client.get("/admin/user/list", follow_redirects=False)
    assert response.status_code == 403

    admin_client = AsyncClient(transport=ASGITransport(app=app), base_url="http://test")  # type: ignore[arg-type]
    admin_client.cookies.set(SETTINGS.SESSION_COOKIE_NAME, admin_token)
    response = await admin_client.get("/admin/user/list", follow_redirects=False)
    assert response.status_code == 200


async def test_admin_crud_user(admin_ctx: AdminContext) -> None:
    client = await _admin_client(admin_ctx)
    response = await client.post(
        "/admin/user/create",
        data={"email": "target@example.com", "password": "secret123", "is_active": "true"},
        follow_redirects=False,
    )
    assert response.status_code == 302

    async with admin_ctx.async_session_maker() as session:
        user = await UserRepository(session).get_by_email("target@example.com")
    assert user is not None
    assert user.is_active is True
    assert user.is_admin is False
    assert verify_password("secret123", user.password_hash)

    response = await client.post(
        f"/admin/user/edit/{user.id}",
        data={"email": "target@example.com", "is_admin": "true", "support_language": "en"},
        follow_redirects=False,
    )
    assert response.status_code == 302

    async with admin_ctx.async_session_maker() as session:
        updated = await UserRepository(session).get_by_email("target@example.com")
    assert updated is not None
    assert updated.is_admin is True
    assert updated.support_language == "en"

    response = await client.delete(f"/admin/user/delete?pks={user.id}", follow_redirects=False)
    assert response.status_code == 200
    async with admin_ctx.async_session_maker() as session:
        assert await UserRepository(session).get_by_email("target@example.com") is None


async def test_admin_crud_session(admin_ctx: AdminContext) -> None:
    client = await _admin_client(admin_ctx)
    async with admin_ctx.async_session_maker() as session:
        admin = await UserRepository(session).get_by_email("admin@example.com")
    assert admin is not None
    expires_at = (datetime.now(timezone.utc) + timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S")

    response = await client.post(
        "/admin/session/create",
        data={"token_hash": "test-token-hash", "user": admin.id, "expires_at": expires_at},
        follow_redirects=False,
    )
    assert response.status_code == 302
    assert _get_by_id(admin_ctx.sync_session_maker, SessionModel, "test-token-hash") is not None

    response = await client.post(
        "/admin/session/edit/test-token-hash",
        data={"token_hash": "test-token-hash", "user": admin.id, "expires_at": expires_at, "user_agent": "admin"},
        follow_redirects=False,
    )
    assert response.status_code == 302

    session_row = _get_by_id(admin_ctx.sync_session_maker, SessionModel, "test-token-hash")
    assert session_row is not None
    assert session_row.user_agent == "admin"

    response = await client.delete("/admin/session/delete?pks=test-token-hash", follow_redirects=False)
    assert response.status_code == 200
    assert _get_by_id(admin_ctx.sync_session_maker, SessionModel, "test-token-hash") is None


async def test_admin_crud_deck(admin_ctx: AdminContext) -> None:
    client = await _admin_client(admin_ctx)
    response = await client.post(
        "/admin/deck/create",
        data={"name": "Admin Deck", "language": "en"},
        follow_redirects=False,
    )
    assert response.status_code == 302

    with admin_ctx.sync_session_maker() as session:
        deck = session.query(Deck).filter(Deck.name == "Admin Deck").first()
        assert deck is not None

        response = await client.post(
            f"/admin/deck/edit/{deck.id}",
            data={"name": "Renamed Deck", "language": "en"},
            follow_redirects=False,
        )
        assert response.status_code == 302

        session.refresh(deck)
        assert deck.name == "Renamed Deck"

        response = await client.delete(f"/admin/deck/delete?pks={deck.id}", follow_redirects=False)
        assert response.status_code == 200

    assert _get_by_id(admin_ctx.sync_session_maker, Deck, deck.id) is None


async def test_admin_crud_card(admin_ctx: AdminContext) -> None:
    client = await _admin_client(admin_ctx)
    response = await client.post(
        "/admin/card/create",
        data={"front": "hello", "back": "world", "difficulty": "1"},
        follow_redirects=False,
    )
    assert response.status_code == 302

    with admin_ctx.sync_session_maker() as session:
        card = session.query(Card).filter(Card.front == "hello").first()
        assert card is not None

        response = await client.post(
            f"/admin/card/edit/{card.id}",
            data={"front": "hi", "back": "world"},
            follow_redirects=False,
        )
        assert response.status_code == 302

        session.refresh(card)
        assert card.front == "hi"

        response = await client.delete(f"/admin/card/delete?pks={card.id}", follow_redirects=False)
        assert response.status_code == 200

    assert _get_by_id(admin_ctx.sync_session_maker, Card, card.id) is None


async def test_admin_crud_conversation(admin_ctx: AdminContext) -> None:
    client = await _admin_client(admin_ctx)
    response = await client.post(
        "/admin/conversation/create",
        data={"title": "Admin Conversation", "language": "en"},
        follow_redirects=False,
    )
    assert response.status_code == 302

    with admin_ctx.sync_session_maker() as session:
        conversation = session.query(Conversation).filter(Conversation.title == "Admin Conversation").first()
        assert conversation is not None

        response = await client.post(
            f"/admin/conversation/edit/{conversation.id}",
            data={"title": "Renamed Conversation", "language": "en"},
            follow_redirects=False,
        )
        assert response.status_code == 302

        session.refresh(conversation)
        assert conversation.title == "Renamed Conversation"

        response = await client.delete(f"/admin/conversation/delete?pks={conversation.id}", follow_redirects=False)
        assert response.status_code == 200

    assert _get_by_id(admin_ctx.sync_session_maker, Conversation, conversation.id) is None


async def test_admin_crud_message(admin_ctx: AdminContext) -> None:
    client = await _admin_client(admin_ctx)
    conversation = _create_conversation(admin_ctx.sync_session_maker)

    response = await client.post(
        "/admin/message/create",
        data={"role": "user", "content": "Hello", "conversation": conversation.id},
        follow_redirects=False,
    )
    assert response.status_code == 302

    with admin_ctx.sync_session_maker() as session:
        message = session.query(Message).filter(Message.content == "Hello").first()
        assert message is not None

        response = await client.post(
            f"/admin/message/edit/{message.id}",
            data={"role": "user", "content": "Hi", "conversation": conversation.id},
            follow_redirects=False,
        )
        assert response.status_code == 302

        session.refresh(message)
        assert message.content == "Hi"

        response = await client.delete(f"/admin/message/delete?pks={message.id}", follow_redirects=False)
        assert response.status_code == 200

    assert _get_by_id(admin_ctx.sync_session_maker, Message, message.id) is None


async def test_admin_crud_story(admin_ctx: AdminContext) -> None:
    client = await _admin_client(admin_ctx)
    deck = _create_deck(admin_ctx.sync_session_maker)

    response = await client.post(
        "/admin/story/create",
        data={"title": "Admin Story", "size": "short", "level": "1", "deck": str(deck.id)},
        follow_redirects=False,
    )
    assert response.status_code == 302

    with admin_ctx.sync_session_maker() as session:
        story = session.query(Story).filter(Story.title == "Admin Story").first()
        assert story is not None

        response = await client.post(
            f"/admin/story/edit/{story.id}",
            data={"title": "Renamed Story", "size": "short", "level": "1", "deck": str(deck.id)},
            follow_redirects=False,
        )
        assert response.status_code == 302

        session.refresh(story)
        assert story.title == "Renamed Story"

        response = await client.delete(f"/admin/story/delete?pks={story.id}", follow_redirects=False)
        assert response.status_code == 200

    assert _get_by_id(admin_ctx.sync_session_maker, Story, story.id) is None


async def test_admin_crud_story_preset(admin_ctx: AdminContext) -> None:
    client = await _admin_client(admin_ctx)
    response = await client.post(
        "/admin/story-preset/create",
        data={"name": "Admin Preset", "prompt": "Some prompt", "language": "en"},
        follow_redirects=False,
    )
    assert response.status_code == 302

    with admin_ctx.sync_session_maker() as session:
        preset = session.query(StoryPreset).filter(StoryPreset.name == "Admin Preset").first()
        assert preset is not None

        response = await client.post(
            f"/admin/story-preset/edit/{preset.id}",
            data={"name": "Renamed Preset", "prompt": "Some prompt", "language": "en"},
            follow_redirects=False,
        )
        assert response.status_code == 302

        session.refresh(preset)
        assert preset.name == "Renamed Preset"

        response = await client.delete(f"/admin/story-preset/delete?pks={preset.id}", follow_redirects=False)
        assert response.status_code == 200

    assert _get_by_id(admin_ctx.sync_session_maker, StoryPreset, preset.id) is None


async def test_admin_crud_xp_coefficient(admin_ctx: AdminContext) -> None:
    client = await _admin_client(admin_ctx)
    response = await client.post(
        "/admin/xp-coefficient/create",
        data={"key": "card_review_xp", "value": "3"},
        follow_redirects=False,
    )
    assert response.status_code == 302

    with admin_ctx.sync_session_maker() as session:
        coefficient = session.query(XpCoefficient).filter(XpCoefficient.key == "card_review_xp").first()
        assert coefficient is not None
        assert coefficient.value == 3

        response = await client.post(
            "/admin/xp-coefficient/edit/card_review_xp",
            data={"key": "card_review_xp", "value": "5"},
            follow_redirects=False,
        )
        assert response.status_code == 302

        session.refresh(coefficient)
        assert coefficient.value == 5

        response = await client.delete("/admin/xp-coefficient/delete?pks=card_review_xp", follow_redirects=False)
        assert response.status_code == 200

    assert _get_by_id(admin_ctx.sync_session_maker, XpCoefficient, "card_review_xp") is None
