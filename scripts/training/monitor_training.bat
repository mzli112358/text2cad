@echo off
REM =============================================================================
REM Training Progress Monitor
REM =============================================================================
REM
REM This script shows the most recent training logs and progress
REM =============================================================================

cd /d "%~dp0..\.."

echo.
echo ================================================================================
echo Text-to-CadQuery Training Progress Monitor
echo ================================================================================
echo.

REM Check for log files
echo Searching for recent training logs...
echo.

REM Find most recent stage1 log
for /f "delims=" %%i in ('dir /b /o-d logs\training\phase2_stage1_v3_*.log 2^>nul') do (
    set "LATEST_STAGE1=logs\training\%%i"
    goto :found_stage1
)
:found_stage1

REM Find most recent stage2 log
for /f "delims=" %%i in ('dir /b /o-d logs\training\phase2_stage2_v3_*.log 2^>nul') do (
    set "LATEST_STAGE2=logs\training\%%i"
    goto :found_stage2
)
:found_stage2

if defined LATEST_STAGE1 (
    echo [Stage 1 Log] %LATEST_STAGE1%
    echo ----------------------------------------
    tail -n 20 "%LATEST_STAGE1%" 2>nul || (
        REM If tail is not available, use PowerShell
        powershell -Command "Get-Content '%LATEST_STAGE1%' -Tail 20"
    )
    echo.
) else (
    echo [Stage 1] No log files found yet.
    echo.
)

if defined LATEST_STAGE2 (
    echo [Stage 2 Log] %LATEST_STAGE2%
    echo ----------------------------------------
    tail -n 20 "%LATEST_STAGE2%" 2>nul || (
        powershell -Command "Get-Content '%LATEST_STAGE2%' -Tail 20"
    )
    echo.
) else (
    echo [Stage 2] No log files found yet (starts after Stage 1).
    echo.
)

echo ================================================================================
echo Checkpoint Status
echo ================================================================================
echo.

if exist "checkpoints\phase2\v3\stage1_adapter" (
    echo [Stage 1 Checkpoint] EXISTS
    dir /b checkpoints\phase2\v3\stage1_adapter 2>nul
) else (
    echo [Stage 1 Checkpoint] Not created yet
)
echo.

if exist "checkpoints\phase2\v3\final_adapter" (
    echo [Final Checkpoint] EXISTS
    dir /b checkpoints\phase2\v3\final_adapter 2>nul
) else (
    echo [Final Checkpoint] Not created yet
)
echo.

echo ================================================================================
echo.
echo Press any key to refresh, or Ctrl+C to exit...
pause > nul
goto :eof
