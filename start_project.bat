@echo off
setlocal EnableExtensions

cd /d "%~dp0"
title Personal Todo Manager Launcher

set "PREPARE_ONLY=0"
if /I "%~1"=="--prepare-only" set "PREPARE_ONLY=1"
set "USE_VENV=0"

set "PYTHON_CMD="
where py >nul 2>nul
if not errorlevel 1 (
    py -3 --version >nul 2>nul
    if not errorlevel 1 set "PYTHON_CMD=py -3"
)

if not defined PYTHON_CMD (
    where python >nul 2>nul
    if not errorlevel 1 (
        python --version >nul 2>nul
        if not errorlevel 1 set "PYTHON_CMD=python"
    )
)

if not defined PYTHON_CMD (
    echo [ERROR] Python 3.11+ was not found.
    echo Please install Python, enable PATH, and run this file again.
    pause
    exit /b 1
)

set "VENV_DIR=%CD%\.runtime_venv"
set "VENV_PY=%VENV_DIR%\Scripts\python.exe"
set "VENV_LOG=%CD%\.runtime_venv_setup.log"

if not exist "%VENV_PY%" (
    echo [1/5] Creating local runtime environment...
    call %PYTHON_CMD% -m venv "%VENV_DIR%" > "%VENV_LOG%" 2>&1
    if errorlevel 1 goto :fallback_notice
)

"%VENV_PY%" -m pip --version >nul 2>nul
if errorlevel 1 goto :fallback_notice

if exist "%VENV_LOG%" del /q "%VENV_LOG%" >nul 2>nul
set "USE_VENV=1"
goto :install_steps

:fallback_notice
echo [WARN] Local runtime environment is unavailable on this machine.
echo [WARN] Falling back to the current Python installation.
if exist "%VENV_LOG%" echo [WARN] Details were saved to ".runtime_venv_setup.log".
call %PYTHON_CMD% -m pip --version >nul 2>nul
if errorlevel 1 (
    echo [ERROR] pip is not available in the detected Python installation.
    pause
    exit /b 1
)

:install_steps
echo [2/5] Installing or updating dependencies...
if "%USE_VENV%"=="1" (
    "%VENV_PY%" -m pip install --disable-pip-version-check -r requirements.txt
) else (
    call %PYTHON_CMD% -m pip install --user --disable-pip-version-check -r requirements.txt
)
if errorlevel 1 goto :pip_fail

echo [3/5] Applying database migrations...
if "%USE_VENV%"=="1" (
    "%VENV_PY%" manage.py migrate
) else (
    call %PYTHON_CMD% manage.py migrate
)
if errorlevel 1 goto :migrate_fail

echo [4/5] Running project checks...
if "%USE_VENV%"=="1" (
    "%VENV_PY%" manage.py check
) else (
    call %PYTHON_CMD% manage.py check
)
if errorlevel 1 goto :check_fail

if "%PREPARE_ONLY%"=="1" (
    echo Preparation finished successfully.
    exit /b 0
)

echo [5/5] Opening the browser...
start "" powershell -NoProfile -WindowStyle Hidden -Command "Start-Sleep -Seconds 2; Start-Process 'http://127.0.0.1:8000/login/'"

echo.
echo Project is starting at http://127.0.0.1:8000/login/
echo Keep this window open. Press Ctrl+C to stop the server.
echo.
if "%USE_VENV%"=="1" (
    "%VENV_PY%" manage.py runserver 127.0.0.1:8000
) else (
    call %PYTHON_CMD% manage.py runserver 127.0.0.1:8000
)
exit /b %errorlevel%

:pip_fail
echo [ERROR] Failed to install dependencies.
echo Check your network connection and then rerun this file.
pause
exit /b 1

:migrate_fail
echo [ERROR] Failed to apply database migrations.
pause
exit /b 1

:check_fail
echo [ERROR] Django project checks failed.
pause
exit /b 1
