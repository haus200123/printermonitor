"""API роутеры."""
from fastapi import APIRouter

from app.routers import agents, dashboard, printers, reports, scan, settings

api_router = APIRouter(prefix="/api")

api_router.include_router(agents.router, prefix="/agents", tags=["Агенты"])
api_router.include_router(printers.router, prefix="/printers", tags=["Принтеры"])
api_router.include_router(scan.router, prefix="/scan", tags=["Сканирование"])
api_router.include_router(reports.router, prefix="/reports", tags=["Отчёты"])
api_router.include_router(settings.router, prefix="/settings", tags=["Настройки"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["Dashboard"])
