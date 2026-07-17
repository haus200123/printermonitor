@echo off
REM Установка агента как Windows-службы через NSSM
set INSTALL_DIR=C:\Program Files\PrinterAgent
set NSSM=%INSTALL_DIR%\nssm.exe

echo Установка PrinterAgent в %INSTALL_DIR%...

if not exist "%INSTALL_DIR%" mkdir "%INSTALL_DIR%"

copy /Y agent.exe "%INSTALL_DIR%\"
copy /Y config.json "%INSTALL_DIR%\"
if exist winsw.exe copy /Y winsw.exe "%INSTALL_DIR%\"

REM Установка через NSSM
"%NSSM%" install PrinterAgent "%INSTALL_DIR%\agent.exe"
"%NSSM%" set PrinterAgent AppDirectory "%INSTALL_DIR%"
"%NSSM%" set PrinterAgent DisplayName "Printer Monitor Agent"
"%NSSM%" set PrinterAgent Description "Агент мониторинга принтеров"
"%NSSM%" set PrinterAgent Start SERVICE_AUTO_START
"%NSSM%" set PrinterAgent AppStdout "%INSTALL_DIR%\logs\stdout.log"
"%NSSM%" set PrinterAgent AppStderr "%INSTALL_DIR%\logs\stderr.log"
"%NSSM%" set PrinterAgent AppRotateFiles 1
"%NSSM%" set PrinterAgent AppRotateBytes 5242880

"%NSSM%" start PrinterAgent
echo Служба PrinterAgent установлена и запущена.
