@echo off
title Reiniciar Control de PC
schtasks /run /tn "Control de PC iPad" >nul 2>&1
if %errorlevel% neq 0 (
  echo No encontre el arranque automatico. Abre iniciar.bat para configurarlo.
  pause
  exit /b
)
echo Reiniciando el servidor...
timeout /t 3 >nul
