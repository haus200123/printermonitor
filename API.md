# API Documentation — Printer Monitor

Базовый URL: `http://<server>/api`

Автогенерация: http://localhost/docs (Swagger UI)

## Агенты

### POST /api/agents/register

Регистрация нового агента.

**Request:**
```json
{
  "hostname": "PC-001",
  "ip_address": "192.168.1.100",
  "version": "1.0.0"
}
```

**Response:** `AgentResponse`

---

### POST /api/agents/heartbeat

Heartbeat — подтверждение онлайн-статуса.

**Request:**
```json
{
  "hostname": "PC-001",
  "ip_address": "192.168.1.100"
}
```

**Response:** `AgentResponse`

---

### POST /api/agents/report

Приём отчёта от агента.

**Request:**
```json
{
  "hostname": "PC-001",
  "version": "1.0.0",
  "ip_address": "192.168.1.100",
  "printers": [
    {
      "printer_name": "HP LaserJet Pro",
      "model": "HP LaserJet Pro M404dn",
      "driver": "HP Universal Printing PCL 6",
      "port": "USB001",
      "hostname": "PC-001",
      "username": "ivanov",
      "status": "Online",
      "toner_level": 75,
      "total_pages": 15230,
      "last_job_time": null,
      "error_message": null
    }
  ]
}
```

**Response:** `AgentResponse`

---

### GET /api/agents/collect-check/{hostname}

Проверка, нужен ли агенту сбор данных.

**Response:**
```json
{ "collect": true }
```

---

### GET /api/agents

Список всех зарегистрированных агентов.

**Response:** `AgentResponse[]`

---

### POST /api/agents/{agent_id}/ping

Проверка доступности агента.

**Response:**
```json
{ "message": "Агент PC-001: онлайн", "success": true }
```

---

### POST /api/agents/collect

Запуск сбора данных у агентов.

**Request (optional):**
```json
{
  "agent_ids": ["uuid1", "uuid2"]
}
```

Если `agent_ids` не указан — команда отправляется всем агентам.

**Response:**
```json
{ "message": "Команда сбора отправлена 5 агентам", "success": true }
```

---

## Принтеры

### GET /api/printers

Список принтеров с фильтрами.

**Query parameters:**
| Параметр | Тип | Описание |
|---------|-----|----------|
| `name` | string | Фильтр по имени (ILIKE) |
| `hostname` | string | Фильтр по хосту |
| `username` | string | Фильтр по пользователю |
| `status` | string | Фильтр по состоянию |
| `has_errors` | boolean | Только с ошибками |

**Response:** `PrinterResponse[]`

---

### GET /api/printers/export/csv

Экспорт таблицы принтеров в CSV.

**Response:** `text/csv` (attachment)

---

### GET /api/printers/{id}

Детальная информация о принтере.

**Response:** `PrinterResponse`

---

### GET /api/printers/{id}/history

История изменений счётчиков.

**Query:** `limit` (default 100, max 1000)

**Response:** `PrinterHistoryResponse[]`

---

## Сканирование

### POST /api/scan

Запуск сканирования (SNMP + команда сбора агентам).

**Request:**
```json
{ "initiated_by": "admin" }
```

**Response:** `ScanJobResponse`

---

### GET /api/scan/jobs

История задач сканирования.

**Response:** `ScanJobResponse[]`

---

### GET /api/scan/{job_id}

Статус задачи сканирования (для polling).

**Response:** `ScanJobResponse`

```json
{
  "id": "uuid",
  "started_at": "2026-07-17T01:00:00Z",
  "finished_at": null,
  "status": "running",
  "printers_found": 0,
  "agents_responded": 0,
  "progress": 45,
  "message": "Сканирование 192.168.1.50..."
}
```

---

## Отчёты

### POST /api/reports/generate

Генерация отчёта.

**Request:**
```json
{
  "period_start": "2026-06-01",
  "period_end": "2026-06-30",
  "username": null,
  "department": null,
  "printer_name": null,
  "formats": ["pdf", "xlsx"]
}
```

**Response:** `ReportResponse[]`

---

### GET /api/reports

История сформированных отчётов.

**Response:** `ReportResponse[]`

---

### GET /api/reports/{id}/download

Скачать файл отчёта.

**Response:** binary (PDF или XLSX)

---

## Настройки

### GET /api/settings

**Response:**
```json
{
  "snmp_network_range": "192.168.1.0/24",
  "snmp_community": "public",
  "retention_days": 90,
  "heartbeat_interval_seconds": 60,
  "notification_email": ""
}
```

---

### PUT /api/settings

**Request:** частичное обновление (все поля optional)

**Response:** `SettingsResponse`

---

## Dashboard

### GET /api/dashboard

**Response:**
```json
{
  "kpi": {
    "total_printers": 42,
    "online_printers": 38,
    "offline_printers": 3,
    "error_printers": 1,
    "total_pages_period": 125000,
    "total_agents": 15,
    "online_agents": 12
  },
  "top_printers": [...],
  "daily_prints": [...],
  "recent_events": [...]
}
```

---

## Health

### GET /health

```json
{ "status": "ok", "service": "printer-monitor-api" }
```

---

## Модели данных

### AgentResponse
| Поле | Тип | Описание |
|------|-----|----------|
| id | UUID | |
| hostname | string | |
| ip_address | string? | |
| version | string? | |
| last_seen | datetime? | |
| status | string | online / offline |
| collect_requested | boolean | |

### PrinterResponse
| Поле | Тип | Описание |
|------|-----|----------|
| id | UUID | |
| printer_name | string | |
| model | string? | |
| status | string | Online, Offline, Error |
| toner_level | int? | 0-100 |
| total_pages | int? | |
| discovered_via | string | agent / snmp |

### PrinterHistoryResponse
| Поле | Тип | Описание |
|------|-----|----------|
| printer_id | UUID | |
| total_pages | int? | |
| toner_level | int? | |
| recorded_at | datetime | |

## Коды ошибок

| Код | Описание |
|-----|----------|
| 400 | Невалидные данные (Pydantic validation) |
| 404 | Ресурс не найден |
| 422 | Ошибка валидации |
| 500 | Внутренняя ошибка сервера |
