@echo off
title Video botu (surekli)
cd /d "%~dp0"
where py >nul 2>nul && (set PY=py) || (set PY=python)
%PY% -m videobot dongu
pause
