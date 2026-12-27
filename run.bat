@echo off
setlocal
title SmartHome Designer - HCM-UTE
pushd "%~dp0" || exit /b 1
call tools\setup_env.bat
if errorlevel 1 goto error
"%PY%" tools\build_ui.py
if errorlevel 1 goto error
"%PY%" main.py
if errorlevel 1 goto error
popd
exit /b 0

:error
echo Khong mo duoc ung dung. Kiem tra thong bao loi phia tren.
popd
pause
exit /b 1
