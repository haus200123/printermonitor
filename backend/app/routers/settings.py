"""Эндпоинты настроек."""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.schemas import SettingsResponse, SettingsUpdateRequest
from app.services import settings_service

router = APIRouter()


@router.get("", response_model=SettingsResponse)
async def get_settings(db: AsyncSession = Depends(get_db)):
    """Получить текущие настройки."""
    return await settings_service.get_all_settings(db)


@router.put("", response_model=SettingsResponse)
async def update_settings(data: SettingsUpdateRequest, db: AsyncSession = Depends(get_db)):
    """Обновить настройки."""
    return await settings_service.update_settings(db, data)
