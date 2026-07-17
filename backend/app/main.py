"""Точка входа FastAPI."""
import logging
from contextlib import asynccontextmanager

import structlog
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import Base, engine
from app.routers import api_router
from app.tasks.retention import cleanup_old_history

settings = get_settings()
scheduler = AsyncIOScheduler()


def setup_logging() -> None:
    structlog.configure(
        processors=[
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.add_log_level,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    # Создание таблиц при старте
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Retention: каждый день в 02:00
    scheduler.add_job(cleanup_old_history, CronTrigger(hour=2, minute=0), id="retention")
    scheduler.start()

    yield

    scheduler.shutdown()


app = FastAPI(
    title="Printer Monitor API",
    description="API централизованного мониторинга принтеров в AD-домене",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "printer-monitor-api"}
