# Развёртывание Printer Monitor

## 1. Установка сервера (Docker)

### 1.1. Подготовка сервера

- Linux-сервер (Ubuntu 22.04+ / Debian 12+) или Windows Server с Docker
- Минимум 2 GB RAM, 10 GB диск
- Открытые порты: 80 (HTTP), 443 (HTTPS, опционально)

### 1.2. Запуск

```bash
# Клонировать репозиторий
git clone https://github.com/haus200123/printermonitor.git /opt/printermonitor
cd /opt/printermonitor

# Настроить переменные (опционально)
cp backend/.env.example backend/.env
# Отредактировать SNMP_NETWORK_RANGE, CORS_ORIGINS

# Запуск
docker compose up -d --build

# Проверка
curl http://localhost/health
# {"status":"ok","service":"printer-monitor-api"}
```

### 1.3. HTTPS (production)

Для production рекомендуется Let's Encrypt:

```bash
# Установить certbot
apt install certbot

# Получить сертификат
certbot certonly --standalone -d printer-monitor.company.local

# Добавить в nginx.conf блок server с ssl_certificate
```

Или используйте self-signed сертификат для внутренней сети.

### 1.4. Резервное копирование

```bash
# Бэкап PostgreSQL
docker compose exec db pg_dump -U printer printermonitor > backup.sql

# Восстановление
docker compose exec -T db psql -U printer printermonitor < backup.sql
```

---

## 2. Установка агента (GPO)

### 2.1. Сборка agent.exe

На машине разработчика с Windows:

```powershell
cd agent
pip install -r requirements.txt
.\build.bat
```

Результат: `dist\agent.exe`

### 2.2. Подготовка пакета развёртывания

Создайте папку `PrinterAgent` со следующим содержимым:

```
PrinterAgent/
├── agent.exe          # из dist/
├── config.json        # настройки (URL сервера!)
├── nssm.exe           # https://nssm.cc/download (или winsw.exe)
├── install.bat        # скрипт установки
└── logs/              # пустая папка для логов
```

**config.json** — укажите URL вашего сервера:

```json
{
  "server_url": "http://printer-monitor.company.local/api",
  "heartbeat_interval": 60,
  "collect_check_interval": 30,
  "cache_retention_days": 90
}
```

**install.bat:**

```batch
@echo off
set INSTALL_DIR=C:\Program Files\PrinterAgent
set SRC=%~dp0

if not exist "%INSTALL_DIR%" mkdir "%INSTALL_DIR%"
if not exist "%INSTALL_DIR%\logs" mkdir "%INSTALL_DIR%\logs"

copy /Y "%SRC%agent.exe" "%INSTALL_DIR%\"
copy /Y "%SRC%config.json" "%INSTALL_DIR%\"
copy /Y "%SRC%nssm.exe" "%INSTALL_DIR%\"

"%INSTALL_DIR%\nssm.exe" install PrinterAgent "%INSTALL_DIR%\agent.exe"
"%INSTALL_DIR%\nssm.exe" set PrinterAgent AppDirectory "%INSTALL_DIR%"
"%INSTALL_DIR%\nssm.exe" set PrinterAgent DisplayName "Printer Monitor Agent"
"%INSTALL_DIR%\nssm.exe" set PrinterAgent Description "Агент мониторинга принтеров"
"%INSTALL_DIR%\nssm.exe" set PrinterAgent Start SERVICE_AUTO_START
"%INSTALL_DIR%\nssm.exe" set PrinterAgent AppStdout "%INSTALL_DIR%\logs\stdout.log"
"%INSTALL_DIR%\nssm.exe" set PrinterAgent AppStderr "%INSTALL_DIR%\logs\stderr.log"
"%INSTALL_DIR%\nssm.exe" set PrinterAgent AppRotateFiles 1
"%INSTALL_DIR%\nssm.exe" set PrinterAgent AppRotateBytes 5242880

"%INSTALL_DIR%\nssm.exe" start PrinterAgent
echo PrinterAgent установлен и запущен.
```

### 2.3. Размещение в SYSVOL

Скопируйте папку `PrinterAgent` в:

```
\\domain.local\SYSVOL\domain.local\scripts\PrinterAgent\
```

### 2.4. GPO — Startup Script (рекомендуется)

1. Откройте **Group Policy Management Console** (gpmc.msc)
2. Создайте GPO: `Printer Monitor Agent Deploy`
3. Привяжите к OU с компьютерами домена
4. Перейдите: **Computer Configuration → Policies → Windows Settings → Scripts → Startup**
5. Добавьте скрипт:

```
\\domain.local\SYSVOL\domain.local\scripts\PrinterAgent\install.bat
```

6. GPO применится при перезагрузке ПК (или `gpupdate /force`)

### 2.5. Альтернатива — Scheduled Task через GPO

1. **Computer Configuration → Preferences → Control Panel Settings → Scheduled Tasks**
2. Создайте задачу:
   - **Action**: Create
   - **Run**: `\\domain.local\SYSVOL\...\install.bat`
   - **Trigger**: At startup
   - **Run as**: SYSTEM
   - **Run whether user is logged on or not**: Yes

### 2.6. Альтернатива — WinSW

Если предпочитаете WinSW вместо NSSM:

1. Скачайте [WinSW](https://github.com/winsw/winsw/releases)
2. Переименуйте в `PrinterAgent.exe`
3. Используйте `winsw.xml` из папки `agent/`
4. Установка: `PrinterAgent.exe install && PrinterAgent.exe start`

### 2.7. Проверка установки

На клиентском ПК:

```powershell
# Проверить службу
Get-Service PrinterAgent

# Проверить логи
Get-Content "C:\Program Files\PrinterAgent\logs\agent.log" -Tail 20

# Event Log
Get-EventLog -LogName Application -Source PrinterAgent -Newest 5
```

На сервере — в веб-интерфейсе раздел **Агенты** должен показать новый hostname.

---

## 3. Обновление агента

1. Соберите новый `agent.exe`
2. Замените файл в SYSVOL
3. Создайте GPO Startup Script для обновления:

```batch
net stop PrinterAgent
copy /Y \\domain.local\SYSVOL\...\agent.exe "C:\Program Files\PrinterAgent\"
net start PrinterAgent
```

---

## 4. Устранение неполадок

| Проблема | Решение |
|---------|---------|
| Агент не регистрируется | Проверьте `server_url` в config.json, доступность сервера |
| Служба не запускается | Проверьте Event Log, права на папку `C:\Program Files\PrinterAgent` |
| Принтеры не обнаруживаются | Убедитесь, что WMI работает: `Get-WmiObject Win32_Printer` |
| SNMP не находит принтеры | Проверьте community string, firewall (UDP 161), диапазон IP |
| Frontend не загружается | `docker compose logs nginx frontend api` |

## 5. Безопасность

- API работает без аутентификации — используйте только во внутренней сети
- Ограничьте доступ к порту 80/443 через firewall (только домен)
- Для production добавьте HTTPS
- SNMP community string — не используйте `public` в production
