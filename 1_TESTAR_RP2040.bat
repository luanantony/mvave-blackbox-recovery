@echo off
cd /d "%~dp0"
call "%~dp0programa\_preparar.bat"
if errorlevel 1 goto :fim
echo === Teste dos arquivos e da RP2040-Zero (nao grava nada) / Check files and RP2040 (no writes) ===
echo.
%PY% -u "%~dp0programa\restaurar_v23.py" selftest
echo.
%PY% -u "%~dp0programa\restaurar_v23.py" ports
:fim
echo.
pause