"""Конфигурация приложения."""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # База данных
    database_url: str = "postgresql+asyncpg://printer:printer@db:5432/printermonitor"

    # CORS
    cors_origins: str = "http://localhost:5173,http://localhost"

    # Retention
    retention_days: int = 90

    # SNMP
    snmp_community: str = "public"
    snmp_network_range: str = "192.168.1.0/24"

    # Агенты
    heartbeat_interval_seconds: int = 60
    agent_offline_threshold_seconds: int = 180

    # Отчёты
    reports_dir: str = "/app/reports"

    # Уведомления
    notification_email: str = ""

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
