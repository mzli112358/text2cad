@echo off
REM ============================================================================
REM Phase 3 Self-Correction Pipeline Evaluation
REM ============================================================================
REM
REM This script evaluates the Phase 3 self-correction loop on test data.
REM It measures Pass@1, Pass@2, and Pass@3 metrics.
REM
REM Usage:
REM   run_phase3_evaluation.bat [mini|test|full] [max_attempts]
REM
REM Examples:
REM   run_phase3_evaluation.bat mini 3       # Quick test on 50 samples
REM   run_phase3_evaluation.bat test 3       # Full test on 400 samples
REM   run_phase3_evaluation.bat              # Default: mini with 3 attempts
REM
REM ============================================================================

setlocal

REM Set working directory
cd /d F:\Text-to-CadQuery

REM Parse arguments
set MODE=%1
set MAX_ATTEMPTS=%2

REM Default values
if "%MODE%"=="" set MODE=mini
if "%MAX_ATTEMPTS%"=="" set MAX_ATTEMPTS=3

REM Determine dataset path
if "%MODE%"=="mini" (
    set DATASET=data/phase2/v3/mini_dataset_assembly_v3.jsonl
    set LIMIT=50
    echo [INFO] Running on MINI dataset (50 samples)
) else if "%MODE%"=="test" (
    set DATASET=data/phase2/v3/test_dataset_assembly_v3.jsonl
    set LIMIT=400
    echo [INFO] Running on TEST dataset (400 samples)
) else if "%MODE%"=="full" (
    set DATASET=data/phase2/v3/test_dataset_assembly_v3.jsonl
    set LIMIT=
    echo [INFO] Running on FULL dataset (800 samples)
) else (
    echo [ERROR] Invalid mode: %MODE%
    echo Usage: run_phase3_evaluation.bat [mini^|test^|full] [max_attempts]
    exit /b 1
)

echo.
echo ============================================================================
echo Phase 3 Self-Correction Pipeline Evaluation
echo ============================================================================
echo   Mode: %MODE%
echo   Dataset: %DATASET%
echo   Max attempts: %MAX_ATTEMPTS%
echo   Output: evaluation_results/phase3/
echo ============================================================================
echo.

REM Activate conda environment
echo [INFO] Activating conda environment...
call conda activate text-to-cad
if errorlevel 1 (
    echo [ERROR] Failed to activate conda environment 'text-to-cad'
    exit /b 1
)

REM Check GPU
echo [INFO] Checking GPU availability...
python -c "import torch; print(f'GPU available: {torch.cuda.is_available()}'); print(f'GPU: {torch.cuda.get_device_name(0) if torch.cuda.is_available() else \"None\"}')"

REM Run evaluation
echo.
echo [INFO] Starting evaluation...
echo.

if "%LIMIT%"=="" (
    python src/phase3/evaluate_self_correction.py ^
        --dataset %DATASET% ^
        --max-attempts %MAX_ATTEMPTS% ^
        --output evaluation_results/phase3
) else (
    python src/phase3/evaluate_self_correction.py ^
        --dataset %DATASET% ^
        --max-attempts %MAX_ATTEMPTS% ^
        --limit %LIMIT% ^
        --output evaluation_results/phase3
)

set EXIT_CODE=%errorlevel%

echo.
echo ============================================================================
if %EXIT_CODE%==0 (
    echo Evaluation completed successfully!
) else (
    echo Evaluation completed with errors (exit code: %EXIT_CODE%^)
)
echo ============================================================================
echo.
echo Results saved to: evaluation_results/phase3/
echo.

REM Keep window open
pause

exit /b %EXIT_CODE%
