@echo off
REM Quick script to check evaluation progress

echo ================================================================================
echo Evaluation Progress Check
echo ================================================================================
echo.

REM Find the latest output file
set OUTPUT_FILE=C:\Users\bnbu2025\AppData\Local\Temp\claude\E--Text-to-CadQuery\tasks\b024319.output

echo Output file: %OUTPUT_FILE%
echo.

REM Show last 30 lines
echo Latest progress:
echo --------------------------------------------------------------------------------
tail -30 "%OUTPUT_FILE%" 2>nul || (
    echo Error: Cannot read output file
    echo The evaluation might not have started yet.
)

echo.
echo ================================================================================
echo.
echo Press any key to refresh...
pause >nul
goto :EOF
