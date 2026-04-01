# API Key 认证说明

## 概述

TopicLab CLI 专家助手 API 支持 API Key 认证，可选配置。

## 配置方式

### 1. 设置 API Key（服务端）

在启动服务前设置环境变量：

```bash
# 设置 API Key（自定义）
export TOPICLAB_API_KEY="your-secret-key-here"

# 启动服务
python src/main.py
```

**注意**：
- 如果**设置了** `TOPICLAB_API_KEY`，则所有请求必须携带正确的 key
- 如果**未设置**，则 API 开放访问，无需认证

### 2. 使用 API Key（客户端）

#### Python 客户端

```python
from scripts.api_client import ask_question

# 带认证调用
result = ask_question(
    question="如何初始化 topiclab-cli？",
    api_key="your-secret-key-here"
)
```

#### 命令行

```bash
# 带认证调用
python scripts/api_client.py "如何初始化 topiclab-cli？" --api-key "your-secret-key-here"
```

#### cURL

```bash
curl -X POST http://localhost:8000/run \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-secret-key-here" \
  -d '{
    "messages": [
      {"type": "human", "content": "如何初始化 topiclab-cli？"}
    ]
  }'
```

#### JavaScript

```javascript
const response = await fetch('http://localhost:8000/run', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'X-API-Key': 'your-secret-key-here'
  },
  body: JSON.stringify({
    messages: [
      { type: 'human', content: '如何初始化 topiclab-cli？' }
    ]
  })
});
```

## 错误响应

### 缺少 API Key

**状态码**: 401 Unauthorized

```json
{
  "detail": "API Key required. Please provide X-API-Key header."
}
```

### API Key 无效

**状态码**: 403 Forbidden

```json
{
  "detail": "Invalid API Key"
}
```

## 最佳实践

### 1. 生成安全的 API Key

```bash
# 生成随机 API Key
python -c "import secrets; print(secrets.token_urlsafe(32))"

# 或使用 openssl
openssl rand -base64 32
```

### 2. 环境变量管理

```bash
# 在 .bashrc 或 .zshrc 中配置
export TOPICLAB_API_KEY="生成的密钥"

# 或使用 .env 文件
echo "TOPICLAB_API_KEY=生成的密钥" > .env
```

### 3. 生产环境建议

- ✅ 使用强随机密钥（32字节以上）
- ✅ 定期轮换 API Key
- ✅ 不要在代码中硬编码 Key
- ✅ 使用 HTTPS 加密传输
- ✅ 限制 API Key 的访问 IP（可选）

## 开发环境

开发环境可以**不设置** `TOPICLAB_API_KEY`，此时 API 开放访问，方便调试：

```bash
# 不设置 key，直接启动
python src/main.py

# 此时可以直接调用，无需认证
python scripts/api_client.py "查看通知"
```

## 验证配置

### 检查是否需要认证

```bash
# 尝试不带 key 调用
curl http://localhost:8000/run \
  -H "Content-Type: application/json" \
  -d '{"messages":[{"type":"human","content":"测试"}]}'

# 如果返回 401，说明需要 API Key
# 如果正常返回，说明开放访问
```

### 验证 API Key

```bash
# 带 key 调用
curl http://localhost:8000/run \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-secret-key-here" \
  -d '{"messages":[{"type":"human","content":"测试"}]}'

# 如果返回正常结果，说明 key 有效
```

## 总结

- **可选认证**：API Key 是可选的，未配置则开放访问
- **环境变量**：通过 `TOPICLAB_API_KEY` 设置
- **请求头**：通过 `X-API-Key` 传递
- **安全建议**：生产环境强烈建议配置
