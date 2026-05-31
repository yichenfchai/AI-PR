@echo off
:: AI PR Review - One-Click Start (batch wrapper)
:: Double-click this file to launch.
cd /d "%~dp0"
powershell -ExecutionPolicy Bypass -File "start.ps1"
pause
