"""Эндпоинты отчётов."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.schemas import ReportGenerateRequest, ReportResponse
from app.services import report_service

router = APIRouter()


@router.post("/generate", response_model=list[ReportResponse])
async def generate_report(data: ReportGenerateRequest, db: AsyncSession = Depends(get_db)):
    """Генерация отчёта (PDF и/или Excel)."""
    if not data.formats:
        raise HTTPException(status_code=400, detail="Укажите хотя бы один формат")
    return await report_service.generate_reports(db, data)


@router.get("", response_model=list[ReportResponse])
async def list_reports(db: AsyncSession = Depends(get_db)):
    """История сформированных отчётов."""
    return await report_service.list_reports(db)


@router.get("/{report_id}/download")
async def download_report(report_id: UUID, db: AsyncSession = Depends(get_db)):
    """Скачать сформированный отчёт."""
    result = await report_service.get_report_file(db, report_id)
    if not result:
        raise HTTPException(status_code=404, detail="Отчёт не найден")
    filepath, media_type = result
    return FileResponse(filepath, media_type=media_type, filename=filepath.split("/")[-1])
