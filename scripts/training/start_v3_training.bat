@echo off
REM =============================================================================
REM Phase 2 V3 Training Launcher
REM =============================================================================
REM
REM This script starts the complete two-stage training process for Phase 2 V3
REM
REM Requirements:
REM   - Conda environment 'text-to-cad' with PyTorch and transformers
REM   - DeepSeek Coder 6.7B model in models/
REM   - Training data in data/phase1/ and data/phase2/v3/
REM   - ~30GB disk space for checkpoints
REM   - NVIDIA GPU with ~30GB VRAM
REM
REM Estimated time: 3-6 hours
REM =============================================================================

echo.
echo ================================================================================
echo Text-to-CadQuery Phase 2 V3 Training
echo ================================================================================
echo.
echo This will start a LONG-RUNNING training process (3-6 hours).
echo.
echo Press Ctrl+C to cancel, or any other key to continue...
pause > nul

REM Navigate to project root
cd /d "%~dp0..\.."

REM Activate conda environment
echo.
echo [Step 1/3] Activating conda environment 'text-to-cad'...
call conda activate text-to-cad
if errorlevel 1 (
    echo ERROR: Failed to activate conda environment!
    echo Please run: conda activate text-to-cad
    pause
    exit /b 1
)

REM Verify environment
echo.
echo [Step 2/3] Verifying environment...
python -c "import torch; print(f'PyTorch: {torch.__version__}'); print(f'CUDA: {torch.cuda.is_available()}')"
if errorlevel 1 (
    echo ERROR: PyTorch not found or CUDA not available!
    echo Please check your environment setup.
    pause
    exit /b 1
)

REM Start training
echo.
echo [Step 3/3] Starting training...
echo.
echo ================================================================================
echo Training Log Location:
echo   logs/training/phase2_stage1_v3_YYYYMMDD_HHMMSS.log
echo   logs/training/phase2_stage2_v3_YYYYMMDD_HHMMSS.log
echo.
echo Checkpoints will be saved to:
echo   checkpoints/phase2/v3/stage1_adapter/
echo   checkpoints/phase2/v3/final_adapter/
echo.
echo You can monitor progress by checking the log files.
echo ================================================================================
echo.
echo Starting training... (This will take 3-6 hours)
echo.

python src/phase2/train_lora_assembly_v3.py --version v3

echo.
echo ================================================================================
echo Training Complete!
echo ================================================================================
echo.
echo Check the logs and checkpoints directories for results.
echo.
pause
