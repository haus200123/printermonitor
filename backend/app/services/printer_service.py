"""Сервис работы с принтерами."""
from datetime import UTC, datetime, timedelta

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import Printer, PrinterHistory
from app.schemas.schemas import (
    DailyPrintItem,
    DashboardKPI,
    DashboardResponse,
    PrinterHistoryResponse,
    PrinterReportItem,
    PrinterResponse,
    RecentEventItem,
    TopPrinterItem,
)
from app.models.models import Agent


def _to_printer_response(p: Printer) -> PrinterResponse:
    return PrinterResponse(
        id=p.id,
        agent_id=p.agent_id,
        printer_name=p.printer_name,
        model=p.model,
        driver=p.driver,
        port=p.port,
        hostname=p.hostname,
        username=p.username,
        status=p.status,
        toner_level=p.toner_level,
        total_pages=p.total_pages,
        last_job_time=p.last_job_time,
        discovered_via=p.discovered_via,
        ip_address=str(p.ip_address) if p.ip_address else None,
        error_message=p.error_message,
        discovered_at=p.discovered_at,
        updated_at=p.updated_at,
    )


async def upsert_printers_from_report(
    db: AsyncSession, agent: Agent, items: list[PrinterReportItem]
) -> int:
    """Обновить или создать принтеры из отчёта агента."""
    count = 0
    for item in items:
        result = await db.execute(
            select(Printer).where(
                and_(
                    Printer.agent_id == agent.id,
                    Printer.printer_name == item.printer_name,
                )
            )
        )
        printer = result.scalar_one_or_none()
        now = datetime.now(UTC)

        if printer:
            printer.model = item.model
            printer.driver = item.driver
            printer.port = item.port
            printer.hostname = item.hostname or agent.hostname
            printer.username = item.username
            printer.status = item.status
            printer.toner_level = item.toner_level
            printer.total_pages = item.total_pages
            printer.last_job_time = item.last_job_time
            printer.error_message = item.error_message
            printer.updated_at = now
        else:
            printer = Printer(
                agent_id=agent.id,
                printer_name=item.printer_name,
                model=item.model,
                driver=item.driver,
                port=item.port,
                hostname=item.hostname or agent.hostname,
                username=item.username,
                status=item.status,
                toner_level=item.toner_level,
                total_pages=item.total_pages,
                last_job_time=item.last_job_time,
                error_message=item.error_message,
                discovered_via="agent",
            )
            db.add(printer)
            await db.flush()

        # Сохраняем историю счётчиков
        if item.total_pages is not None or item.toner_level is not None:
            db.add(
                PrinterHistory(
                    printer_id=printer.id,
                    total_pages=item.total_pages,
                    toner_level=item.toner_level,
                )
            )
        count += 1
    return count


async def upsert_snmp_printer(
    db: AsyncSession,
    *,
    printer_name: str,
    ip_address: str,
    model: str | None = None,
    status: str = "Online",
    toner_level: int | None = None,
    total_pages: int | None = None,
) -> Printer:
    """Создать или обновить принтер, найденный через SNMP."""
    result = await db.execute(
        select(Printer).where(
            and_(
                Printer.discovered_via == "snmp",
                or_(Printer.ip_address == ip_address, Printer.printer_name == printer_name),
            )
        )
    )
    printer = result.scalar_one_or_none()
    now = datetime.now(UTC)

    if printer:
        printer.model = model or printer.model
        printer.status = status
        printer.toner_level = toner_level
        if total_pages is not None:
            printer.total_pages = total_pages
        printer.updated_at = now
    else:
        printer = Printer(
            printer_name=printer_name,
            model=model,
            ip_address=ip_address,
            status=status,
            toner_level=toner_level,
            total_pages=total_pages,
            discovered_via="snmp",
            hostname=ip_address,
        )
        db.add(printer)
        await db.flush()

    if total_pages is not None or toner_level is not None:
        db.add(
            PrinterHistory(
                printer_id=printer.id,
                total_pages=total_pages,
                toner_level=toner_level,
            )
        )
    return printer


async def list_printers(
    db: AsyncSession,
    *,
    name: str | None = None,
    hostname: str | None = None,
    username: str | None = None,
    status: str | None = None,
    has_errors: bool | None = None,
) -> list[PrinterResponse]:
    query = select(Printer).order_by(Printer.updated_at.desc())
    conditions = []
    if name:
        conditions.append(Printer.printer_name.ilike(f"%{name}%"))
    if hostname:
        conditions.append(Printer.hostname.ilike(f"%{hostname}%"))
    if username:
        conditions.append(Printer.username.ilike(f"%{username}%"))
    if status:
        conditions.append(Printer.status.ilike(status))
    if has_errors is True:
        conditions.append(
            or_(Printer.status.ilike("%error%"), Printer.error_message.isnot(None))
        )
    if conditions:
        query = query.where(and_(*conditions))
    result = await db.execute(query)
    return [_to_printer_response(p) for p in result.scalars().all()]


async def get_printer(db: AsyncSession, printer_id) -> PrinterResponse | None:
    result = await db.execute(select(Printer).where(Printer.id == printer_id))
    p = result.scalar_one_or_none()
    return _to_printer_response(p) if p else None


async def get_printer_history(
    db: AsyncSession, printer_id, limit: int = 100
) -> list[PrinterHistoryResponse]:
    result = await db.execute(
        select(PrinterHistory)
        .where(PrinterHistory.printer_id == printer_id)
        .order_by(PrinterHistory.recorded_at.desc())
        .limit(limit)
    )
    return [PrinterHistoryResponse.model_validate(h) for h in result.scalars().all()]


async def get_dashboard(db: AsyncSession) -> DashboardResponse:
    """Данные для главной панели."""
    printers_result = await db.execute(select(Printer))
    printers = printers_result.scalars().all()

    agents_result = await db.execute(select(Agent))
    agents = agents_result.scalars().all()

    threshold = datetime.now(UTC) - timedelta(minutes=3)
    online_agents = sum(
        1 for a in agents if a.last_seen and a.last_seen.replace(tzinfo=UTC) >= threshold
    )

    online = sum(1 for p in printers if p.status.lower() in ("online", "idle", "printing"))
    offline = sum(1 for p in printers if p.status.lower() == "offline")
    errors = sum(
        1 for p in printers if "error" in p.status.lower() or p.error_message
    )

    total_pages = sum(p.total_pages or 0 for p in printers)

    top = sorted(printers, key=lambda p: p.total_pages or 0, reverse=True)[:10]
    top_printers = [
        TopPrinterItem(
            id=p.id,
            printer_name=p.printer_name,
            hostname=p.hostname,
            total_pages=p.total_pages or 0,
        )
        for p in top
    ]

    # График за 30 дней
    since = datetime.now(UTC) - timedelta(days=30)
    history_result = await db.execute(
        select(
            func.date(PrinterHistory.recorded_at).label("day"),
            func.max(PrinterHistory.total_pages).label("pages"),
        )
        .where(PrinterHistory.recorded_at >= since)
        .group_by(func.date(PrinterHistory.recorded_at))
        .order_by(func.date(PrinterHistory.recorded_at))
    )
    daily_prints = [
        DailyPrintItem(date=row.day, pages=row.pages or 0) for row in history_result.all()
    ]

    # Недавние события
    recent_printers = sorted(printers, key=lambda p: p.discovered_at, reverse=True)[:5]
    recent_events: list[RecentEventItem] = []
    for p in recent_printers:
        recent_events.append(
            RecentEventItem(
                type="new_printer",
                message=f"Обнаружен принтер: {p.printer_name} ({p.hostname or 'SNMP'})",
                timestamp=p.discovered_at,
            )
        )
    for p in printers:
        if p.error_message:
            recent_events.append(
                RecentEventItem(
                    type="error",
                    message=f"Ошибка на {p.printer_name}: {p.error_message}",
                    timestamp=p.updated_at,
                )
            )
    recent_events.sort(key=lambda e: e.timestamp, reverse=True)
    recent_events = recent_events[:10]

    kpi = DashboardKPI(
        total_printers=len(printers),
        online_printers=online,
        offline_printers=offline,
        error_printers=errors,
        total_pages_period=total_pages,
        total_agents=len(agents),
        online_agents=online_agents,
    )

    return DashboardResponse(
        kpi=kpi,
        top_printers=top_printers,
        daily_prints=daily_prints,
        recent_events=recent_events,
    )
