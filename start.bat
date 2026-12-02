@echo off
title mortups
cd /d "%~dp0"
where py >nul 2>&1
if %errorlevel%==0 (
    py -3 mortups.py
) else (
    where python >nul 2>&1
    if errorlevel 1 (
        echo  [ERROR] Python no esta instalado. Bajalo de https://python.org
        echo          y marca "Add python.exe to PATH" al instalar.
        pause
        exit /b 1
    )
    python mortups.py
)
