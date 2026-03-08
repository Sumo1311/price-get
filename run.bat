@echo off
setlocal enabledelayedexpansion

cd /d "%~dp0"

echo ============================================
echo   CPU价格采集与分析系统
echo ============================================
echo.

where python >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到 Python，请先安装 Python
    pause
    exit /b 1
)

echo [1/3] 检查依赖...
python -c "import selenium, pandas, numpy, sklearn, fake_useragent" >nul 2>&1
if errorlevel 1 (
    echo 正在安装依赖...
    pip install -r requirements.txt
)

echo.
echo [2/3] 执行主程序...
python main.py %*

if errorlevel 0 (
    echo.
    echo [3/3] 执行完成！
) else (
    echo.
    echo [错误] 执行失败，请检查日志
    pause
    exit /b 1
)

pause
