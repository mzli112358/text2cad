@echo off
REM ============================================================
REM 论文图表生成脚本
REM Created: 2026-01-20
REM Description: 生成发表用的可视化图表和LaTeX表格
REM ============================================================

echo.
echo ================================================================================
echo Text-to-CadQuery: Paper Figure Generation
echo ================================================================================
echo.

cd /d E:\Text-to-CadQuery

REM 显示菜单
echo Please select figure type:
echo.
echo   [1] Baseline Comparison (Figure 1)
echo   [2] Performance Improvement (Figure 2)
echo   [3] Ablation Study (Figure 3)
echo   [4] Real vs Synthetic (Figure 4)
echo   [5] Generate ALL figures
echo   [6] Generate LaTeX tables only
echo   [0] Exit
echo.

set /p MODE="Enter choice [0-6]: "

if "%MODE%"=="0" goto :END
if "%MODE%"=="1" goto :BASELINE
if "%MODE%"=="2" goto :IMPROVEMENT
if "%MODE%"=="3" goto :ABLATION
if "%MODE%"=="4" goto :REAL_VS_SYNTHETIC
if "%MODE%"=="5" goto :ALL
if "%MODE%"=="6" goto :TABLES
goto :INVALID

:BASELINE
echo.
echo [FIGURE 1] Generating Baseline Comparison chart...
echo.

REM 检查数据文件
if not exist "evaluation_results\phase2_v3\evaluation_20260120_120059.json" (
    echo ❌ V3 evaluation results not found!
    echo Please run V3 evaluation first.
    pause
    goto :END
)

if not exist "evaluation_results\baseline\gpt4_results.json" (
    echo ⚠️  Baseline results not found!
    echo Please run Baseline evaluation first (P0.1 experiment).
    echo.
    echo Skipping Baseline comparison figure...
    pause
    goto :END
)

call conda activate text-to-cad
python src\phase2\visualize_results.py --mode baseline --output docs\figures\baseline_comparison.pdf
echo.
echo ✅ Figure saved to: docs\figures\baseline_comparison.pdf
pause
goto :END

:IMPROVEMENT
echo.
echo [FIGURE 2] Generating Performance Improvement visualization...
echo.

if not exist "evaluation_results\baseline\gpt4_results.json" (
    echo ⚠️  Baseline results not available. Cannot generate improvement chart.
    pause
    goto :END
)

call conda activate text-to-cad
python src\phase2\visualize_results.py --mode improvement --output docs\figures\performance_improvement.pdf
echo.
echo ✅ Figure saved to: docs\figures\performance_improvement.pdf
pause
goto :END

:ABLATION
echo.
echo [FIGURE 3] Generating Ablation Study curves...
echo.

REM 检查消融实验结果
if not exist "evaluation_results\ablation\ablation_comparison_*.json" (
    echo ⚠️  Ablation study results not found!
    echo Please run ablation experiments first (P0.2).
    pause
    goto :END
)

call conda activate text-to-cad
python src\phase2\visualize_results.py --mode ablation --output docs\figures\ablation_study.pdf
echo.
echo ✅ Figure saved to: docs\figures\ablation_study.pdf
pause
goto :END

:REAL_VS_SYNTHETIC
echo.
echo [FIGURE 4] Generating Real vs Synthetic comparison...
echo.

REM 检查真实案例结果
if not exist "evaluation_results\real_cases\real_cases_*.json" (
    echo ⚠️  Real case evaluation results not found!
    echo Please run real case testing first (P0.3).
    pause
    goto :END
)

call conda activate text-to-cad
python src\phase2\visualize_results.py --mode real_vs_synthetic --output docs\figures\real_vs_synthetic.pdf
echo.
echo ✅ Figure saved to: docs\figures\real_vs_synthetic.pdf
pause
goto :END

:ALL
echo.
echo [ALL FIGURES] Generating all paper figures...
echo.

REM 检查所有数据文件
set MISSING=0

if not exist "evaluation_results\phase2_v3\evaluation_20260120_120059.json" (
    echo ❌ V3 results missing
    set MISSING=1
)

if not exist "evaluation_results\baseline\gpt4_results.json" (
    echo ⚠️  Baseline results missing (Figure 1-2 will be skipped)
)

if not exist "evaluation_results\ablation\ablation_comparison_*.json" (
    echo ⚠️  Ablation results missing (Figure 3 will be skipped)
)

if not exist "evaluation_results\real_cases\real_cases_*.json" (
    echo ⚠️  Real case results missing (Figure 4 will be skipped)
)

if %MISSING%==1 (
    echo.
    echo ❌ Cannot proceed without V3 evaluation results.
    pause
    goto :END
)

echo.
echo Generating available figures...
echo.

call conda activate text-to-cad
python src\phase2\visualize_results.py --mode all --output docs\figures\

echo.
echo ================================================================================
echo Figure Generation Complete!
echo ================================================================================
echo.
echo Output directory: docs\figures\
echo.
echo Files:
dir /b docs\figures\*.pdf
echo.
pause
goto :END

:TABLES
echo.
echo [LaTeX TABLES] Generating LaTeX tables for paper...
echo.

call conda activate text-to-cad
python src\phase2\visualize_results.py --mode tables --output docs\tables\

echo.
echo ✅ LaTeX tables saved to: docs\tables\
echo.
echo Files:
dir /b docs\tables\*.tex
echo.
echo Usage in LaTeX:
echo   \input{tables/baseline_comparison.tex}
echo   \input{tables/ablation_results.tex}
echo.
pause
goto :END

:INVALID
echo.
echo ❌ Invalid choice. Please select 0-6.
pause
goto :END

:END
