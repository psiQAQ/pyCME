@echo off
chcp 65001 >nul
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1

rem Use this checkout's environment without installing or updating packages.
if not exist ".venv\Scripts\python.exe" (
    echo The project Python environment is missing.
    echo See "Installation from source" in README.md and set up the desktop dependencies.
    set "rc=1"
    goto done
)

".venv\Scripts\python.exe" -B -X utf8 pycme_app.py
set "rc=%errorlevel%"

:done
popd
if not "%rc%"=="0" set /p "unused=Press Enter to close."
exit /b %rc%
