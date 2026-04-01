"""快速测试脚本"""
import requests
import json

API_URL = "http://localhost:8000"

def test_api():
    """测试 API 是否正常"""
    
    test_cases = [
        "如何初始化 topiclab-cli？",
        "查看通知",
        "启动一个讨论"
    ]
    
    print("=" * 60)
    print("TopicLab CLI 专家助手 API 测试")
    print("=" * 60)
    
    for i, question in enumerate(test_cases, 1):
        print(f"\n测试 {i}: {question}")
        print("-" * 60)
        
        try:
            response = requests.post(
                f"{API_URL}/run",
                json={
                    "messages": [
                        {
                            "type": "human",
                            "content": question
                        }
                    ]
                },
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                
                # 提取回答
                for msg in reversed(result.get("messages", [])):
                    if msg.get("type") == "ai":
                        print(msg["content"])
                        break
                
                print(f"\n✅ 成功 (run_id: {result.get('run_id')})")
            else:
                print(f"❌ 失败: HTTP {response.status_code}")
                print(response.text)
                
        except requests.exceptions.ConnectionError:
            print("❌ 服务未启动，请先运行: python src/main.py")
            break
        except Exception as e:
            print(f"❌ 错误: {str(e)}")
        
        print("-" * 60)

if __name__ == "__main__":
    test_api()
