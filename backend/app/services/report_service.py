"""Генерация отчётов PDF и Excel."""
import os
from datetime import UTC, date, datetime
from io import BytesIO
from uuid import uuid4

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.models import Printer, Report
from app.schemas.schemas import ReportGenerateRequest, ReportResponse

settings = get_settings()


async def _fetch_printers_for_report(
    db: AsyncSession, req: ReportGenerateRequest
) -> list[Printer]:
    query = select(Printer)
    conditions = []
    if req.username:
        conditions.append(Printer.username.ilike(f"%{req.username}%"))
    if req.printer_name:
        conditions.append(Printer.printer_name.ilike(f"%{req.printer_name}%"))
    if conditions:
        query = query.where(and_(*conditions))
    query = query.order_by(Printer.printer_name)
    result = await db.execute(query)
    return list(result.scalars().all())


def _generate_pdf(
    printers: list[Printer],
    period_start: date,
    period_end: date,
    filepath: str,
) -> None:
    """Сгенерировать PDF-отчёт."""
    doc = SimpleDocTemplate(filepath, pagesize=landscape(A4))
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "TitleRU",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=16,
        alignment=1,
    )
    elements = []

    elements.append(Paragraph("Отчёт по принтерам компании", title_style))
    elements.append(
        Paragraph(
            f"Период: {period_start.strftime('%d.%m.%Y')} — {period_end.strftime('%d.%m.%Y')} | "
            f"Сформирован: {datetime.now(UTC).strftime('%d.%m.%Y %H:%M')}",
            styles["Normal"],
        )
    )
    elements.append(Spacer(1, 0.5 * cm))

    total_pages = sum(p.total_pages or 0 for p in printers)
    elements.append(
        Paragraph(
            f"Всего принтеров: {len(printers)} | Суммарно отпечатков: {total_pages}",
            styles["Normal"],
        )
    )
    elements.append(Spacer(1, 0.5 * cm))

    # Таблица
    header = ["Имя", "Модель", "Хост", "Пользователь", "Состояние", "Отпечатки", "Тонер %", "Обновлено"]
    data = [header]
    for p in printers:
        data.append([
            p.printer_name[:30],
            (p.model or "—")[:25],
            (p.hostname or "—")[:20],
            (p.username or "—")[:20],
            p.status,
            str(p.total_pages or 0),
            str(p.toner_level) if p.toner_level is not None else "—",
            p.updated_at.strftime("%d.%m.%Y %H:%M") if p.updated_at else "—",
        ])

    table = Table(data, repeatRows=1)
    table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2563eb")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
            ("ALIGN", (5, 1), (6, -1), "CENTER"),
        ])
    )
    elements.append(table)

    # Топ-10
    elements.append(Spacer(1, 1 * cm))
    top = sorted(printers, key=lambda p: p.total_pages or 0, reverse=True)[:10]
    top_data = [["#", "Принтер", "Отпечатки"]]
    for i, p in enumerate(top, 1):
        top_data.append([str(i), p.printer_name, str(p.total_pages or 0)])
    top_table = Table(top_data)
    top_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#64748b")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ])
    )
    elements.append(Paragraph("Топ-10 принтеров по отпечаткам", styles["Heading2"]))
    elements.append(top_table)

    doc.build(elements)


def _generate_xlsx(
    printers: list[Printer],
    period_start: date,
    period_end: date,
    filepath: str,
) -> None:
    """Сгенерировать Excel-отчёт."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Принтеры"

    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="2563EB", end_color="2563EB", fill_type="solid")

    ws.merge_cells("A1:H1")
    ws["A1"] = "Отчёт по принтерам компании"
    ws["A1"].font = Font(bold=True, size=14)
    ws["A2"] = f"Период: {period_start} — {period_end}"
    ws["A3"] = f"Всего принтеров: {len(printers)}"

    headers = ["Имя принтера", "Модель", "Хост", "Пользователь", "Состояние", "Отпечатки", "Тонер %", "Обновлено"]
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=5, column=col, value=h)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")

    for row_idx, p in enumerate(printers, 6):
        ws.cell(row=row_idx, column=1, value=p.printer_name)
        ws.cell(row=row_idx, column=2, value=p.model)
        ws.cell(row=row_idx, column=3, value=p.hostname)
        ws.cell(row=row_idx, column=4, value=p.username)
        ws.cell(row=row_idx, column=5, value=p.status)
        ws.cell(row=row_idx, column=6, value=p.total_pages or 0)
        ws.cell(row=row_idx, column=7, value=p.toner_level)
        ws.cell(row=row_idx, column=8, value=p.updated_at.isoformat() if p.updated_at else "")

    for col in ws.columns:
        max_len = max(len(str(c.value or "")) for c in col)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 2, 40)

    # Лист топ-10
    ws2 = wb.create_sheet("Топ-10")
    ws2.append(["#", "Принтер", "Отпечатки"])
    top = sorted(printers, key=lambda p: p.total_pages or 0, reverse=True)[:10]
    for i, p in enumerate(top, 1):
        ws2.append([i, p.printer_name, p.total_pages or 0])

    wb.save(filepath)


async def generate_reports(
    db: AsyncSession, req: ReportGenerateRequest
) -> list[ReportResponse]:
    """Сгенерировать отчёты в указанных форматах."""
    os.makedirs(settings.reports_dir, exist_ok=True)
    printers = await _fetch_printers_for_report(db, req)
    filters = req.model_dump(exclude={"formats"})
    results: list[ReportResponse] = []

    for fmt in req.formats:
        report_id = uuid4()
        filename = f"report_{report_id.hex[:8]}_{req.period_start}_{req.period_end}.{fmt}"
        filepath = os.path.join(settings.reports_dir, filename)

        if fmt == "pdf":
            _generate_pdf(printers, req.period_start, req.period_end, filepath)
        elif fmt in ("xlsx", "excel"):
            _generate_xlsx(printers, req.period_start, req.period_end, filepath)
            fmt = "xlsx"
        else:
            continue

        report = Report(
            id=report_id,
            filename=filename,
            format=fmt,
            period_start=req.period_start,
            period_end=req.period_end,
            filters=filters,
        )
        db.add(report)
        await db.flush()
        results.append(ReportResponse.model_validate(report))

    return results


async def list_reports(db: AsyncSession) -> list[ReportResponse]:
    result = await db.execute(select(Report).order_by(Report.generated_at.desc()))
    return [ReportResponse.model_validate(r) for r in result.scalars().all()]


async def get_report_file(db: AsyncSession, report_id) -> tuple[str, str] | None:
    """Получить путь к файлу отчёта."""
    result = await db.execute(select(Report).where(Report.id == report_id))
    report = result.scalar_one_or_none()
    if not report:
        return None
    filepath = os.path.join(settings.reports_dir, report.filename)
    if not os.path.exists(filepath):
        return None
    media = "application/pdf" if report.format == "pdf" else (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    return filepath, media
