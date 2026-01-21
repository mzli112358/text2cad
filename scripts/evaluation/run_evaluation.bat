@echo off
REM Phase 2.5: Assembly Evaluation Script
REM This script runs the four-level evaluation system

echo ================================================================================
echo Text-to-CadQuery Phase 2.5: Assembly Evaluation
echo ================================================================================
echo.

REM Set conda environment path
set CONDA_ENV=C:\Users\bnbu2025\anaconda3\envs\text-to-cad

echo Using conda environment: text-to-cad
echo.

echo Starting evaluation on test dataset (400 samples)...
echo This will take approximately 1 hour
echo.

REM Run evaluation script
"%CONDA_ENV%\python.exe" -m src.phase2.evaluate_assembly

echo.
echo ================================================================================
echo Evaluation Complete!
echo ================================================================================
echo.
echo Results saved to:
echo   - evaluation_results/evaluation_YYYYMMDD_HHMMSS.json
echo   - evaluation_results/failures_YYYYMMDD_HHMMSS.json
echo.

pause
