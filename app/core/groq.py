from openai import AsyncOpenAI
from core.config import SETTINGS


groq_client = AsyncOpenAI(
    api_key=SETTINGS.GROQ.API_KEY,
    base_url=SETTINGS.GROQ.BASE_URL,
)
