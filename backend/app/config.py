from functools import lru_cache
from pathlib import Path
from urllib.parse import quote_plus

from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(PROJECT_ROOT / ".env", PROJECT_ROOT / "backend" / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "DeepSeek Chat API"
    DEBUG: bool = False

    MYSQL_HOST: str = "127.0.0.1"
    MYSQL_PORT: int = 3306
    MYSQL_DATABASE: str = "deepseek_chat"
    MYSQL_USER: str = ""
    MYSQL_PASSWORD: str = ""
    MYSQL_ROOT_PASSWORD: str = "change_me"

    DEEPSEEK_API_KEY: str = ""
    DEEPSEEK_BASE_URL: str = "https://api.deepseek.com"
    DEEPSEEK_MODEL_FLASH: str = "deepseek-chat"
    DEEPSEEK_MODEL_V4_PRO: str = "deepseek-reasoner"

    SEARCH_API_KEY: str = ""
    SEARCH_API_URL: str = ""

    JWT_SECRET: str = "dev_only_change_this_jwt_secret_32bytes_min"
    JWT_EXPIRE_DAYS: int = 7

    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:8080,http://127.0.0.1:8080"

    @property
    def db_user(self) -> str:
        return self.MYSQL_USER or "root"

    @property
    def db_password(self) -> str:
        return self.MYSQL_PASSWORD or self.MYSQL_ROOT_PASSWORD

    @property
    def database_url(self) -> str:
        user = quote_plus(self.db_user)
        password = quote_plus(self.db_password)
        return (
            f"mysql+pymysql://{user}:{password}"
            f"@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DATABASE}?charset=utf8mb4"
        )

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def model_map(self) -> dict[str, str]:
        return {
            "flash": self.DEEPSEEK_MODEL_FLASH,
            "v4 Pro": self.DEEPSEEK_MODEL_V4_PRO,
        }


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
