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
        return f"postgresql://{self.USER}:{self.PASSWORD}@{self.HOSTNAME}:{self.PORT}/{self.NAME}"

    @property
    def database_url_async(self) -> str:
        return f"postgresql+asyncpg://{self.USER}:{self.PASSWORD}@{self.HOSTNAME}:{self.PORT}/{self.NAME}"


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
    LANGUAGE: str | None = Field(None, env="GROQ_LANGUAGE")


class RedisSettings(BaseSettings):
    URL: str = Field("", env="REDIS_URL")
    LLM_TTL_SECONDS: int = Field(2592000, env="REDIS_LLM_TTL_SECONDS")
    TRANSLATION_TTL_SECONDS: int = Field(2592000, env="REDIS_TRANSLATION_TTL_SECONDS")
    STT_TTL_SECONDS: int = Field(86400, env="REDIS_STT_TTL_SECONDS")


class Settings(BaseSettings):
    PROJECT_NAME: str
    VERSION: str
    DEBUG: bool
    PORT: int
    HOSTNAME: str
    WORKERS: int = Field(1, env="WORKERS")
    GRACEFUL_SHUTDOWN_TIMEOUT: int = Field(30, env="GRACEFUL_SHUTDOWN_TIMEOUT")

    DB: DBSettings = Field(default_factory=DBSettings)  # type: ignore[arg-type]
    OPENROUTER: OpenRouterSettings = Field(default_factory=OpenRouterSettings)  # type: ignore[arg-type]
    GROQ: GroqSettings = Field(default_factory=GroqSettings)  # type: ignore[arg-type]
    REDIS: RedisSettings = Field(default_factory=RedisSettings)  # type: ignore[arg-type]

    CORS_ORIGINS: str = Field("", env="CORS_ORIGINS")
    SESSION_COOKIE_NAME: str = Field("session_id", env="SESSION_COOKIE_NAME")
    SESSION_TTL_DAYS: int = Field(30, env="SESSION_TTL_DAYS")
    COOKIE_SECURE: str = Field("", env="COOKIE_SECURE")
    ADMIN_EMAILS: str = Field("", env="ADMIN_EMAILS")

    ROOT_DIR: Path = Path(__file__).parent.parent

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def admin_emails(self) -> list[str]:
        return [email.strip().lower() for email in self.ADMIN_EMAILS.split(",") if email.strip()]

    @property
    def cookie_secure(self) -> bool:
        value = self.COOKIE_SECURE.strip().lower()
        if value:
            return value in {"1", "true", "yes", "on"}
        return not self.DEBUG

    class Config:
        env_file = ".env"


SETTINGS = Settings()  # type: ignore
