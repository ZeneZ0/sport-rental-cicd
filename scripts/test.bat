
@echo off
setlocal EnableExtensions DisableDelayedExpansion

pushd "%~dp0.." || exit /b 1

echo ========================================
echo TEST: Running automated API tests
echo ========================================

echo [1/3] Preparing reports directory...

if not exist "reports\" mkdir "reports"
if not exist "reports\" goto :fail

echo [2/3] Removing previous test report...

if exist "reports\results.xml" (
    del /f /q "reports\results.xml"
)

if exist "reports\results.xml" goto :fail

if not exist ".venv\Scripts\python.exe" (
    echo ERROR: Virtual environment not found.
    echo Run scripts\setup.bat first.
    goto :fail
)

echo [3/3] Running pytest...

".venv\Scripts\python.exe" -m pytest tests/ -v --junitxml=reports/results.xml

set "TEST_RESULT=%ERRORLEVEL%"

if not "%TEST_RESULT%"=="0" goto :test_failed

if not exist "reports\results.xml" goto :fail

echo ========================================
echo ALL TESTS PASSED SUCCESSFULLY
echo Report: reports\results.xml
echo ========================================

popd
endlocal
exit /b 0

:test_failed
echo ========================================
echo ERROR: AUTOMATED TESTS FAILED
echo Exit code: %TEST_RESULT%
echo ========================================

popd
endlocal & exit /b %TEST_RESULT%

:fail
echo ========================================
echo ERROR: TEST SCRIPT FAILED
echo ========================================

popd
endlocal
exit /b 1
