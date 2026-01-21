@echo off
REM ============================================================
REM P0.3: Real-World Case Evaluation Script
REM Created: 2026-01-20
REM Description: Test model on authentic engineering scenarios
REM ============================================================

echo.
echo ================================================================================
echo Text-to-CadQuery P0.3: Real-World Case Testing
echo ================================================================================
echo.

cd /d E:\Text-to-CadQuery

REM Show menu
echo Please select mode:
echo.
echo   [1] Generate 50 default cases
echo   [2] Add cases interactively
echo   [3] Evaluate V3 model on real cases
echo   [4] View existing cases
echo   [0] Exit
echo.

set /p MODE="Enter choice [0-4]: "

if "%MODE%"=="0" goto :END
if "%MODE%"=="1" goto :GENERATE
if "%MODE%"=="2" goto :INTERACTIVE
if "%MODE%"=="3" goto :EVALUATE
if "%MODE%"=="4" goto :VIEW
goto :INVALID

:GENERATE
echo.
echo [GENERATE MODE] Creating 50 default real-world cases...
echo.
echo Categories:
echo   - Power Transmission (15 cases)
echo   - Connections (10 cases)
echo   - Structural (10 cases)
echo   - Fluid Systems (8 cases)
echo   - Mechanisms (7 cases)
echo.

call conda activate text-to-cad
python src\phase2\real_case_collector.py --generate-defaults

echo.
echo ✅ Default cases generated
echo 📁 Location: data\real_cases\cases.jsonl
echo.
echo Next step: Run evaluation with option [3]
pause
goto :END

:INTERACTIVE
echo.
echo [INTERACTIVE MODE] Adding cases manually...
echo.

call conda activate text-to-cad
python src\phase2\real_case_collector.py --interactive
goto :END

:EVALUATE
echo.
echo [EVALUATE MODE] Testing V3 model on real cases...
echo.

REM Check if cases exist
if not exist "data\real_cases\cases.jsonl" (
    echo ❌ No cases found!
    echo Please run option [1] to generate default cases first.
    echo.
    pause
    goto :END
)

REM Count cases
for /f %%i in ('find /c /v "" ^< data\real_cases\cases.jsonl') do set CASE_COUNT=%%i

echo Found %CASE_COUNT% real cases
echo.
set /p CONFIRM="Start evaluation? This will take 10-20 minutes. (Y/N): "
if /i not "%CONFIRM%"=="Y" goto :END

call conda activate text-to-cad
python src\phase2\real_case_collector.py --evaluate --max-cases 50

echo.
echo ================================================================================
echo Real-World Evaluation Complete!
echo ================================================================================
echo.
echo Results saved to:
echo   - evaluation_results\real_cases\real_cases_*.json
echo.
echo Key metrics to check:
echo   - Overall Pass@1 (compare with 90%% on synthetic data)
echo   - Performance gap between synthetic and real
echo   - Failure patterns by category and difficulty
echo.
pause
goto :END

:VIEW
echo.
echo [VIEW MODE] Listing existing cases...
echo.

if not exist "data\real_cases\cases.jsonl" (
    echo ❌ No cases found!
    echo Please run option [1] to generate cases first.
    pause
    goto :END
)

type data\real_cases\cases.jsonl | findstr /n "id.*instruction"
echo.
echo Full file: data\real_cases\cases.jsonl
pause
goto :END

:INVALID
echo.
echo ❌ Invalid choice. Please select 0-4.
pause
goto :END

:END
