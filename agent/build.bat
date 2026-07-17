@echo off
REM Сборка агента в single-file exe через PyInstaller
echo Сборка PrinterAgent...

pip install -r requirements.txt

pyinstaller --onefile ^
  --name agent ^
  --hidden-import=win32com ^
  --hidden-import=win32com.client ^
  --hidden-import=win32api ^
  --hidden-import=win32security ^
  --hidden-import=win32evtlogutil ^
  --hidden-import=win32con ^
  --hidden-import=pythoncom ^
  --hidden-import=pywintypes ^
  --hidden-import=WMI ^
  --add-data "config.json;." ^
  agent.py

echo.
echo Готово: dist\agent.exe
echo Скопируйте dist\agent.exe + config.json + winsw.xml в целевую папку
