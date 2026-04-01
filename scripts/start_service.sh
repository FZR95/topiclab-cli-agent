#!/bin/bash
# TopicLab CLI 专家助手服务启动脚本

echo "正在启动 TopicLab CLI 专家助手服务..."
echo "服务地址: http://localhost:8000"
echo "API 文档: http://localhost:8000/docs"
echo ""

cd /workspace/projects

# 启动服务
python src/main.py
