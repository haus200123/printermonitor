"""Эндпоинты принтеров."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
import csv
from io import StringIO

from app.database import get_db
from app.schemas.schemas import PrinterHistoryResponse, PrinterResponse
from app.services import printer_service

router = APIRouter()


@router.get("", response_model=list[PrinterResponse])
async def list_printers(
    name: str | None = Query(None, description="Фильтр по имени"),
    hostname: str | None = Query(None, description="Фильтр по хосту"),
    username: str | None = Query(None, description="Фильтр по пользователю"),
    status: str | None = Query(None, description="Фильтр по состоянию"),
    has_errors: bool | None = Query(None, description="Только с ошибками"),
    db: AsyncSession = Depends(get_db),
):
    """Список всех принтеров с фильтрами."""
    return await printer_service.list_printers(
        db, name=name, hostname=hostname, username=username, status=status, has_errors=has_errors
    )


@router.get("/export/csv")
async def export_printers_csv(db: AsyncSession = Depends(get_db)):
    """Экспорт таблицы принтеров в CSV."""
    printers = await printer_service.list_printers(db)
    output = StringIO()
    writer = csv.writer(output, delimiter=";")
    writer.writerow([
        "Имя", "Модель", "Хост", "Пользователь", "Состояние",
        "Отпечатки", "Тонер %", "Порт", "Источник", "Обновлено",
    ])
    for p in printers:
        writer.writerow([
            p.printer_name, p.model, p.hostname, p.username, p.status,
            p.total_pages, p.toner_level, p.port, p.discovered_via,
            p.updated_at.isoformat() if p.updated_at else "",
        ])
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=printers.csv"},
    )


@router.get("/{printer_id}", response_model=PrinterResponse)
async def get_printer(printer_id: UUID, db: AsyncSession = Depends(get_db)):
    """Детальная информация о принтере."""
    printer = await printer_service.get_printer(db, printer_id)
    if not printer:
        raise HTTPException(status_code=404, detail="Принтер не найден")
    return printer


@router.get("/{printer_id}/history", response_model=list[PrinterHistoryResponse])
async def get_printer_history(
    printer_id: UUID,
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
):
    """История изменений счётчиков принтера."""
    printer = await printer_service.get_printer(db, printer_id)
    if not printer:
        raise HTTPException(status_code=404, detail="Принтер не найден")
    return await printer_service.get_printer_history(db, printer_id, limit)
