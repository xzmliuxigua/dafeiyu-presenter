@echo off
setlocal DisableDelayedExpansion
chcp 65001 >nul
pushd "%~dp0" || exit /b 1
where py >nul 2>nul
if errorlevel 1 goto use_python
py -3.11 -c "import sys" >nul 2>nul
if errorlevel 1 goto use_python
py -3.11 -X utf8 "%~dp0start.py" %*
set "result=%ERRORLEVEL%"
goto finished
:use_python
where python >nul 2>nul
if errorlevel 1 goto python_missing
python -X utf8 "%~dp0start.py" %*
set "result=%ERRORLEVEL%"
goto finished
:python_missing
echo Python 3.11 is required. Install Python 3.11 and run this launcher again.
set "result=1"
:finished
popd
if not "%result%"=="0" echo Dafeiyu Presenter exited with code %result%.
pause
exit /b %result%
