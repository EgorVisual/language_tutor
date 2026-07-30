from openai import OpenAI
from core.config import SETTINGS


openrouter_client = OpenAI(
    api_key=SETTINGS.OPENROUTER.API_KEY,
    base_url=SETTINGS.OPENROUTER.BASE_URL,
)
