from fastapi import APIRouter

from app.schemas.mode import ModeConfig, ModeSummary
from app.services.mode_service import ModeService

router = APIRouter(prefix="/modes", tags=["modes"])


@router.get("", response_model=list[ModeSummary])
async def list_modes() -> list[dict]:
    return ModeService().list_modes()


@router.get("/{mode_key}", response_model=ModeConfig)
async def get_mode(mode_key: str) -> dict:
    return ModeService().public_config(mode_key)
