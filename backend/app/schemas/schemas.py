"""Pydantic схемы."""
from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


# --- Агенты ---


class AgentRegisterRequest(BaseModel):
    hostname: str = Field(..., min_length=1, max_length=255)
    ip_address: str | None = None
    version: str | None = None


class AgentHeartbeatRequest(BaseModel):
    hostname: str = Field(..., min_length=1, max_length=255)
    ip_address: str | None = None


class PrinterReportItem(BaseModel):
    printer_name: str
    model: str | None = None
    driver: str | None = None
    port: str | None = None
    hostname: str | None = None
    username: str | None = None
    status: str = "Unknown"
    toner_level: int | None = None
    total_pages: int | None = None
    last_job_time: datetime | None = None
    error_message: str | None = None


class AgentReportRequest(BaseModel):
    hostname: str
    version: str | None = None
    ip_address: str | None = None
    printers: list[PrinterReportItem] = Field(default_factory=list)


class AgentCollectCheckResponse(BaseModel):
    collect: bool = False


class AgentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    hostname: str
    ip_address: str | None = None
    version: str | None = None
    last_seen: datetime | None = None
    created_at: datetime
    status: str = "offline"
    collect_requested: bool = False


# --- Принтеры ---


class PrinterResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    agent_id: UUID | None = None
    printer_name: str
    model: str | None = None
    driver: str | None = None
    port: str | None = None
    hostname: str | None = None
    username: str | None = None
    status: str
    toner_level: int | None = None
    total_pages: int | None = None
    last_job_time: datetime | None = None
    discovered_via: str = "agent"
    ip_address: str | None = None
    error_message: str | None = None
    discovered_at: datetime
    updated_at: datetime


class PrinterHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    printer_id: UUID
    total_pages: int | None = None
    toner_level: int | None = None
    recorded_at: datetime


class PrinterFilters(BaseModel):
    name: str | None = None
    hostname: str | None = None
    username: str | None = None
    status: str | None = None
    has_errors: bool | None = None


# --- Сканирование ---


class ScanRequest(BaseModel):
    initiated_by: str | None = "admin"


class ScanJobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    started_at: datetime
    finished_at: datetime | None = None
    status: str
    printers_found: int
    agents_responded: int
    initiated_by: str | None = None
    progress: int = 0
    message: str | None = None


# --- Отчёты ---


class ReportGenerateRequest(BaseModel):
    period_start: date
    period_end: date
    username: str | None = None
    department: str | None = None
    printer_name: str | None = None
    formats: list[str] = Field(default=["pdf", "xlsx"])


class ReportResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    filename: str
    format: str
    generated_at: datetime
    period_start: date | None = None
    period_end: date | None = None
    filters: dict | None = None


# --- Настройки ---


class SettingsResponse(BaseModel):
    snmp_network_range: str
    snmp_community: str
    retention_days: int
    heartbeat_interval_seconds: int
    notification_email: str


class SettingsUpdateRequest(BaseModel):
    snmp_network_range: str | None = None
    snmp_community: str | None = None
    retention_days: int | None = None
    heartbeat_interval_seconds: int | None = None
    notification_email: str | None = None


# --- Dashboard ---


class DashboardKPI(BaseModel):
    total_printers: int
    online_printers: int
    offline_printers: int
    error_printers: int
    total_pages_period: int
    total_agents: int
    online_agents: int


class TopPrinterItem(BaseModel):
    id: UUID
    printer_name: str
    hostname: str | None
    total_pages: int


class DailyPrintItem(BaseModel):
    date: date
    pages: int


class RecentEventItem(BaseModel):
    type: str
    message: str
    timestamp: datetime


class DashboardResponse(BaseModel):
    kpi: DashboardKPI
    top_printers: list[TopPrinterItem]
    daily_prints: list[DailyPrintItem]
    recent_events: list[RecentEventItem]


class MessageResponse(BaseModel):
    message: str
    success: bool = True
