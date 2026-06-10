from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    APP_ENV: str = "development"
    APP_PORT: int = 8000
    SECRET_KEY: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    DATABASE_URL: str

    DISCORD_TOKEN: str
    DISCORD_GUILD_ID: str
    API_BASE_URL: str = "http://localhost:8000"
    INTERNAL_API_TOKEN: str
    WORKDAY_EXPECTED_HOURS: int = 6
    BREAK_MINUTES: int = 20
    END_OF_DAY_REMINDER_TIME: str = "14:00"
    END_OF_DAY_REMINDER_GRACE_MINUTES: int = 0
    ADMIN_DISCORD_IDS: str = ""

    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000"]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
