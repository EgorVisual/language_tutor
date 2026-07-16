from openai import OpenAI
from core.config import SETTINGS


groq_client = OpenAI(
    api_key=SETTINGS.GROQ.API_KEY,
    base_url=SETTINGS.GROQ.BASE_URL,
)
