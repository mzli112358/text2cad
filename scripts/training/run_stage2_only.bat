@echo off
REM Run Stage 2 Training Only (Stage 1 already complete)

echo ================================================================================
echo Text-to-CadQuery Phase 2.4: Stage 2 Training Only
echo ================================================================================
echo.

REM Set conda environment path
set CONDA_ENV=C:\Users\bnbu2025\anaconda3\envs\text-to-cad

echo Using conda environment: text-to-cad
echo GPU: NVIDIA GeForce RTX 4090 D (48GB)
echo.

echo Starting Stage 2 training (100%% assemblies, 3 epochs)...
echo This will take approximately 2 hours on RTX 4090D
echo.

REM Run Stage 2 only
"%CONDA_ENV%\python.exe" run_stage2_only.py

echo.
echo ================================================================================
echo Stage 2 Training Complete!
echo ================================================================================
echo.
echo Final checkpoint saved to: checkpoints_assembly/final_adapter/
echo.
echo Next step: Run evaluation with run_evaluation.bat
echo.

pause
