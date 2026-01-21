@echo off
chcp 65001 >nul
echo ========================================
echo Text-to-CAD Assembly Demo
echo ========================================
echo.

cd /d "%~dp0"

REM 激活conda环境
echo 正在激活conda环境: text-to-cad
call conda activate text-to-cad
if errorlevel 1 (
    echo [错误] 无法激活conda环境 text-to-cad
    echo 请确保已创建该环境: conda create -n text-to-cad python=3.11
    pause
    exit /b 1
)

REM 检查并安装依赖
echo.
echo 正在检查依赖包...
python -c "import flask" 2>nul
if errorlevel 1 (
    echo [安装] flask 未安装，正在安装...
    pip install flask
    if errorlevel 1 (
        echo [错误] flask 安装失败
        pause
        exit /b 1
    )
) else (
    echo [OK] flask 已安装
)

python -c "import flask_cors" 2>nul
if errorlevel 1 (
    echo [安装] flask-cors 未安装，正在安装...
    pip install flask-cors
    if errorlevel 1 (
        echo [错误] flask-cors 安装失败
        pause
        exit /b 1
    )
) else (
    echo [OK] flask-cors 已安装
)

python -c "import torch" 2>nul
if errorlevel 1 (
    echo [警告] torch 未安装，本地模型将无法使用
)

python -c "import transformers" 2>nul
if errorlevel 1 (
    echo [警告] transformers 未安装，本地模型将无法使用
)

python -c "import cadquery" 2>nul
if errorlevel 1 (
    echo [警告] cadquery 未安装，glTF生成将失败
)

echo.
echo ========================================
echo 正在启动演示服务器...
echo 浏览器将自动打开: http://127.0.0.1:5000
echo ========================================
echo.
echo 按 Ctrl+C 停止服务器
echo.

python app.py

pause
