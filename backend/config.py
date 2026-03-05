"""
Configuración centralizada del backend.
Carga variables de entorno desde .env y las expone como un objeto Settings
tipado con Pydantic. Toda la aplicación importa `settings` desde aquí.

Migrate a Supabase + PostgreSQL 2024-03-05
"""

from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings
from pydantic import ConfigDict
from typing import Optional


# Raíz del proyecto (un nivel arriba de /backend)
PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Esquema de configuración con validación automática."""

    # ── SUPABASE CONFIG ──────────────────────────────────
    supabase_url: str = ""  # https://[PROJECT-ID].supabase.co
    supabase_key: str = ""  # Service Role Key (no anon key)
    database_url: str = ""  # postgresql://postgres:[PASSWORD]@[PROJECT].supabase.co:5432/postgres

    # ── Google Maps ──────────────────────────────────────
    google_maps_api_key: str = ""

    # ── GitHub Models (LLM) ──────────────────────────────
    github_token: str = ""
    llm_base_url: str = "https://models.inference.ai.azure.com"
    llm_model: str = "gpt-4o"

    # ── Logging & Debug ──────────────────────────────────
    log_level: str = "INFO"
    debug: bool = False

    # ── Backend URL (para el frontend) ───────────────────
    backend_url: str = "http://localhost:8000"

    model_config = ConfigDict(
        extra="ignore",  # Ignore unknown fields from .env
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8"
    )


@lru_cache()
def get_settings() -> Settings:
    """Singleton de configuración — se cachea en memoria."""
    return Settings()


# Atajo para importar directamente: `from config import settings`
settings = get_settings()
settings = get_settings()
