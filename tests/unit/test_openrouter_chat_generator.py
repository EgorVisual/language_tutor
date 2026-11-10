from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from ai_language_tutor.chat_generator.schemes import ChatMessage
from ai_language_tutor.chat_generator.openrouter_chat_generator.schemes import OpenRouterChatPayload
from ai_language_tutor.chat_generator.openrouter_chat_generator.openrouter_chat_generator import (
    OpenRouterChatGenerator,
)


def make_payload(streaming: bool = False) -> OpenRouterChatPayload:
    return OpenRouterChatPayload(
        model_name="test-model",
        streaming=streaming,
        messages=[{"role": "user", "content": "hello"}],
    )


async def test_generate_dialogue_awaits_create_and_returns_completion() -> None:
    client = AsyncMock()
    completion = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content="hi"))])
    client.chat.completions.create.return_value = completion
    generator = OpenRouterChatGenerator()

    with patch(
        "ai_language_tutor.chat_generator.openrouter_chat_generator.openrouter_chat_generator.openrouter_client",
        client,
    ):
        result = await generator.generate_dialogue(make_payload())

    assert result is completion
    client.chat.completions.create.assert_awaited_once_with(
        model="test-model",
        messages=[ChatMessage(role="user", content="hello")],
        stream=False,
    )


async def test_generate_dialogue_returns_none_on_error() -> None:
    client = AsyncMock()
    client.chat.completions.create.side_effect = RuntimeError("boom")
    generator = OpenRouterChatGenerator()

    with patch(
        "ai_language_tutor.chat_generator.openrouter_chat_generator.openrouter_chat_generator.openrouter_client",
        client,
    ):
        result = await generator.generate_dialogue(make_payload())

    assert result is None
