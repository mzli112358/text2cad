@echo off
REM ============================================================
REM Phase 2 V3 Model Evaluation Script
REM Created: 2026-01-20
REM Description: Run 4-level evaluation on V3 trained model
REM ============================================================

echo.
echo ================================================================================
echo Text-to-CadQuery Phase 2 V3 Evaluation
echo ================================================================================
echo.
echo This script will:
echo   1. Activate conda environment (text-to-cad)
echo   2. Run evaluation on 800 test samples
echo   3. Generate detailed results and failure analysis
echo.
echo Expected time: 30-40 minutes
echo.
echo ================================================================================
echo.

REM Navigate to project root
cd /d E:\Text-to-CadQuery

REM Activate conda environment
echo [1/3] Activating conda environment...
call conda activate text-to-cad
if %errorlevel% neq 0 (
    echo.
    echo ERROR: Failed to activate conda environment 'text-to-cad'
    echo Please ensure:
    echo   1. Anaconda/Miniconda is installed
    echo   2. Environment 'text-to-cad' exists
    echo   3. Run: conda create -n text-to-cad python=3.10
    echo.
    pause
    exit /b 1
)
echo Done!
echo.

REM Check if required files exist
echo [2/3] Checking required files...

if not exist "checkpoints\phase2\v3\final_adapter" (
    echo ERROR: Model checkpoint not found at: checkpoints\phase2\v3\final_adapter
    echo Please ensure V3 training is completed.
    pause
    exit /b 1
)

if not exist "data\phase2\v3\test_dataset_assembly_v3.jsonl" (
    echo ERROR: Test data not found at: data\phase2\v3\test_dataset_assembly_v3.jsonl
    echo Please ensure V3 data generation is completed.
    pause
    exit /b 1
)

echo   [OK] Model checkpoint found
echo   [OK] Test dataset found (800 samples)
echo Done!
echo.

REM Run evaluation
echo [3/3] Starting evaluation...
echo.
echo ================================================================================
echo Evaluation Progress (this will take 30-40 minutes)
echo ================================================================================
echo.

python src\phase2\evaluate_assembly.py

if %errorlevel% neq 0 (
    echo.
    echo ================================================================================
    echo ERROR: Evaluation failed with error code %errorlevel%
    echo ================================================================================
    echo.
    echo Please check:
    echo   1. CUDA/GPU is available
    echo   2. All dependencies are installed (torch, transformers, peft, cadquery)
    echo   3. Sufficient GPU memory (at least 16GB)
    echo.
    pause
    exit /b %errorlevel%
)

REM Success
echo.
echo ================================================================================
echo Evaluation Complete!
echo ================================================================================
echo.
echo Results saved to:
echo   - Detailed results: evaluation_results\phase2_v3\evaluation_*.json
echo   - Failure analysis: evaluation_results\phase2_v3\failures_*.json
echo.
echo Next steps:
echo   1. Review the evaluation report above
echo   2. Check Pass@1_level4 (Full Correctness) rate
echo   3. If rate >= 90%%: Proceed to P0 experiments (baseline comparison)
echo   4. If rate < 90%%: Analyze failure cases and improve
echo.
pause
