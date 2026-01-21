@echo off
REM Phase 2.4: Two-Stage Assembly Training Script
REM This script runs the two-stage curriculum learning training

echo ================================================================================
echo Text-to-CadQuery Phase 2.4: Two-Stage Assembly Training
echo ================================================================================
echo.

REM Set conda environment path
set CONDA_ENV=C:\Users\bnbu2025\anaconda3\envs\text-to-cad

echo Using conda environment: text-to-cad
echo GPU: NVIDIA GeForce RTX 4090 D (48GB)
echo.

echo Starting training...
echo This will take approximately 3 hours on RTX 4090D
echo.

REM Run training script
"%CONDA_ENV%\python.exe" -m src.phase2.train_lora_assembly

echo.
echo ================================================================================
echo Training Complete!
echo ================================================================================
echo.
echo Checkpoints saved to:
echo   - Stage 1: checkpoints_assembly/stage1_adapter/
echo   - Stage 2: checkpoints_assembly/final_adapter/
echo.
echo Next step: Run evaluation with run_evaluation.bat
echo.

pause
