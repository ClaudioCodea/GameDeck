@echo off
title Monitor de PC para iPad
cd /d "%~dp0"

REM --- Pedir permisos de administrador (PresentMon los necesita para leer FPS)
net session >nul 2>&1
if %errorlevel% neq 0 (
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
  exit /b
)
cd /d "%~dp0"

REM --- Cerrar una copia anterior del servidor, si sigue abierta
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'python' -and $_.CommandLine -match 'server\.py' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }; Get-Process PresentMon* -ErrorAction SilentlyContinue | Stop-Process -Force" >nul 2>&1

echo [%time%] python >> arranque.log
REM --- Revisar Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
  echo No encontre Python. Instalalo desde https://www.python.org/downloads/
  echo y marca la casilla "Add python.exe to PATH" durante la instalacion.
  pause
  exit /b
)

echo [%time%] presentmon >> arranque.log
REM --- PresentMon (FPS): se descarga la primera vez
if not exist "PresentMon*.exe" (
  echo Descargando PresentMon...
  curl -L --fail -s -o "PresentMon-2.6.0-x64.exe" "https://github.com/GameTechDev/PresentMon/releases/download/v2.6.0/PresentMon-2.6.0-x64.exe"
)

echo [%time%] lhm >> arranque.log
REM --- LibreHardwareMonitor (temperatura CPU): se descarga la primera vez
if not exist "LibreHardwareMonitor\LibreHardwareMonitor.exe" (
  echo Descargando LibreHardwareMonitor...
  curl -L --fail -s -o lhm.zip "https://github.com/LibreHardwareMonitor/LibreHardwareMonitor/releases/download/v0.9.6/LibreHardwareMonitor.zip"
  if exist lhm.zip (
    mkdir LibreHardwareMonitor 2>nul
    tar -xf lhm.zip -C LibreHardwareMonitor
    del lhm.zip
  )
)
if exist "LibreHardwareMonitor\LibreHardwareMonitor.exe" if not exist "LibreHardwareMonitor\LibreHardwareMonitor.config" (
  copy /y lhm.config "LibreHardwareMonitor\LibreHardwareMonitor.config" >nul
)
tasklist /fi "imagename eq LibreHardwareMonitor.exe" | find /i "LibreHardwareMonitor.exe" >nul
if %errorlevel% neq 0 if exist "LibreHardwareMonitor\LibreHardwareMonitor.exe" (
  echo Abriendo LibreHardwareMonitor...
  start "" "LibreHardwareMonitor\LibreHardwareMonitor.exe"
)

echo [%time%] pip >> arranque.log
echo Revisando dependencias...
REM --- Dependencias (solo tarda la primera vez)
python -m pip install --quiet --disable-pip-version-check psutil nvidia-ml-py pycaw comtypes

echo [%time%] firewall >> arranque.log
REM --- Permitir que el iPad se conecte (puerto 8080)
netsh advfirewall firewall show rule name="Monitor iPad" >nul 2>&1
if %errorlevel% neq 0 (
  netsh advfirewall firewall add rule name="Monitor iPad" dir=in action=allow protocol=TCP localport=8080 >nul
)

echo [%date% %time%] iniciando servidor >> arranque.log
REM --- Arranque automatico: se configura aparte (no bloquea) y deja registro en tarea.log
start "Configurar arranque" /min powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tarea.ps1" "%~sf0"
python server.py
pause
