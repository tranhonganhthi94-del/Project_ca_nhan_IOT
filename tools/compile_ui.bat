@echo off
setlocal
title SmartHome Designer - Bien dich UI
pushd "%~dp0.." || exit /b 1
call tools\setup_env.bat
if errorlevel 1 goto error
"%PY%" tools\build_ui.py
if errorlevel 1 goto error
popd
pause
exit /b 0

:error
echo Bien dich that bai. Hay kiem tra thu muc du an va cac file UI.
popd
pause
exit /b 1
