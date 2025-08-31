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


class OpenAISettings(BaseSettings):
    API_KEY: str = Field("", env="OPENAI_API_KEY")
    DEFAULT_MODEL: str = Field("", env="OPENAI_DEFAULT_MODEL")
    DEFAULT_MAX_TOKENS: int = Field(1000, env="OPENAI_DEFAULT_MAX_TOKENS")
    DEFAULT_TEMPERATURE: float = Field(0.0, env="OPENAI_DEFAULT_TEMPERATURE")
    DEFAULT_TOP_P: float = Field(0.0, env="OPENAI_DEFAULT_TOP_P")
    DEFAULT_FREQUENCY_PENALTY: float = Field(0.0, env="OPENAI_DEFAULT_FREQUENCY_PENALTY")
    DEFAULT_PRESENCE_PENALTY: float = Field(0.0, env="OPENAI_DEFAULT_PRESENCE_PENALTY")


class Settings(BaseSettings):
    PROJECT_NAME: str
    VERSION: str
    DEBUG: bool
    PORT: int
    HOSTNAME: str

    DB: DBSettings = Field(default_factory=DBSettings)
    OPEN_AI: OpenAISettings = Field(default_factory=OpenAISettings)

    ROOT_DIR: Path = Path(__file__).parent.parent

    class Config:
        env_file = ".env"


SETTINGS = Settings()  # type: ignore
