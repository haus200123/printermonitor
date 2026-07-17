"""Сервис настроек."""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.models import Setting
from app.schemas.schemas import SettingsResponse, SettingsUpdateRequest

DEFAULTS = {
    "snmp_network_range": get_settings().snmp_network_range,
    "snmp_community": get_settings().snmp_community,
    "retention_days": str(get_settings().retention_days),
    "heartbeat_interval_seconds": str(get_settings().heartbeat_interval_seconds),
    "notification_email": get_settings().notification_email,
}


async def get_setting(db: AsyncSession, key: str) -> str | None:
    result = await db.execute(select(Setting).where(Setting.key == key))
    row = result.scalar_one_or_none()
    if row:
        return row.value
    return DEFAULTS.get(key)


async def get_all_settings(db: AsyncSession) -> SettingsResponse:
    result = await db.execute(select(Setting))
    stored = {s.key: s.value for s in result.scalars().all()}
    merged = {**DEFAULTS, **stored}
    return SettingsResponse(
        snmp_network_range=merged["snmp_network_range"],
        snmp_community=merged["snmp_community"],
        retention_days=int(merged["retention_days"]),
        heartbeat_interval_seconds=int(merged["heartbeat_interval_seconds"]),
        notification_email=merged.get("notification_email", ""),
    )


async def update_settings(db: AsyncSession, data: SettingsUpdateRequest) -> SettingsResponse:
    updates = data.model_dump(exclude_none=True)
    for key, value in updates.items():
        result = await db.execute(select(Setting).where(Setting.key == key))
        existing = result.scalar_one_or_none()
        str_value = str(value)
        if existing:
            existing.value = str_value
        else:
            db.add(Setting(key=key, value=str_value))
    await db.flush()
    return await get_all_settings(db)
