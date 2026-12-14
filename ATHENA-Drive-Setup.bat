@echo off
setlocal DisableDelayedExpansion
python -E -s -S -B "%~dp0compiler\athena_setup.py"
set "result=%errorlevel%"
if not "%result%"=="0" echo Setup failed. Check Python 3.11 or later and the drive guide.
pause
exit /b %result%
