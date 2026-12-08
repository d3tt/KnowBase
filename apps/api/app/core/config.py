"""Konfigurasi aplikasi dari environment variable.

pydantic-settings membaca variabel dari environment (dan file `.env` saat development),
memvalidasi tipenya, dan gagal cepat saat start jika ada yang salah.
Rahasia memakai `SecretStr` supaya tidak sengaja tercetak di log.
"""

from functools import lru_cache
from typing import Annotated, Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore", env_ignore_empty=True
    )

    # --- Aplikasi ---
    app_name: str = "knowbase-api"
    app_version: str = "0.1.0"
    app_env: Literal["development", "test", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    # Daftar origin frontend yang boleh memanggil API, dipisah koma.
    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:3000"]
    )

    # --- Database & Supabase (dipakai mulai Fase 2) ---
    database_url: SecretStr | None = None
    supabase_url: str | None = None
    supabase_service_role_key: SecretStr | None = None

    # --- OpenAI (dipakai mulai Fase 4) ---
    openai_api_key: SecretStr | None = None
    chat_model: str = "gpt-6.2-sol"
    embedding_model: str = "text-embedding-3-small"

    # --- Batas unggahan (dipakai mulai Fase 3) ---
    max_upload_mb: int = Field(default=20, ge=1, le=100)

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [origin.strip().rstrip("/") for origin in value.split(",") if origin.strip()]
        return value

    @model_validator(mode="after")
    def _production_guards(self) -> "Settings":
        if self.app_env == "production" and ("*" in self.cors_origins or not self.cors_origins):
            raise ValueError(
                "CORS_ORIGINS wajib berisi domain frontend yang spesifik di production."
            )
        return self

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


@lru_cache
def get_settings() -> Settings:
    """Satu instance Settings per proses (di-cache)."""
    return Settings()
