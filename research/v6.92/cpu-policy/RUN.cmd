@echo off
setlocal
set "PY=%LOCALAPPDATA%\Programs\Python\Python310\python.exe"
if exist "%PY%" goto local
py -3 -I -B -S -X utf8 "%~dp0check.py"
exit /b %errorlevel%
:local
"%PY%" -I -B -S -X utf8 "%~dp0check.py"
exit /b %errorlevel%
