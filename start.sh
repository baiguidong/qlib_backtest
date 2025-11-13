#!/bin/bash

# Qlib 回测服务启动脚本

echo "======================================"
echo "  Qlib 回测服务启动脚本"
echo "======================================"
echo ""

# 检查 Python 版本
echo "检查 Python 环境..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "Python 版本: $python_version"
echo ""

# 检查是否安装了依赖
echo "检查依赖..."
if ! python3 -c "import flask" 2>/dev/null; then
    echo "⚠ 未检测到 Flask，正在安装依赖..."
    pip3 install -r requirements.txt
else
    echo "✓ 依赖已安装"
fi
echo ""

# 设置环境变量
export FLASK_APP=backtest_service.py
export FLASK_ENV=development

# 检查端口是否被占用
PORT=${PORT:-5000}
if lsof -Pi :$PORT -sTCP:LISTEN -t >/dev/null 2>&1; then
    echo "⚠ 端口 $PORT 已被占用"
    echo "请设置环境变量 PORT 指定其他端口，例如: PORT=5001 ./start.sh"
    exit 1
fi

echo "启动服务..."
echo "服务地址: http://localhost:$PORT"
echo "按 Ctrl+C 停止服务"
echo ""

# 启动服务
python3 backtest_service.py
