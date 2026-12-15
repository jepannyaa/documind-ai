"""Application settings via pydantic-settings; secrets only from env."""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "DocuMind AI API"
    database_url: str = "sqlite:///./documind.db"
    jwt_secret: str = "dev-secret-change-me"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24
    cors_origins: str = "*"

    # Uploads
    max_upload_mb: int = 20
    upload_allowlist: str = "pdf,docx,xlsx,csv,txt,md,png,jpg,jpeg,tif,tiff"

    # Processing
    execution_mode: str = "inline"  # inline | celery
    ocr_languages: str = "eng+ind"

    # Providers
    embedding_provider: str = "local"
    embedding_base_url: str = ""
    embedding_api_key: str = ""
    embedding_model: str = "text-embedding-3-small"
    llm_provider: str = "none"
    llm_base_url: str = ""
    llm_api_key: str = ""
    llm_model: str = "gpt-4o-mini"

    # Rate limiting (per-IP sliding window): max requests per window seconds
    rate_limit_auth_max: int = 30
    rate_limit_upload_max: int = 20
    rate_limit_window_seconds: int = 60

    @property
    def is_postgres(self) -> bool:
        return self.database_url.startswith("postgres")

    @property
    def cors_origin_list(self) -> list[str]:
        if self.cors_origins.strip() == "*":
            return ["*"]
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def allowlist_set(self) -> set[str]:
        return {e.strip().lower() for e in self.upload_allowlist.split(",") if e.strip()}


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
