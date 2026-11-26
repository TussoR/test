@echo off
title CAC makro
cd /d "%~dp0"
where py >nul 2>nul && (set PY=py) || (set PY=python)
%PY% -m cacbot.run
pause
