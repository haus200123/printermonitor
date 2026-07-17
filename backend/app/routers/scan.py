"""Эндпоинты сканирования."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.schemas import ScanJobResponse, ScanRequest
from app.services import scan_service

router = APIRouter()


@router.post("", response_model=ScanJobResponse)
async def start_scan(data: ScanRequest, db: AsyncSession = Depends(get_db)):
    """Запуск сканирования (SNMP + команда сбора агентам)."""
    return await scan_service.start_scan(db, data.initiated_by)


@router.get("/jobs", response_model=list[ScanJobResponse])
async def list_scan_jobs(db: AsyncSession = Depends(get_db)):
    """История задач сканирования."""
    return await scan_service.list_scan_jobs(db)


@router.get("/{job_id}", response_model=ScanJobResponse)
async def get_scan_status(job_id: UUID, db: AsyncSession = Depends(get_db)):
    """Статус задачи сканирования."""
    job = await scan_service.get_scan_job(db, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Задача сканирования не найдена")
    return job
