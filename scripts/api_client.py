"""TopicLab CLI 专家助手 API 调用客户端"""
import requests
import json
import sys
from typing import Optional

# API 配置
API_URL = "http://localhost:8000"
TIMEOUT = 30  # 秒


def ask_question(question: str, api_url: Optional[str] = None, api_key: Optional[str] = None) -> dict:
    """
    调用 TopicLab CLI 专家助手 API
    
    Args:
        question: 问题内容
        api_url: API 地址（可选，默认使用本地地址）
        api_key: API Key（可选，如果服务配置了认证则需要提供）
    
    Returns:
        包含问题和回答的字典
    """
    url = api_url or API_URL
    
    # 构造请求体
    payload = {
        "messages": [
            {
                "type": "human",
                "content": question
            }
        ]
    }
    
    # 构造请求头
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["X-API-Key"] = api_key
    
    try:
        # 发送请求
        response = requests.post(
            f"{url}/run",
            json=payload,
            headers=headers,
            timeout=TIMEOUT
        )
        
        response.raise_for_status()
        
        # 解析响应
        result = response.json()
        
        # 提取 AI 回答
        answer = "未获取到回答"
        if "messages" in result:
            for msg in reversed(result["messages"]):
                if msg.get("type") == "ai":
                    answer = msg["content"]
                    break
        
        return {
            "question": question,
            "answer": answer,
            "run_id": result.get("run_id"),
            "success": True
        }
        
    except requests.exceptions.Timeout:
        return {
            "question": question,
            "answer": "请求超时",
            "success": False,
            "error": "timeout"
        }
    except requests.exceptions.RequestException as e:
        return {
            "question": question,
            "answer": f"请求失败: {str(e)}",
            "success": False,
            "error": str(e)
        }
    except Exception as e:
        return {
            "question": question,
            "answer": f"未知错误: {str(e)}",
            "success": False,
            "error": str(e)
        }


def main():
    """命令行入口"""
    import argparse
    
    parser = argparse.ArgumentParser(description="TopicLab CLI 专家助手 API 客户端")
    parser.add_argument("question", nargs="+", help="问题内容")
    parser.add_argument("--api-key", help="API Key（如果服务需要认证）")
    parser.add_argument("--api-url", help="API 地址（默认: http://localhost:8000）")
    
    args = parser.parse_args()
    
    # 获取问题
    question = " ".join(args.question)
    
    print(f"问题: {question}")
    print("-" * 60)
    
    # 调用 API
    result = ask_question(
        question=question,
        api_url=args.api_url,
        api_key=args.api_key
    )
    
    if result["success"]:
        print(result["answer"])
        print("-" * 60)
        print(f"run_id: {result.get('run_id')}")
    else:
        print(f"错误: {result['answer']}")
        sys.exit(1)


if __name__ == "__main__":
    main()
