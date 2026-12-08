from typing import Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel
from sqlalchemy import text

from app.core.deps import SettingsDep

router = APIRouter(tags=["system"])


class HealthResponse(BaseModel):
    status: Literal["ok"]
    service: str
    version: str
    environment: str


@router.get("/health", response_model=HealthResponse, summary="Cek apakah API hidup")
def health(settings: SettingsDep) -> HealthResponse:
    """Dipakai frontend & platform hosting untuk memastikan server berjalan.

    Sengaja tidak menyentuh database supaya tetap cepat; cek database
    ditambahkan di endpoint terpisah pada Fase 2.
    """
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
    )


class ReadinessResponse(BaseModel):
    status: Literal["ok", "degraded"]
    database: Literal["ok", "unavailable", "not_configured"]


@router.get("/health/ready", response_model=ReadinessResponse, summary="Cek koneksi database")
def readiness(request: Request) -> ReadinessResponse:
    database = request.app.state.db
    if database is None:
        return ReadinessResponse(status="degraded", database="not_configured")
    try:
        with database.engine.connect() as conn:
            conn.execute(text("select 1"))
    except Exception:
        return ReadinessResponse(status="degraded", database="unavailable")
    return ReadinessResponse(status="ok", database="ok")
