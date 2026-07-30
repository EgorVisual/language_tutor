from pathlib import Path

from dotenv import load_dotenv
from pydantic.v1 import Field, BaseSettings


load_dotenv()


class DBSettings(BaseSettings):
    NAME: str = Field("", env="DB_NAME")
    SCHEMA: str = Field("", env="DB_SCHEMA")
    USER: str = Field("", env="DB_USER")
    PASSWORD: str = Field("", env="DB_PASSWORD")
    HOSTNAME: str = Field("", env="DB_HOSTNAME")
    PORT: int = Field(5432, env="DB_PORT")

    @property
    def database_url(self) -> str:
        return (
            f"postgresql://{self.USER}:{self.PASSWORD}"
            f"@{self.HOSTNAME}:{self.PORT}/{self.NAME}"
        )


class OpenRouterSettings(BaseSettings):
    API_KEY: str = Field("", env="OPENROUTER_API_KEY")
    BASE_URL: str = Field("https://openrouter.ai/api/v1", env="OPENROUTER_BASE_URL")
    DEFAULT_MODEL: str = Field("", env="OPENROUTER_DEFAULT_MODEL")
    DEFAULT_MAX_TOKENS: int = Field(1000, env="OPENROUTER_DEFAULT_MAX_TOKENS")
    DEFAULT_TEMPERATURE: float = Field(0.0, env="OPENROUTER_DEFAULT_TEMPERATURE")
    DEFAULT_TOP_P: float = Field(0.0, env="OPENROUTER_DEFAULT_TOP_P")
    DEFAULT_FREQUENCY_PENALTY: float = Field(0.0, env="OPENROUTER_DEFAULT_FREQUENCY_PENALTY")
    DEFAULT_PRESENCE_PENALTY: float = Field(0.0, env="OPENROUTER_DEFAULT_PRESENCE_PENALTY")


class GroqSettings(BaseSettings):
    API_KEY: str = Field("", env="GROQ_API_KEY")
    BASE_URL: str = Field("https://api.groq.com/openai/v1", env="GROQ_BASE_URL")
    DEFAULT_MODEL: str = Field("whisper-large-v3-turbo", env="GROQ_DEFAULT_MODEL")
    LANGUAGE: str = Field("en", env="GROQ_LANGUAGE")


class Settings(BaseSettings):
    PROJECT_NAME: str
    VERSION: str
    DEBUG: bool
    PORT: int
    HOSTNAME: str

    DB: DBSettings = Field(default_factory=DBSettings)
    OPENROUTER: OpenRouterSettings = Field(default_factory=OpenRouterSettings)
    GROQ: GroqSettings = Field(default_factory=GroqSettings)

    ROOT_DIR: Path = Path(__file__).parent.parent

    class Config:
        env_file = ".env"


SETTINGS = Settings()  # type: ignore
