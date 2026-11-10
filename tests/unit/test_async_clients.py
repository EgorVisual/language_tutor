from openai import AsyncOpenAI
from core.groq import groq_client
from core.config import SETTINGS
from core.openrouter import openrouter_client


def test_openrouter_client_is_async() -> None:
    assert isinstance(openrouter_client, AsyncOpenAI)
    assert str(openrouter_client.base_url).rstrip("/") == SETTINGS.OPENROUTER.BASE_URL.rstrip("/")


def test_groq_client_is_async() -> None:
    assert isinstance(groq_client, AsyncOpenAI)
    assert str(groq_client.base_url).rstrip("/") == SETTINGS.GROQ.BASE_URL.rstrip("/")
