"""Konfigurasi aplikasi dari environment variable.

pydantic-settings membaca variabel dari environment (dan file `.env` saat development),
memvalidasi tipenya, dan gagal cepat saat start jika ada yang salah.
Rahasia memakai `SecretStr` supaya tidak sengaja tercetak di log.
"""

from functools import lru_cache
from typing import Annotated, Literal

from pydantic import AliasChoices, Field, SecretStr, field_validator, model_validator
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
    # Contoh: postgresql+psycopg://knowbase_api:PASSWORD@HOST:5432/postgres
    database_url: SecretStr | None = None
    db_pool_size: int = Field(default=5, ge=1, le=50)
    supabase_url: str | None = None
    # Kunci publik (aman), dipakai untuk memverifikasi token lewat Supabase Auth bila perlu.
    supabase_publishable_key: str | None = None
    # Kunci rahasia (sb_secret_... atau service_role lama). HANYA di backend.
    supabase_secret_key: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices("SUPABASE_SECRET_KEY", "SUPABASE_SERVICE_ROLE_KEY"),
    )
    # Opsional: secret JWT lama (HS256). Jika kosong, token HS256 diverifikasi lewat Supabase Auth.
    supabase_jwt_secret: SecretStr | None = None

    # --- OpenAI (dipakai mulai Fase 4) ---
    openai_api_key: SecretStr | None = None
    chat_model: str = "gpt-6.2-sol"
    embedding_model: str = "text-embedding-3-small"

    # --- Penyimpanan file ---
    # "supabase" (produksi) atau "local" (development/tes, file disimpan di disk).
    storage_backend: Literal["supabase", "local"] = "supabase"
    storage_bucket: str = "documents"
    local_storage_dir: str = ".local-storage"
    # Alamat publik API ini; dipakai untuk membuat tautan unduh pada storage lokal.
    public_api_url: str = "http://localhost:8000"
    signed_url_ttl_seconds: int = Field(default=300, ge=30, le=3600)

    # --- Batas unggahan ---
    max_upload_mb: int = Field(default=20, ge=1, le=100)
    max_pdf_pages: int = Field(default=300, ge=1, le=2000)

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [origin.strip().rstrip("/") for origin in value.split(",") if origin.strip()]
        return value

    @model_validator(mode="after")
    def _production_guards(self) -> "Settings":
        if self.app_env == "production" and self.storage_backend == "local":
            raise ValueError("STORAGE_BACKEND=local tidak boleh dipakai di production.")
        if self.app_env == "production" and ("*" in self.cors_origins or not self.cors_origins):
            raise ValueError(
                "CORS_ORIGINS wajib berisi domain frontend yang spesifik di production."
            )
        return self

    @field_validator("supabase_url", mode="before")
    @classmethod
    def _strip_url(cls, value: object) -> object:
        return value.rstrip("/") if isinstance(value, str) else value

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    @property
    def supabase_issuer(self) -> str | None:
        return f"{self.supabase_url}/auth/v1" if self.supabase_url else None


@lru_cache
def get_settings() -> Settings:
    """Satu instance Settings per proses (di-cache)."""
    return Settings()
