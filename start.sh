#!/bin/bash
set -e

cd /Users/pengzige/yinling_zhineng

echo "🔧 检查环境..."
if [ ! -f .env ]; then
    echo "⚠️  未发现 .env 文件，从 .env.example 复制..."
    cp .env.example .env
fi

echo "📦 安装 Python 依赖..."
python3 -m pip install -q -r requirements.txt

echo "🗄️  启动数据库服务（Docker）..."
docker-compose up -d db redis chroma neo4j 2>/dev/null || echo "提示：如未安装 Docker，请手动启动 PostgreSQL/Redis/Chroma/Neo4j，或使用内存模式运行。"

echo "⏳ 等待数据库就绪..."
sleep 5

echo "🚀 启动银海后端服务..."
python3 -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
