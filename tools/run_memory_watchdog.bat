@echo off
title IBO-TS Memory Watchdog
cd /d "C:\Users\Administrator\Downloads\IBO-TS"
powershell -NoProfile -ExecutionPolicy Bypass -File "tools\memory_watchdog.ps1"
pause
