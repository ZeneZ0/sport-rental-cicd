
@echo off
setlocal EnableExtensions DisableDelayedExpansion

pushd "%~dp0.." || exit /b 1

echo ========================================
echo DEPLOY: Preparing application release
echo ========================================

if not defined PYTHON_EXE set "PYTHON_EXE=python"

if not defined DEPLOY_DIR set "DEPLOY_DIR=F:\DevOps\deployment"

if not defined BUILD_NUMBER set "BUILD_NUMBER=local-%RANDOM%-%RANDOM%"

set "RELEASE_DIR=%DEPLOY_DIR%\release-%BUILD_NUMBER%"
set "DATA_DIR=%DEPLOY_DIR%\data"

echo Build number: %BUILD_NUMBER%
echo Deployment directory: "%DEPLOY_DIR%"
echo Release directory: "%RELEASE_DIR%"

echo [1/5] Preparing deployment directories...

if not exist "%DEPLOY_DIR%\" mkdir "%DEPLOY_DIR%"
if not exist "%DEPLOY_DIR%\" goto :fail

if not exist "%DATA_DIR%\" mkdir "%DATA_DIR%"
if not exist "%DATA_DIR%\" goto :fail

if exist "%RELEASE_DIR%" (
    echo ERROR: Release directory already exists.
    goto :fail
)

mkdir "%RELEASE_DIR%"
if errorlevel 1 goto :fail

echo [2/5] Copying application files...

copy /Y "app.py" "%RELEASE_DIR%\app.py" >nul
if errorlevel 1 goto :fail

copy /Y "database.py" "%RELEASE_DIR%\database.py" >nul
if errorlevel 1 goto :fail

copy /Y "requirements.txt" "%RELEASE_DIR%\requirements.txt" >nul
if errorlevel 1 goto :fail

echo [3/5] Creating release virtual environment...

"%PYTHON_EXE%" -m venv "%RELEASE_DIR%\.venv"
if errorlevel 1 goto :fail

echo [4/5] Installing release dependencies...

"%RELEASE_DIR%\.venv\Scripts\python.exe" -m pip install -r "%RELEASE_DIR%\requirements.txt"
if errorlevel 1 goto :fail

"%RELEASE_DIR%\.venv\Scripts\python.exe" -m pip check
if errorlevel 1 goto :fail

echo [5/5] Updating current release pointer...

> "%DEPLOY_DIR%\current.tmp" echo(%RELEASE_DIR%
if errorlevel 1 goto :fail

move /Y "%DEPLOY_DIR%\current.tmp" "%DEPLOY_DIR%\current.txt" >nul
if errorlevel 1 goto :fail

echo ========================================
echo DEPLOY COMPLETED SUCCESSFULLY
echo Release: "%RELEASE_DIR%"
echo Data directory: "%DATA_DIR%"
echo Current release: "%DEPLOY_DIR%\current.txt"
echo ========================================

popd
endlocal
exit /b 0

:fail
echo ========================================
echo ERROR: DEPLOY FAILED
echo ========================================

popd
endlocal
exit /b 1
