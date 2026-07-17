"""Сервис сканирования."""
import asyncio
import logging
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import AsyncSessionLocal
from app.models.models import Agent, ScanJob
from app.schemas.schemas import ScanJobResponse
from app.services.agent_service import request_collect
from app.services.settings_service import get_all_settings
from app.services.snmp_service import scan_network

logger = logging.getLogger(__name__)

# Хранилище активных задач сканирования
_active_scans: dict[UUID, ScanJob] = {}


def _to_response(job: ScanJob) -> ScanJobResponse:
    return ScanJobResponse.model_validate(job)


async def get_scan_job(db: AsyncSession, job_id: UUID) -> ScanJobResponse | None:
    result = await db.execute(select(ScanJob).where(ScanJob.id == job_id))
    job = result.scalar_one_or_none()
    return _to_response(job) if job else None


async def list_scan_jobs(db: AsyncSession, limit: int = 20) -> list[ScanJobResponse]:
    result = await db.execute(
        select(ScanJob).order_by(ScanJob.started_at.desc()).limit(limit)
    )
    return [_to_response(j) for j in result.scalars().all()]


async def start_scan(db: AsyncSession, initiated_by: str | None = None) -> ScanJobResponse:
    """Запустить сканирование: SNMP + команда сбора агентам."""
    job = ScanJob(status="running", initiated_by=initiated_by, progress=0, message="Запуск...")
    db.add(job)
    await db.flush()
    await db.commit()

    _active_scans[job.id] = job
    asyncio.create_task(_run_scan(job.id))
    return _to_response(job)


async def _run_scan(job_id: UUID) -> None:
    """Фоновое выполнение сканирования."""
    async with AsyncSessionLocal() as db:
        try:
            result = await db.execute(select(ScanJob).where(ScanJob.id == job_id))
            job = result.scalar_one_or_none()
            if not job:
                return

            settings = await get_all_settings(db)

            # Запросить сбор у всех агентов
            job.message = "Отправка команды сбора агентам..."
            job.progress = 10
            await db.commit()

            agents_count = await request_collect(db)
            job.agents_responded = 0
            job.message = f"Команда отправлена {agents_count} агентам"
            job.progress = 20
            await db.commit()

            # SNMP сканирование
            async def update_progress(pct: int, msg: str):
                job.progress = 20 + int(pct * 0.7)
                job.message = msg
                await db.commit()

            job.message = "SNMP-сканирование сети..."
            await db.commit()

            found = await scan_network(
                db,
                settings.snmp_network_range,
                settings.snmp_community,
                progress_callback=update_progress,
            )
            job.printers_found = found

            # Подсчёт ответивших агентов
            agents_result = await db.execute(
                select(Agent).where(Agent.last_seen >= job.started_at)
            )
            job.agents_responded = len(agents_result.scalars().all())

            job.status = "completed"
            job.progress = 100
            job.finished_at = datetime.now(UTC)
            job.message = f"Завершено: SNMP={found}, агенты={job.agents_responded}"
            await db.commit()
            logger.info("Сканирование %s завершено", job_id)

        except Exception as exc:
            logger.exception("Ошибка сканирования %s: %s", job_id, exc)
            result = await db.execute(select(ScanJob).where(ScanJob.id == job_id))
            job = result.scalar_one_or_none()
            if job:
                job.status = "failed"
                job.message = str(exc)
                job.finished_at = datetime.now(UTC)
                await db.commit()
        finally:
            _active_scans.pop(job_id, None)
