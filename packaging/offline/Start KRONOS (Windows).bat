@echo off
title KRONOS
pushd "%~dp0"
if defined KRONOS_DRIVE goto drive
node -v >nul 2>nul
if not errorlevel 1 goto usenode
py -3 -c "pass" >nul 2>nul
if not errorlevel 1 goto usepy
python -c "pass" >nul 2>nul
if not errorlevel 1 goto usepython
goto usepowershell

:usenode
node "server\serve.mjs"
goto done

:usepy
py -3 "server\serve.py"
goto done

:usepython
python "server\serve.py"
goto done

:usepowershell
powershell -NoProfile -ExecutionPolicy Bypass -File "server\serve.ps1" "%CD%\app"
goto done

:drive
echo Local drive saving requested. Python 3.11 or later is required.
py -3 -c "import sys; sys.exit(sys.version_info < (3,11))" >nul 2>nul
if errorlevel 1 goto drivepython
py -3 -I -B "server\serve.py"
goto done
:drivepython
python -c "import sys; sys.exit(sys.version_info < (3,11))" >nul 2>nul
if errorlevel 1 goto missing
python -I -B "server\serve.py"
goto done
:missing
echo Cannot save to the drive. Ask IT about Python 3.11 or later.
:done
popd
echo.
echo KRONOS has stopped. You can close this window.
pause
