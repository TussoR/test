@echo off
title CAC adim kaydi
cd /d "%~dp0"
where py >nul 2>nul && (set PY=py) || (set PY=python)
%PY% -m cacbot.record
pause
