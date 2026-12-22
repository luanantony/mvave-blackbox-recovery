@echo off
rem Acha o Python 3.10+ e instala o pyserial em programa\_libs (so na primeira vez).
rem Finds Python 3.10+ and installs pyserial into programa\_libs (first run only).
set "PY="
where py >nul 2>nul
if not errorlevel 1 py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>nul
if not errorlevel 1 set "PY=py -3"
if defined PY goto :temppy
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>nul
if not errorlevel 1 set "PY=python"
if defined PY goto :temppy
echo.
echo ERRO: Python 3.10 ou mais novo nao encontrado.
echo Instale em https://www.python.org/downloads/ e marque "Add python.exe to PATH".
echo ERROR: Python 3.10+ not found. Install it from python.org and tick "Add python.exe to PATH".
exit /b 1
:temppy
%PY% -c "import sys; sys.path.insert(0, r'%~dp0_libs'); import serial" >nul 2>nul
if not errorlevel 1 exit /b 0
echo Instalando pyserial em programa\_libs ... / Installing pyserial ...
%PY% -m pip install --disable-pip-version-check -q --target "%~dp0_libs" pyserial
if errorlevel 1 goto :piperr
exit /b 0
:piperr
echo ERRO ao instalar o pyserial. Verifique a internet. / ERROR installing pyserial.
exit /b 1