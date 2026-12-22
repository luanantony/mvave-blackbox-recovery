@echo off
cd /d "%~dp0"
call "%~dp0programa\_preparar.bat"
if errorlevel 1 goto :fim
echo === Restaurar firmware ORIGINAL BlackBox V23 / Restore ORIGINAL BlackBox V23 firmware ===
echo.
echo   1) RP2040-Zero com firmware_rp2040\blackbox-v23-transporter-led.uf2 (LED azul / blue LED)
echo   2) So 3 fios / only 3 wires: GP0=D+  GP1=D-  GND=GND   -- 5V/VBUS NAO / NOT connected!
echo   3) BlackBox DESLIGADA / switched OFF, RP2040-Zero ligada no PC / plugged into the PC
echo   4) Feche o M-UPGRADE e programas MIDI / close M-UPGRADE and MIDI apps
echo.
pause
%PY% -u "%~dp0programa\restaurar_v23.py" restore
:fim
echo.
pause