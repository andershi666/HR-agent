#!/bin/bash
# HR AI 平台 - 一键启动脚本

set -e

echo "=========================================="
echo "   HR AI 平台启动脚本"
echo "=========================================="

# 获取脚本所在目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_ROOT"

# 检查 Python 环境
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 未安装"
    exit 1
fi

# 检查依赖
echo "📦 检查依赖..."
if [ ! -d "gateway" ] || [ ! -d "agent-core" ]; then
    echo "❌ 目录结构不正确，请确保在项目根目录"
    exit 1
fi

# 安装依赖（如果需要）
if [ -f "requirements.txt" ]; then
    echo "📥 安装 Python 依赖..."
    pip install -r requirements.txt -q 2>/dev/null || true
fi

# 设置环境变量
export PYTHONPATH="${PROJECT_ROOT}:${PYTHONPATH}"

# 检查 LLM 配置
if [ -z "$KIMI_API_KEY" ]; then
    echo "⚠️  警告: KIMI_API_KEY 未设置"
    echo "   请设置环境变量或编辑 .env 文件"
fi

echo ""
echo "=========================================="
echo "   启动 Gateway (端口 8080)"
echo "=========================================="
echo ""
echo "Gateway 启动后，您可以："
echo "  1. 访问 http://localhost:8080 查看 API 文档"
echo "  2. 启动 LobeChat: cd frontend/lobe-chat && pnpm dev"
echo "  3. 在 LobeChat 中配置使用 http://localhost:8080/v1 作为代理"
echo ""
echo "按 Ctrl+C 停止服务"
echo "=========================================="
echo ""

# 启动 Gateway
cd gateway
python -m uvicorn main:app --host 0.0.0.0 --port 8080 --reload
