@echo off
title TikTok yukle
cd /d "%~dp0"
where py >nul 2>nul && (set PY=py) || (set PY=python)
%PY% -m videobot yukle
pause
