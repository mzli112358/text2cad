@echo off
REM Quick Test Script - Uses mini dataset for fast verification
REM Useful for testing before full training/evaluation

echo ================================================================================
echo Text-to-CadQuery: Quick Test (Mini Dataset)
echo ================================================================================
echo.

REM Set conda environment path
set CONDA_ENV=C:\Users\bnbu2025\anaconda3\envs\text-to-cad

echo 1. Environment Check
"%CONDA_ENV%\python.exe" check_environment.py

if errorlevel 1 (
    echo.
    echo Error: Environment check failed!
    pause
    exit /b 1
)

echo.
echo ================================================================================
echo 2. Testing Assembly Solver
echo ================================================================================
echo.

"%CONDA_ENV%\python.exe" -m src.phase2.assembly_solver_v2

echo.
echo ================================================================================
echo 3. Running Unit Tests
echo ================================================================================
echo.

"%CONDA_ENV%\python.exe" -m pytest tests/ -v

echo.
echo ================================================================================
echo Quick Test Complete!
echo ================================================================================
echo.
echo If all tests passed, you can proceed with:
echo   - run_training.bat (full training, ~3 hours)
echo   - run_evaluation.bat (full evaluation, ~1 hour)
echo.

pause
