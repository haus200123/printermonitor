# Printer Monitor

Централизованная система мониторинга принтеров в Active Directory домене.

## Архитектура

```
┌─────────────────┐     HTTP(S)      ┌──────────────────────────────────┐
│  Windows Agent  │ ───────────────► │  Nginx → FastAPI + PostgreSQL    │
│  (WMI + служба) │                  │  React Frontend                  │
└─────────────────┘                  └──────────────────────────────────┘
        ▲                                           │
        │ GPO / SYSVOL                                │ SNMP
        └───────────────────────────────────────────┘
                    Сканирование сети
```

| Компонент | Технологии |
|-----------|-----------|
| Backend | Python 3.12, FastAPI, SQLAlchemy 2.0, PostgreSQL 16 |
| Frontend | React 18, TypeScript, Vite, TanStack Query, Tailwind CSS |
| Agent | Python, pywin32, WMI, PyInstaller |
| DevOps | Docker Compose, Nginx |

## Быстрый старт

### Требования

- Docker и Docker Compose
- Для агента: Windows 10/11, Python 3.10+ (для сборки)

### Запуск сервера

```bash
git clone https://github.com/haus200123/printermonitor.git
cd printermonitor
docker compose up -d --build
```

Приложение будет доступно:

- **Веб-интерфейс**: http://localhost
- **API документация**: http://localhost/docs
- **Health check**: http://localhost/health

### Локальная разработка

**Backend:**

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

**Frontend:**

```bash
cd frontend
npm install
npm run dev
```

Frontend: http://localhost:5173 (проксирует `/api` на backend)

**Agent (на Windows ПК):**

```bash
cd agent
pip install -r requirements.txt
# Отредактируйте config.json — укажите URL сервера
python agent.py
```

## Структура проекта

```
printermonitor/
├── backend/          # FastAPI сервер
│   ├── app/
│   │   ├── models/   # SQLAlchemy модели
│   │   ├── routers/  # API эндпоинты
│   │   ├── services/ # Бизнес-логика
│   │   └── tasks/    # Фоновые задачи (retention)
│   └── Dockerfile
├── frontend/         # React SPA
│   └── src/
│       ├── pages/    # Dashboard, Принтеры, Агенты, Отчёты, Настройки
│       └── api/      # HTTP-клиент
├── agent/            # Windows-агент
│   ├── agent.py
│   ├── config.json
│   ├── build.bat     # Сборка exe
│   └── winsw.xml     # Конфиг WinSW
├── docker-compose.yml
├── nginx.conf
├── DEPLOYMENT.md     # Развёртывание агента через GPO
└── API.md            # Документация API
```

## Функциональность

### Агент (Windows-служба)
- Обнаружение локальных принтеров через WMI (USB, LPT, TCP/IP)
- Сбор: имя, модель, драйвер, порт, статус, счётчик, тонер
- Heartbeat и отправка отчётов по команде сервера
- Логирование в Event Log + ротация файлов
- Автоочистка кэша старше 3 месяцев

### Сервер
- Регистрация и мониторинг агентов
- SNMP-сканирование сети
- Хранение истории счётчиков с retention policy
- Генерация отчётов PDF + Excel
- REST API без аутентификации (для внутренней сети)

### Веб-интерфейс
- Dashboard с KPI и графиками
- Таблица принтеров с фильтрами и экспортом CSV
- Управление агентами
- Генерация и скачивание отчётов
- Настройки SNMP, retention, heartbeat
- Тёмная/светлая тема, русский язык

## Конфигурация

Переменные окружения backend (см. `backend/.env.example`):

| Переменная | По умолчанию | Описание |
|-----------|-------------|----------|
| `DATABASE_URL` | postgresql+asyncpg://... | Строка подключения к PostgreSQL |
| `CORS_ORIGINS` | http://localhost | Разрешённые origins |
| `RETENTION_DAYS` | 90 | Срок хранения истории |
| `SNMP_COMMUNITY` | public | SNMP community string |
| `SNMP_NETWORK_RANGE` | 192.168.1.0/24 | Диапазон для сканирования |

## Документация

- [DEPLOYMENT.md](DEPLOYMENT.md) — установка сервера и агента через GPO
- [API.md](API.md) — описание всех эндпоинтов
- Swagger UI: http://localhost/docs (автогенерация FastAPI)

## Лицензия

MIT
