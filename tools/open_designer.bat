@echo off
setlocal
title SmartHome - Qt Designer
pushd "%~dp0.." || exit /b 1
set "FORM=MainWindow.ui"
if /i "%~1"=="Calendar.ui" set "FORM=Calendar.ui"
if /i "%~1"=="Hours.ui" set "FORM=Hours.ui"
if defined QT_DESIGNER if exist "%QT_DESIGNER%" goto launch
set "QT_DESIGNER=%CD%\.designer\qt5_applications\Qt\bin\designer.exe"
if exist "%QT_DESIGNER%" goto launch
for %%Q in (designer.exe) do if not "%%~$PATH:Q"=="" set "QT_DESIGNER=%%~$PATH:Q"
if exist "%QT_DESIGNER%" goto launch
for %%R in ("C:\Qt" "%USERPROFILE%\Qt") do (
    for /d %%V in ("%%~R\5.*") do (
        for /d %%K in ("%%~V\*") do if exist "%%~K\bin\designer.exe" set "QT_DESIGNER=%%~K\bin\designer.exe"
    )
)
if exist "%QT_DESIGNER%" goto launch
echo Khong tim thay Qt Designer trong PATH.
echo Ban co the mo MainWindow.ui truc tiep bang Qt Designer da cai.
echo Hoac tai bo Qt 5 cho Windows x64 vao rieng thu muc .designer cua du an.
choice /c YN /m "Tai tu PyPI va mo Qt Designer ngay"
if errorlevel 2 goto cancel
if not errorlevel 1 goto cancel
call tools\setup_env.bat
if errorlevel 1 goto error
"%PY%" -m pip install --disable-pip-version-check --no-deps --only-binary=:all: --target ".designer" "qt5-applications==5.15.2.3.1"
if errorlevel 1 goto error
if not exist "%QT_DESIGNER%" goto error

:launch
set "QT_PLUGIN_PATH="
set "QT_QPA_PLATFORM_PLUGIN_PATH="
start "" "%QT_DESIGNER%" "%CD%\ui\%FORM%"
if errorlevel 1 goto error
:cancel
popd
exit /b 0

:error
echo Hay mo file .ui bang Qt Designer hoac tro bien QT_DESIGNER den designer.exe.
popd
pause
exit /b 1
