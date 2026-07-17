"""SNMP-сканирование сети для обнаружения принтеров."""
import asyncio
import ipaddress
import logging
from concurrent.futures import ThreadPoolExecutor

from sqlalchemy.ext.asyncio import AsyncSession

from app.services.printer_service import upsert_snmp_printer

logger = logging.getLogger(__name__)
_executor = ThreadPoolExecutor(max_workers=20)

OID_SYS_DESCR = "1.3.6.1.2.1.1.1.0"
OID_SYS_NAME = "1.3.6.1.2.1.1.5.0"
OID_HR_PRINTER_STATUS = "1.3.6.1.2.1.25.3.5.1.1.1"

PRINTER_STATUS_MAP = {
    "1": "Other",
    "2": "Unknown",
    "3": "Idle",
    "4": "Printing",
    "5": "Warmup",
}


def _snmp_get(ip: str, community: str, oid: str) -> str | None:
    """Синхронный SNMP GET через pysnmp 4.x."""
    try:
        from pysnmp.hlapi import (
            CommunityData,
            ContextData,
            ObjectIdentity,
            ObjectType,
            SnmpEngine,
            UdpTransportTarget,
            getCmd,
        )

        iterator = getCmd(
            SnmpEngine(),
            CommunityData(community, mpModel=1),
            UdpTransportTarget((ip, 161), timeout=2, retries=1),
            ContextData(),
            ObjectType(ObjectIdentity(oid)),
        )
        error_indication, error_status, _error_index, var_binds = next(iterator)
        if error_indication or error_status:
            return None
        for var_bind in var_binds:
            return str(var_bind[1])
        return None
    except Exception as exc:
        logger.debug("SNMP ошибка %s@%s: %s", oid, ip, exc)
        return None


def _check_printer_ip(ip: str, community: str) -> dict | None:
    """Проверить, является ли IP принтером."""
    sys_descr = _snmp_get(ip, community, OID_SYS_DESCR)
    if not sys_descr:
        return None

    descr_lower = sys_descr.lower()
    is_printer = any(
        kw in descr_lower
        for kw in ("printer", "laserjet", "mfp", "canon", "xerox", "brother", "epson", "hp ")
    )
    if not is_printer:
        return None

    sys_name = _snmp_get(ip, community, OID_SYS_NAME) or f"Printer-{ip}"
    status_raw = _snmp_get(ip, community, OID_HR_PRINTER_STATUS)
    status = PRINTER_STATUS_MAP.get(status_raw, "Online") if status_raw else "Online"

    return {
        "printer_name": sys_name,
        "ip_address": ip,
        "model": sys_descr[:255] if sys_descr else None,
        "status": status,
        "total_pages": None,
    }


def _iter_ips(network_range: str) -> list[str]:
    """Разобрать CIDR или список подсетей."""
    ips: list[str] = []
    for part in network_range.replace(" ", "").split(","):
        if not part:
            continue
        try:
            if "/" in part:
                net = ipaddress.ip_network(part, strict=False)
                hosts = list(net.hosts())
                ips.extend(str(h) for h in hosts[:1024])
            else:
                ips.append(part)
        except ValueError:
            logger.warning("Некорректный диапазон IP: %s", part)
    return ips


async def scan_network(
    db: AsyncSession,
    network_range: str,
    community: str,
    progress_callback=None,
) -> int:
    """Сканировать сеть и сохранить найденные принтеры."""
    ips = _iter_ips(network_range)
    found = 0
    loop = asyncio.get_event_loop()

    for i, ip in enumerate(ips):
        result = await loop.run_in_executor(_executor, _check_printer_ip, ip, community)
        if result:
            await upsert_snmp_printer(db, **result)
            found += 1
        if progress_callback and i % 10 == 0:
            progress = int((i + 1) / len(ips) * 100) if ips else 100
            await progress_callback(progress, f"Сканирование {ip}...")

    if progress_callback:
        await progress_callback(100, f"SNMP: найдено {found} принтеров")
    return found
