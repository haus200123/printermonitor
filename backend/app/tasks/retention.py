"""Фоновые задачи: retention policy."""
import logging
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import AsyncSessionLocal
from app.models.models import PrinterHistory
from app.services.settings_service import get_setting

logger = logging.getLogger(__name__)


async def cleanup_old_history() -> int:
    """Удалить записи истории старше retention_days."""
    async with AsyncSessionLocal() as db:
        retention_str = await get_setting(db, "retention_days")
        retention_days = int(retention_str) if retention_str else 90
        cutoff = datetime.now(UTC) - timedelta(days=retention_days)

        result = await db.execute(
            delete(PrinterHistory).where(PrinterHistory.recorded_at < cutoff)
        )
        await db.commit()
        deleted = result.rowcount
        logger.info("Retention: удалено %d записей истории старше %d дней", deleted, retention_days)
        return deleted
