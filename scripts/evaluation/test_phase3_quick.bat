@echo off
REM ============================================================================
REM Phase 3 Quick Test Script
REM ============================================================================
REM
REM This script runs a quick test of the Phase 3 self-correction pipeline
REM on just 3 samples to verify everything works before full evaluation.
REM
REM ============================================================================

setlocal

cd /d F:\Text-to-CadQuery

echo.
echo ============================================================================
echo Phase 3 Quick Test (3 samples)
echo ============================================================================
echo.

REM Activate conda environment
call conda activate text-to-cad
if errorlevel 1 (
    echo [ERROR] Failed to activate conda environment
    exit /b 1
)

REM Run quick test
python src/phase3/self_correction_pipeline.py

set EXIT_CODE=%errorlevel%

echo.
echo ============================================================================
if %EXIT_CODE%==0 (
    echo Quick test completed successfully!
    echo You can now run the full evaluation:
    echo   scripts\evaluation\run_phase3_evaluation.bat mini
) else (
    echo Quick test failed! Please check the errors above.
)
echo ============================================================================
echo.

pause
exit /b %EXIT_CODE%
