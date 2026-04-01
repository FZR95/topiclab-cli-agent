"""API 认证中间件"""
import os
from fastapi import Request, HTTPException
from typing import Optional

# API Key 配置（从环境变量读取）
API_KEY_ENV = "TOPICLAB_API_KEY"
API_KEY_HEADER = "X-API-Key"


def get_api_key() -> Optional[str]:
    """获取配置的 API Key"""
    return os.getenv(API_KEY_ENV)


def verify_api_key(request: Request) -> None:
    """
    验证 API Key
    
    如果环境变量中配置了 API_KEY，则要求请求必须携带正确的 key
    如果未配置，则跳过验证（开放访问）
    """
    configured_key = get_api_key()
    
    # 如果没有配置 key，则开放访问
    if not configured_key:
        return
    
    # 从请求头获取 key
    provided_key = request.headers.get(API_KEY_HEADER)
    
    # 验证 key
    if not provided_key:
        raise HTTPException(
            status_code=401,
            detail="API Key required. Please provide X-API-Key header."
        )
    
    if provided_key != configured_key:
        raise HTTPException(
            status_code=403,
            detail="Invalid API Key"
        )
