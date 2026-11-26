@echo off
title TikTok giris
cd /d "%~dp0"
where py >nul 2>nul && (set PY=py) || (set PY=python)
%PY% -m videobot tiktok-giris
pause
