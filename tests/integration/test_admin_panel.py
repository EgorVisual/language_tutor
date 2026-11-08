from typing import TypeVar
from datetime import datetime, timezone, timedelta

import pytest
from fastapi import FastAPI
from core.config import SETTINGS
from core.security import verify_password
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.engine import Engine
from fastapi.testclient import TestClient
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


_ModelT = TypeVar("_ModelT")


def _build_admin_app(db_engine: Engine) -> tuple[FastAPI, AuthService]:
    session_maker = sessionmaker(autocommit=False, autoflush=False, bind=db_engine)
    service = AuthService(UserRepository(db_engine), SessionRepository(db_engine))
    app = FastAPI()
    setup_admin(app, session_maker=session_maker, auth_service=service)
    return app, service


@pytest.fixture
def admin_client(db_engine: Engine) -> TestClient:
    app, service = _build_admin_app(db_engine)
    admin_user, admin_token = service.register("admin@example.com", "secret123", None)
    UserRepository(db_engine).set_is_admin(admin_user.id, is_admin=True)
    client = TestClient(app)
    client.cookies.set(SETTINGS.SESSION_COOKIE_NAME, admin_token)
    return client


def _create_deck(db_engine: Engine, name: str = "Deck") -> Deck:
    with Session(db_engine) as session:
        deck = Deck(name=name, language="en")
        session.add(deck)
        session.commit()
        session.refresh(deck)
        return deck


def _create_conversation(db_engine: Engine) -> Conversation:
    with Session(db_engine) as session:
        conversation = Conversation(title="Conversation")
        session.add(conversation)
        session.commit()
        session.refresh(conversation)
        return conversation


def _get_by_id(db_engine: Engine, model: type[_ModelT], identifier: object) -> _ModelT | None:
    with Session(db_engine) as session:
        return session.get(model, identifier)


def test_admin_panel_access_control(db_engine: Engine) -> None:
    app, service = _build_admin_app(db_engine)
    admin_user, admin_token = service.register("admin@example.com", "secret123", None)
    UserRepository(db_engine).set_is_admin(admin_user.id, is_admin=True)
    _, normal_token = service.register("user@example.com", "secret123", None)

    guest = TestClient(app)
    response = guest.get("/admin/user/list", follow_redirects=False)
    assert response.status_code == 307
    assert response.headers["location"] == "/"

    normal_client = TestClient(app)
    normal_client.cookies.set(SETTINGS.SESSION_COOKIE_NAME, normal_token)
    response = normal_client.get("/admin/user/list", follow_redirects=False)
    assert response.status_code == 403

    admin_client = TestClient(app)
    admin_client.cookies.set(SETTINGS.SESSION_COOKIE_NAME, admin_token)
    response = admin_client.get("/admin/user/list", follow_redirects=False)
    assert response.status_code == 200


def test_admin_crud_user(db_engine: Engine, admin_client: TestClient) -> None:
    response = admin_client.post(
        "/admin/user/create",
        data={"email": "target@example.com", "password": "secret123", "is_active": "true"},
        follow_redirects=False,
    )
    assert response.status_code == 302

    user = UserRepository(db_engine).get_by_email("target@example.com")
    assert user is not None
    assert user.is_active is True
    assert user.is_admin is False
    assert verify_password("secret123", user.password_hash)

    response = admin_client.post(
        f"/admin/user/edit/{user.id}",
        data={"email": "target@example.com", "is_admin": "true", "support_language": "en"},
        follow_redirects=False,
    )
    assert response.status_code == 302

    updated = UserRepository(db_engine).get_by_email("target@example.com")
    assert updated is not None
    assert updated.is_admin is True
    assert updated.support_language == "en"

    response = admin_client.delete(f"/admin/user/delete?pks={user.id}", follow_redirects=False)
    assert response.status_code == 200
    assert UserRepository(db_engine).get_by_email("target@example.com") is None


def test_admin_crud_session(db_engine: Engine, admin_client: TestClient) -> None:
    admin = UserRepository(db_engine).get_by_email("admin@example.com")
    assert admin is not None
    expires_at = (datetime.now(timezone.utc) + timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S")

    response = admin_client.post(
        "/admin/session/create",
        data={"token_hash": "test-token-hash", "user": admin.id, "expires_at": expires_at},
        follow_redirects=False,
    )
    assert response.status_code == 302
    assert _get_by_id(db_engine, SessionModel, "test-token-hash") is not None

    response = admin_client.post(
        "/admin/session/edit/test-token-hash",
        data={"token_hash": "test-token-hash", "user": admin.id, "expires_at": expires_at, "user_agent": "admin"},
        follow_redirects=False,
    )
    assert response.status_code == 302

    session = _get_by_id(db_engine, SessionModel, "test-token-hash")
    assert session is not None
    assert session.user_agent == "admin"

    response = admin_client.delete("/admin/session/delete?pks=test-token-hash", follow_redirects=False)
    assert response.status_code == 200
    assert _get_by_id(db_engine, SessionModel, "test-token-hash") is None


def test_admin_crud_deck(db_engine: Engine, admin_client: TestClient) -> None:
    response = admin_client.post(
        "/admin/deck/create",
        data={"name": "Admin Deck", "language": "en"},
        follow_redirects=False,
    )
    assert response.status_code == 302

    with Session(db_engine) as session:
        deck = session.query(Deck).filter(Deck.name == "Admin Deck").first()
        assert deck is not None

        response = admin_client.post(
            f"/admin/deck/edit/{deck.id}",
            data={"name": "Renamed Deck", "language": "en"},
            follow_redirects=False,
        )
        assert response.status_code == 302

        session.refresh(deck)
        assert deck.name == "Renamed Deck"

        response = admin_client.delete(f"/admin/deck/delete?pks={deck.id}", follow_redirects=False)
        assert response.status_code == 200

    assert _get_by_id(db_engine, Deck, deck.id) is None


def test_admin_crud_card(db_engine: Engine, admin_client: TestClient) -> None:
    response = admin_client.post(
        "/admin/card/create",
        data={"front": "hello", "back": "world", "difficulty": "1"},
        follow_redirects=False,
    )
    assert response.status_code == 302

    with Session(db_engine) as session:
        card = session.query(Card).filter(Card.front == "hello").first()
        assert card is not None

        response = admin_client.post(
            f"/admin/card/edit/{card.id}",
            data={"front": "hi", "back": "world"},
            follow_redirects=False,
        )
        assert response.status_code == 302

        session.refresh(card)
        assert card.front == "hi"

        response = admin_client.delete(f"/admin/card/delete?pks={card.id}", follow_redirects=False)
        assert response.status_code == 200

    assert _get_by_id(db_engine, Card, card.id) is None


def test_admin_crud_conversation(db_engine: Engine, admin_client: TestClient) -> None:
    response = admin_client.post(
        "/admin/conversation/create",
        data={"title": "Admin Conversation", "language": "en"},
        follow_redirects=False,
    )
    assert response.status_code == 302

    with Session(db_engine) as session:
        conversation = session.query(Conversation).filter(Conversation.title == "Admin Conversation").first()
        assert conversation is not None

        response = admin_client.post(
            f"/admin/conversation/edit/{conversation.id}",
            data={"title": "Renamed Conversation", "language": "en"},
            follow_redirects=False,
        )
        assert response.status_code == 302

        session.refresh(conversation)
        assert conversation.title == "Renamed Conversation"

        response = admin_client.delete(f"/admin/conversation/delete?pks={conversation.id}", follow_redirects=False)
        assert response.status_code == 200

    assert _get_by_id(db_engine, Conversation, conversation.id) is None


def test_admin_crud_message(db_engine: Engine, admin_client: TestClient) -> None:
    conversation = _create_conversation(db_engine)

    response = admin_client.post(
        "/admin/message/create",
        data={"role": "user", "content": "Hello", "conversation": conversation.id},
        follow_redirects=False,
    )
    assert response.status_code == 302

    with Session(db_engine) as session:
        message = session.query(Message).filter(Message.content == "Hello").first()
        assert message is not None

        response = admin_client.post(
            f"/admin/message/edit/{message.id}",
            data={"role": "user", "content": "Hi", "conversation": conversation.id},
            follow_redirects=False,
        )
        assert response.status_code == 302

        session.refresh(message)
        assert message.content == "Hi"

        response = admin_client.delete(f"/admin/message/delete?pks={message.id}", follow_redirects=False)
        assert response.status_code == 200

    assert _get_by_id(db_engine, Message, message.id) is None


def test_admin_crud_story(db_engine: Engine, admin_client: TestClient) -> None:
    deck = _create_deck(db_engine)

    response = admin_client.post(
        "/admin/story/create",
        data={"title": "Admin Story", "size": "short", "level": "1", "deck": str(deck.id)},
        follow_redirects=False,
    )
    assert response.status_code == 302

    with Session(db_engine) as session:
        story = session.query(Story).filter(Story.title == "Admin Story").first()
        assert story is not None

        response = admin_client.post(
            f"/admin/story/edit/{story.id}",
            data={"title": "Renamed Story", "size": "short", "level": "1", "deck": str(deck.id)},
            follow_redirects=False,
        )
        assert response.status_code == 302

        session.refresh(story)
        assert story.title == "Renamed Story"

        response = admin_client.delete(f"/admin/story/delete?pks={story.id}", follow_redirects=False)
        assert response.status_code == 200

    assert _get_by_id(db_engine, Story, story.id) is None


def test_admin_crud_story_preset(db_engine: Engine, admin_client: TestClient) -> None:
    response = admin_client.post(
        "/admin/story-preset/create",
        data={"name": "Admin Preset", "prompt": "Some prompt", "language": "en"},
        follow_redirects=False,
    )
    assert response.status_code == 302

    with Session(db_engine) as session:
        preset = session.query(StoryPreset).filter(StoryPreset.name == "Admin Preset").first()
        assert preset is not None

        response = admin_client.post(
            f"/admin/story-preset/edit/{preset.id}",
            data={"name": "Renamed Preset", "prompt": "Some prompt", "language": "en"},
            follow_redirects=False,
        )
        assert response.status_code == 302

        session.refresh(preset)
        assert preset.name == "Renamed Preset"

        response = admin_client.delete(f"/admin/story-preset/delete?pks={preset.id}", follow_redirects=False)
        assert response.status_code == 200

    assert _get_by_id(db_engine, StoryPreset, preset.id) is None


def test_admin_crud_xp_coefficient(db_engine: Engine, admin_client: TestClient) -> None:
    response = admin_client.post(
        "/admin/xp-coefficient/create",
        data={"key": "card_review_xp", "value": "3"},
        follow_redirects=False,
    )
    assert response.status_code == 302

    with Session(db_engine) as session:
        coefficient = session.query(XpCoefficient).filter(XpCoefficient.key == "card_review_xp").first()
        assert coefficient is not None
        assert coefficient.value == 3

        response = admin_client.post(
            "/admin/xp-coefficient/edit/card_review_xp",
            data={"key": "card_review_xp", "value": "5"},
            follow_redirects=False,
        )
        assert response.status_code == 302

        session.refresh(coefficient)
        assert coefficient.value == 5

        response = admin_client.delete("/admin/xp-coefficient/delete?pks=card_review_xp", follow_redirects=False)
        assert response.status_code == 200

    assert _get_by_id(db_engine, XpCoefficient, "card_review_xp") is None
