@echo off
setlocal
cd /d "%~dp0"
set "PYW=%LOCALAPPDATA%\Programs\Python\Python314\pythonw.exe"
if exist "%PYW%" goto launch
where pythonw.exe >nul 2>&1
if errorlevel 1 goto missing
set "PYW=pythonw.exe"
:launch
start "" "%PYW%" "%~dp0ekran.pyw"
exit /b
:missing
echo Python pythonw.exe bulunamadi. Kurulu Python yolunu Baslat.cmd dosyasinda belirtin.
pause
exit /b 1
