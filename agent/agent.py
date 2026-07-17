"""
Агент мониторинга принтеров для Windows.
Собирает данные о локальных принтерах через WMI и отправляет на сервер.
"""
from __future__ import annotations

import json
import logging
import os
import socket
import sys
import time
import traceback
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import requests

# Версия агента
AGENT_VERSION = "1.0.0"

# Пути
BASE_DIR = Path(os.environ.get("PRINTER_AGENT_DIR", Path(__file__).parent))
CONFIG_PATH = BASE_DIR / "config.json"
CACHE_DIR = BASE_DIR / "cache"
LOG_DIR = BASE_DIR / "logs"

# Настройки по умолчанию
DEFAULT_CONFIG = {
    "server_url": "http://localhost/api",
    "heartbeat_interval": 60,
    "collect_check_interval": 30,
    "cache_retention_days": 90,
}


def setup_logging() -> logging.Logger:
    """Настройка логирования: файл + Windows Event Log."""
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("PrinterAgent")
    logger.setLevel(logging.INFO)

    # Файловый лог с ротацией (простая: по размеру)
    from logging.handlers import RotatingFileHandler

    fh = RotatingFileHandler(
        LOG_DIR / "agent.log",
        maxBytes=5 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8",
    )
    fh.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
    logger.addHandler(fh)

    # Windows Event Log
    if sys.platform == "win32":
        try:
            import win32evtlogutil
            import win32con

            class EventLogHandler(logging.Handler):
                def emit(self, record):
                    try:
                        msg = self.format(record)
                        evt_type = win32con.EVENTLOG_ERROR_TYPE if record.levelno >= logging.ERROR else win32con.EVENTLOG_INFORMATION_TYPE
                        win32evtlogutil.ReportEvent("PrinterAgent", 1, eventType=evt_type, strings=[msg])
                    except Exception:
                        pass

            eh = EventLogHandler()
            eh.setFormatter(logging.Formatter("%(message)s"))
            logger.addHandler(eh)
        except ImportError:
            pass

    return logger


logger = setup_logging()


def load_config() -> dict:
    """Загрузить конфигурацию из config.json."""
    if CONFIG_PATH.exists():
        with open(CONFIG_PATH, encoding="utf-8") as f:
            cfg = json.load(f)
            return {**DEFAULT_CONFIG, **cfg}
    return DEFAULT_CONFIG.copy()


def get_hostname() -> str:
    return socket.gethostname()


def get_logged_user() -> str:
    """Получить имя текущего залогиненного пользователя."""
    if sys.platform != "win32":
        return os.environ.get("USER", "unknown")
    try:
        import win32api
        import win32con
        import win32security

        token = win32security.OpenProcessToken(
            win32api.GetCurrentProcess(), win32con.TOKEN_QUERY
        )
        user_sid = win32security.GetTokenInformation(token, win32security.TokenUser)["User"]
        user, _domain, _type = win32security.LookupAccountSid(None, user_sid)
        return user or os.environ.get("USERNAME", "unknown")
    except Exception:
        return os.environ.get("USERNAME", os.environ.get("USER", "unknown"))


def get_local_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def map_printer_status(status_code: int | None) -> str:
    """Преобразовать WMI-код статуса в строку."""
    mapping = {
        1: "Other",
        2: "Unknown",
        3: "Idle",
        4: "Printing",
        5: "Warmup",
        6: "Stopped",
        7: "Offline",
    }
    if status_code is None:
        return "Unknown"
    if status_code == 7 or status_code == 6:
        return "Offline"
    if status_code >= 8:
        return "Error"
    return mapping.get(status_code, "Online")


def collect_printers_wmi() -> list[dict[str, Any]]:
    """Сбор информации о принтерах через WMI."""
    if sys.platform != "win32":
        logger.warning("WMI доступен только на Windows")
        return []

    import wmi

    hostname = get_hostname()
    username = get_logged_user()
    printers: list[dict[str, Any]] = []

    try:
        c = wmi.WMI()
        for p in c.Win32_Printer():
            status = map_printer_status(getattr(p, "PrinterStatus", None))
            work_offline = getattr(p, "WorkOffline", False)
            if work_offline:
                status = "Offline"

            error_msg = None
            if getattr(p, "ExtendedPrinterStatus", 0) and p.ExtendedPrinterStatus > 1:
                status = "Error"
                error_msg = f"ExtendedStatus: {p.ExtendedPrinterStatus}"

            # Счётчик страниц через Win32_PrinterConfiguration или perf counters
            total_pages = None
            try:
                for cfg in c.Win32_PrinterConfiguration():
                    if cfg.Name == p.Name:
                        total_pages = getattr(cfg, "PrintProcessor", None)
                        break
            except Exception:
                pass

            # Уровень тонера через Win32_TonerStatus или SNMP через WMI
            toner_level = None
            try:
                for toner in c.query(f"SELECT * FROM Win32_Printer WHERE Name='{p.Name.replace(chr(39), chr(39)+chr(39))}'"):
                    # Некоторые драйверы предоставляют DeviceID для SNMP
                    pass
            except Exception:
                pass

            printers.append({
                "printer_name": p.Name,
                "model": getattr(p, "DriverName", None) or p.Name,
                "driver": getattr(p, "DriverName", None),
                "port": getattr(p, "PortName", None),
                "hostname": hostname,
                "username": username,
                "status": status,
                "toner_level": toner_level,
                "total_pages": total_pages,
                "last_job_time": None,
                "error_message": error_msg,
            })

        logger.info("Собрано %d принтеров через WMI", len(printers))
    except Exception as exc:
        logger.error("Ошибка WMI: %s", exc)
        logger.debug(traceback.format_exc())

    return printers


def save_cache(data: dict) -> None:
    """Сохранить отчёт в локальный кэш."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    filename = CACHE_DIR / f"report_{datetime.now(UTC).strftime('%Y%m%d_%H%M%S')}.json"
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, default=str)


def cleanup_cache(retention_days: int) -> None:
    """Удалить кэш старше retention_days."""
    if not CACHE_DIR.exists():
        return
    cutoff = datetime.now(UTC) - timedelta(days=retention_days)
    removed = 0
    for f in CACHE_DIR.glob("report_*.json"):
        try:
            mtime = datetime.fromtimestamp(f.stat().st_mtime, tz=UTC)
            if mtime < cutoff:
                f.unlink()
                removed += 1
        except Exception:
            pass
    if removed:
        logger.info("Очищено %d устаревших файлов кэша", removed)


def api_request(method: str, url: str, **kwargs) -> requests.Response | None:
    """HTTP-запрос к серверу с обработкой ошибок."""
    try:
        resp = requests.request(method, url, timeout=30, **kwargs)
        resp.raise_for_status()
        return resp
    except requests.RequestException as exc:
        logger.error("Ошибка API %s %s: %s", method, url, exc)
        return None


def register(config: dict) -> bool:
    """Регистрация агента на сервере."""
    url = f"{config['server_url']}/agents/register"
    data = {
        "hostname": get_hostname(),
        "ip_address": get_local_ip(),
        "version": AGENT_VERSION,
    }
    resp = api_request("POST", url, json=data)
    if resp:
        logger.info("Агент зарегистрирован: %s", get_hostname())
        return True
    return False


def heartbeat(config: dict) -> bool:
    """Отправка heartbeat."""
    url = f"{config['server_url']}/agents/heartbeat"
    data = {"hostname": get_hostname(), "ip_address": get_local_ip()}
    resp = api_request("POST", url, json=data)
    return resp is not None


def check_collect_requested(config: dict) -> bool:
    """Проверить, нужен ли сбор данных."""
    url = f"{config['server_url']}/agents/collect-check/{get_hostname()}"
    resp = api_request("GET", url)
    if resp:
        return resp.json().get("collect", False)
    return False


def send_report(config: dict, printers: list[dict]) -> bool:
    """Отправить отчёт о принтерах на сервер."""
    url = f"{config['server_url']}/agents/report"
    data = {
        "hostname": get_hostname(),
        "version": AGENT_VERSION,
        "ip_address": get_local_ip(),
        "printers": printers,
    }
    save_cache(data)
    resp = api_request("POST", url, json=data)
    if resp:
        logger.info("Отчёт отправлен: %d принтеров", len(printers))
        return True
    return False


def run_once(config: dict) -> None:
    """Один цикл работы агента."""
    cleanup_cache(config.get("cache_retention_days", 90))
    heartbeat(config)

    if check_collect_requested(config):
        logger.info("Получена команда сбора")
        printers = collect_printers_wmi()
        send_report(config, printers)


def main() -> None:
    """Главный цикл агента."""
    logger.info("Запуск PrinterAgent v%s", AGENT_VERSION)
    config = load_config()

    # Регистрация при старте
    for attempt in range(5):
        if register(config):
            break
        logger.warning("Повтор регистрации через 10 сек (попытка %d/5)", attempt + 1)
        time.sleep(10)

    interval = config.get("collect_check_interval", 30)
    heartbeat_interval = config.get("heartbeat_interval", 60)
    last_heartbeat = 0.0

    logger.info("Агент работает. Интервал проверки: %ds", interval)

    while True:
        try:
            now = time.time()
            if now - last_heartbeat >= heartbeat_interval:
                heartbeat(config)
                last_heartbeat = now

            run_once(config)
        except Exception as exc:
            logger.error("Ошибка в цикле агента: %s", exc)
            logger.debug(traceback.format_exc())

        time.sleep(interval)


if __name__ == "__main__":
    main()
