from openai import AsyncOpenAI
from core.config import SETTINGS


openrouter_client = AsyncOpenAI(
    api_key=SETTINGS.OPENROUTER.API_KEY,
    base_url=SETTINGS.OPENROUTER.BASE_URL,
)
