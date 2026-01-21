@echo off
REM ============================================================
REM P0.1: Baseline Model Evaluation Script
REM Created: 2026-01-20
REM Description: Evaluate GPT-4, Claude 3.5, DeepSeek-V3 with Few-shot
REM ============================================================

echo.
echo ================================================================================
echo Text-to-CadQuery P0.1: Baseline Model Evaluation
echo ================================================================================
echo.
echo This script will evaluate baseline models using OpenRouter API:
echo   - GPT-4 Turbo (¥4-8 for 100 samples)
echo   - Claude 3.5 Sonnet (¥2-4 for 100 samples)
echo   - DeepSeek-V3 (¥0.2-0.5 for 100 samples)
echo.
echo Total estimated cost: ¥6-13 (100 samples)
echo Expected time: 20-30 minutes
echo.
echo ================================================================================
echo.

REM Navigate to project root
cd /d E:\Text-to-CadQuery

REM Check if API key is set
if "%OPENROUTER_API_KEY%"=="" (
    echo.
    echo ================================================================================
    echo ERROR: OPENROUTER_API_KEY not set!
    echo ================================================================================
    echo.
    echo Please follow these steps:
    echo.
    echo 1. Register at https://openrouter.ai/
    echo 2. Get your API key from the dashboard
    echo 3. Set the environment variable:
    echo.
    echo    For this session only:
    echo      set OPENROUTER_API_KEY=sk-or-v1-YOUR_KEY_HERE
    echo.
    echo    OR permanently (requires restart):
    echo      setx OPENROUTER_API_KEY "sk-or-v1-YOUR_KEY_HERE"
    echo.
    echo 4. Re-run this script
    echo.
    pause
    exit /b 1
)

echo [1/2] API key detected: %OPENROUTER_API_KEY:~0,20%...
echo.

REM Activate conda environment
echo [2/2] Activating conda environment...
call conda activate text-to-cad
if %errorlevel% neq 0 (
    echo.
    echo ERROR: Failed to activate conda environment 'text-to-cad'
    pause
    exit /b 1
)
echo Done!
echo.

REM Run baseline evaluation
echo.
echo ================================================================================
echo Starting Baseline Evaluation (this will take 20-30 minutes)
echo ================================================================================
echo.

python src\phase2\evaluate_baseline.py

if %errorlevel% neq 0 (
    echo.
    echo ================================================================================
    echo ERROR: Evaluation failed with error code %errorlevel%
    echo ================================================================================
    echo.
    echo Possible issues:
    echo   1. Invalid API key
    echo   2. OpenRouter API rate limit
    echo   3. Network connection issue
    echo   4. Missing dependencies (pip install openai)
    echo.
    pause
    exit /b %errorlevel%
)

REM Success
echo.
echo ================================================================================
echo Baseline Evaluation Complete!
echo ================================================================================
echo.
echo Results saved to:
echo   - evaluation_results\baseline\gpt4-turbo_*.json
echo   - evaluation_results\baseline\claude35_*.json
echo   - evaluation_results\baseline\deepseek-v3_*.json
echo.
echo Next steps:
echo   1. Review the comparison summary above
echo   2. Check individual result files for detailed analysis
echo   3. Compare with V3 model results (should be 88-92%% Pass@1_full)
echo   4. Calculate performance improvement (V3 vs baselines)
echo.
pause
