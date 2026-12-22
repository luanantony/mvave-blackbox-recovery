@echo off
cd /d "%~dp0"
call "%~dp0programa\_preparar.bat"
if errorlevel 1 goto :fim
echo === Somente backup de 1 MiB (nao grava nada) / Backup only (no writes) ===
echo BlackBox DESLIGADA, ligue quando pedir / switched OFF, power it on when asked.
echo.
pause
%PY% -u "%~dp0programa\restaurar_v23.py" dump
:fim
echo.
pause