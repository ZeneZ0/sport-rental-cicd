
@echo off
setlocal EnableExtensions DisableDelayedExpansion

pushd "%~dp0.." || exit /b 1

echo ========================================
echo SETUP: Preparing Python environment
echo ========================================

if not defined PYTHON_EXE set "PYTHON_EXE=python"

echo [1/4] Checking Python...

"%PYTHON_EXE%" --version
if errorlevel 1 goto :fail

echo [2/4] Checking virtual environment...

if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment...
    "%PYTHON_EXE%" -m venv ".venv"
    if errorlevel 1 goto :fail
) else (
    echo Virtual environment already exists.
)

echo [3/4] Installing dependencies...

".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto :fail

echo [4/4] Checking installed dependencies...

".venv\Scripts\python.exe" -m pip check
if errorlevel 1 goto :fail

echo ========================================
echo SETUP COMPLETED SUCCESSFULLY
echo ========================================

popd
endlocal
exit /b 0

:fail
echo ========================================
echo ERROR: SETUP FAILED
echo ========================================

popd
endlocal
exit /b 1
