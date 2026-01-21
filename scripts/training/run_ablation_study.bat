@echo off
REM ============================================================
REM P0.2: Ablation Study Execution Script
REM Created: 2026-01-20
REM Description: Run ablation studies to validate design choices
REM ============================================================

echo.
echo ================================================================================
echo Text-to-CadQuery P0.2: Ablation Study
echo ================================================================================
echo.
echo This script will run ablation experiments to test:
echo   1. Curriculum Learning (Phase1+Phase2 vs Phase2-only)
echo   2. Data Scale (25%%, 50%%, 75%%, 100%%)
echo   3. Training Stages (Single-stage vs Two-stage)
echo.
echo ⚠️  WARNING: Full ablation study requires significant computation:
echo   - 6 configurations × ~30min training = 3 hours
echo   - GPU memory: 48GB recommended
echo   - Storage: ~5GB for checkpoints
echo.
echo ================================================================================
echo.

cd /d E:\Text-to-CadQuery

REM Show menu
echo Please select ablation mode:
echo.
echo   [1] DRY RUN - Create scripts only (no training)
echo   [2] Quick Test - Run baseline only
echo   [3] Curriculum Study - Test curriculum learning variants
echo   [4] Data Scale Study - Test different data sizes
echo   [5] Full Study - Run all ablations (3 hours)
echo   [0] Exit
echo.

set /p MODE="Enter choice [0-5]: "

if "%MODE%"=="0" goto :END
if "%MODE%"=="1" goto :DRY_RUN
if "%MODE%"=="2" goto :QUICK
if "%MODE%"=="3" goto :CURRICULUM
if "%MODE%"=="4" goto :DATA_SCALE
if "%MODE%"=="5" goto :FULL
goto :INVALID

:DRY_RUN
echo.
echo [DRY RUN MODE] Creating scripts without training...
echo.
call conda activate text-to-cad
python src\phase2\ablation_study.py --dry-run
goto :SUCCESS

:QUICK
echo.
echo [QUICK TEST] Running baseline configuration only...
echo.
call conda activate text-to-cad
python src\phase2\ablation_study.py --configs baseline
goto :SUCCESS

:CURRICULUM
echo.
echo [CURRICULUM STUDY] Testing curriculum learning variants...
echo Configurations: baseline, no_curriculum, curriculum_50_50, single_stage
echo.
call conda activate text-to-cad
python src\phase2\ablation_study.py --configs baseline no_curriculum curriculum_50_50 single_stage
goto :SUCCESS

:DATA_SCALE
echo.
echo [DATA SCALE STUDY] Testing different data sizes...
echo Configurations: data_25, data_50, data_75, baseline
echo.
call conda activate text-to-cad
python src\phase2\ablation_study.py --configs data_25 data_50 data_75 baseline
goto :SUCCESS

:FULL
echo.
echo [FULL STUDY] Running all ablation configurations...
echo This will take approximately 3 hours.
echo.
set /p CONFIRM="Are you sure? (Y/N): "
if /i not "%CONFIRM%"=="Y" goto :END

call conda activate text-to-cad
python src\phase2\ablation_study.py
goto :SUCCESS

:INVALID
echo.
echo ❌ Invalid choice. Please select 0-5.
pause
goto :END

:SUCCESS
echo.
echo ================================================================================
echo Ablation Study Complete!
echo ================================================================================
echo.
echo Results saved to:
echo   - evaluation_results\ablation\*_results.json
echo   - evaluation_results\ablation\ablation_comparison_*.json
echo.
echo Checkpoints saved to:
echo   - checkpoints\phase2\ablation\*_final\
echo.
echo Next steps:
echo   1. Review comparison table above
echo   2. Analyze which design choices matter most
echo   3. Include findings in P0.2 section of paper
echo.
pause
goto :END

:END
