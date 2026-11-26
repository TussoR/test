@echo off
title Kurulum
cd /d "%~dp0"
where py >nul 2>nul && (set PY=py) || (set PY=python)
%PY% --version || (echo Python bulunamadi! python.org adresinden Python 3.12 kur, kurarken "Add python.exe to PATH" kutusunu isaretle. & pause & exit /b)
%PY% -m pip install -r requirements.txt
if not exist config.yaml copy config.example.yaml config.yaml
echo.
echo Kurulum tamam. Simdi config.yaml dosyasini Not Defteri ile ac ve ID lerini yaz.
pause
