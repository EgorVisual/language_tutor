from openai import OpenAI
from core.config import SETTINGS


openai_client = OpenAI(api_key=SETTINGS.OPEN_AI.API_KEY)
