@echo off
rem Cac script goi tep nay sau khi chuyen den thu muc goc du an.
set "PYTHONHOME="
set "PYTHONPATH="
set "PYTHONUTF8=1"
set "PY=.venv\Scripts\python.exe"
if not exist "requirements.txt" goto missing
if not exist "ui\MainWindow.ui" goto missing
if not exist "ui\resources.qrc" goto missing
if exist "%PY%" goto check

echo Dang kiem tra Python...
py -3.11 -c "import sys" >nul 2>&1
if not errorlevel 1 (
    set "LAUNCH=py -3.11"
    goto create
)
py -3 -c "import sys; sys.exit(sys.version_info[:2] < (3,10))" >nul 2>&1
if not errorlevel 1 (
    set "LAUNCH=py -3"
    goto create
)
python -c "import sys; sys.exit(sys.version_info[:2] < (3,10))" >nul 2>&1
if not errorlevel 1 (
    set "LAUNCH=python"
    goto create
)
echo Hay cai Python 3.11 hoac 3.12 x64, chon Add Python to PATH va thu lai.
echo https://www.python.org/downloads/windows/
exit /b 1

:create
echo Dang tao moi truong Python trong thu muc .venv ...
%LAUNCH% -m venv .venv
if errorlevel 1 exit /b 1

:check
"%PY%" -c "from PyQt5 import QtWidgets,QtSvg,uic,pyrcc_main; import numpy,pyqtgraph,requests" >nul 2>&1
if not errorlevel 1 exit /b 0
echo Dang cai thu vien cho lan chay dau tien. Vui long ket noi Internet...
"%PY%" -m pip install --disable-pip-version-check --only-binary=:all: -r requirements.txt
if errorlevel 1 exit /b 1
exit /b 0

:missing
echo Giai nen toan bo file ZIP, giu nguyen cau truc thu muc va chay lai.
exit /b 1
