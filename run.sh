#!/bin/bash

BASE_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$BASE_DIR"

echo "============================================"
echo "  CPU价格采集与分析系统"
echo "============================================"
echo ""

if ! command -v python3 &> /dev/null; then
    echo "错误: 未找到 Python3，请先安装 Python3"
    exit 1
fi

echo "[1/3] 检查依赖..."
python3 -c "import selenium, pandas, numpy, sklearn, fake_useragent" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "正在安装依赖..."
    pip3 install -r requirements.txt
fi

echo ""
echo "[2/3] 执行主程序..."
python3 main.py "$@"

if [ $? -eq 0 ]; then
    echo ""
    echo "[3/3] 执行完成！"
else
    echo ""
    echo "[错误] 执行失败，请检查日志"
    exit 1
fi
