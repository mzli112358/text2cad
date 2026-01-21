@echo off
REM ============================================================
REM Baseline Evaluation Setup Checker
REM Created: 2026-01-20
REM Description: Check if everything is ready for P0.1 experiments
REM ============================================================

echo.
echo ================================================================================
echo P0.1 Baseline Evaluation - Setup Checker
echo ================================================================================
echo.

cd /d E:\Text-to-CadQuery

REM Check 1: API Key
echo [1/6] Checking OpenRouter API Key...
if "%OPENROUTER_API_KEY%"=="" (
    echo   ❌ FAIL: OPENROUTER_API_KEY not set
    echo.
    echo   Please follow the setup guide:
    echo   docs\guides\OPENROUTER_SETUP.md
    echo.
    set /a FAIL_COUNT+=1
) else (
    echo   ✅ PASS: API Key detected (%OPENROUTER_API_KEY:~0,20%...)
)
echo.

REM Check 2: Test Data
echo [2/6] Checking test data...
if exist "data\phase2\v3\test_dataset_assembly_v3.jsonl" (
    echo   ✅ PASS: Test data found
) else (
    echo   ❌ FAIL: Test data not found
    echo   Expected: data\phase2\v3\test_dataset_assembly_v3.jsonl
    set /a FAIL_COUNT+=1
)
echo.

REM Check 3: Few-shot Examples
echo [3/6] Checking few-shot examples...
if exist "src\phase2\few_shot_examples.py" (
    echo   ✅ PASS: Few-shot examples file found
) else (
    echo   ❌ FAIL: few_shot_examples.py not found
    set /a FAIL_COUNT+=1
)
echo.

REM Check 4: Baseline Evaluation Script
echo [4/6] Checking baseline evaluation script...
if exist "src\phase2\evaluate_baseline.py" (
    echo   ✅ PASS: Baseline evaluation script found
) else (
    echo   ❌ FAIL: evaluate_baseline.py not found
    set /a FAIL_COUNT+=1
)
echo.

REM Check 5: Python Environment
echo [5/6] Checking Python environment...
call conda activate text-to-cad 2>nul
if %errorlevel% neq 0 (
    echo   ❌ FAIL: conda environment 'text-to-cad' not found
    set /a FAIL_COUNT+=1
) else (
    python --version >nul 2>&1
    if %errorlevel% neq 0 (
        echo   ❌ FAIL: Python not accessible
        set /a FAIL_COUNT+=1
    ) else (
        echo   ✅ PASS: Python environment ready
    )
)
echo.

REM Check 6: OpenAI Package
echo [6/6] Checking OpenAI package...
python -c "import openai" 2>nul
if %errorlevel% neq 0 (
    echo   ❌ FAIL: openai package not installed
    echo.
    echo   Please install: pip install openai
    set /a FAIL_COUNT+=1
) else (
    echo   ✅ PASS: openai package installed
)
echo.

REM Summary
echo ================================================================================
echo Setup Check Summary
echo ================================================================================
echo.

if %FAIL_COUNT%==0 (
    echo ✅ ALL CHECKS PASSED!
    echo.
    echo You are ready to run baseline evaluation.
    echo.
    echo Next step:
    echo   Run: scripts\evaluation\run_baseline_evaluation.bat
    echo.
    echo Estimated cost: ¥6-13 (100 samples)
    echo Estimated time: 20-30 minutes
) else (
    echo ❌ %FAIL_COUNT% CHECK(S) FAILED
    echo.
    echo Please fix the issues above before running baseline evaluation.
    echo.
    echo Refer to: docs\guides\OPENROUTER_SETUP.md for setup instructions
)
echo.
echo ================================================================================
echo.

pause
