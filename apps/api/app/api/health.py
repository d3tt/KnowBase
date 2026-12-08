from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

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
