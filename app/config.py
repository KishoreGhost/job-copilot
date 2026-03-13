from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "sqlite:///./data/job_copilot.db"

    # Encryption
    PROFILE_MASTER_PASSWORD: str = "change-me"

    # Gmail SMTP
    GMAIL_ADDRESS: Optional[str] = None
    GMAIL_APP_PASSWORD: Optional[str] = None
    NOTIFICATION_EMAIL: Optional[str] = None

    # Ollama
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "mistral"

    # Scraping
    SCRAPE_INTERVAL_MINUTES: int = 60
    MAX_DAILY_APPLICATIONS: int = 25

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
