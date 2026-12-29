from functools import lru_cache
from typing import Optional

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    mongodb_url: str = "mongodb://localhost:27017"
    mongodb_db_name: str = "family_hub"

    jwt_secret: str = "change-me"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 10080  # 7 days

    google_client_id: Optional[str] = None
    allow_registration: bool = True  # turn off once everyone has an account

    smtp_email: Optional[str] = None
    smtp_app_password: Optional[str] = None
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    password_reset_expire_minutes: int = 60

    frontend_base_url: str = "http://localhost:8110"

    storage_backend: str = "local"
    upload_dir: str = "./uploads"
    max_upload_mb: int = 10

    # How long a recipe link import may take, and how big a page we will read.
    scrape_timeout_seconds: float = 12.0
    scrape_max_bytes: int = 3 * 1024 * 1024

    redis_url: str = "redis://localhost:6379"

    # Optional: read recipe photos with any OpenAI-compatible vision model (default: Nebius Token Factory).
    # With no key set, photo imports wait for an agent instead.
    llm_api_key: Optional[str] = None
    llm_base_url: str = "https://api.tokenfactory.nebius.com/v1"
    llm_model: str = "Qwen/Qwen2.5-VL-72B-Instruct"
    llm_timeout_seconds: float = 120.0

    @field_validator("frontend_base_url")
    @classmethod
    def _ensure_scheme(cls, v: str) -> str:
        if v and not v.startswith(("http://", "https://")):
            return f"https://{v}"
        return v


@lru_cache
def get_settings() -> Settings:
    return Settings()
