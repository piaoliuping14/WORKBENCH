@echo off
title WORKBENCH
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start-workbench.ps1"
if errorlevel 1 (
    echo.
    pause
)
