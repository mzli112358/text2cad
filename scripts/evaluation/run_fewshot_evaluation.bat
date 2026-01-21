@echo off
REM Run Few-shot Evaluation on Fine-tuned Model
REM This script evaluates the DeepSeek-Coder 6.7B + LoRA model with few-shot prompting

echo ================================================================================
echo Text-to-CadQuery Phase 2: Few-shot Evaluation
echo ================================================================================
echo.

REM Activate conda environment
echo Activating conda environment: text-to-cad
call conda activate text-to-cad

REM Navigate to project root
cd /d F:\Text-to-CadQuery

REM Run evaluation
echo.
echo Running evaluation with few-shot prompting on 800 samples...
echo This may take 30-40 minutes. Please be patient.
echo.

python -m src.phase2.evaluate_assembly

REM Check exit code
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo ❌ Evaluation failed with error code %ERRORLEVEL%
    pause
    exit /b %ERRORLEVEL%
)

echo.
echo ================================================================================
echo ✅ Evaluation Complete!
echo ================================================================================
pause
