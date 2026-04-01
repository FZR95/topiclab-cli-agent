"""Test database logging functionality"""
import requests
import json
import time

API_URL = "http://localhost:8000"


def test_request_logging():
    """Test that requests are logged to database"""
    
    print("=" * 60)
    print("Testing Database Request Logging")
    print("=" * 60)
    
    # Test 1: Make a request
    print("\n1. Making a test request...")
    
    question = "How to initialize topiclab-cli?"
    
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
        run_id = result.get("run_id")
        print(f"✅ Request successful (run_id: {run_id})")
        
        # Extract answer
        answer = None
        if "messages" in result:
            for msg in reversed(result["messages"]):
                if msg.get("type") == "ai":
                    answer = msg.get("content")
                    break
        
        print(f"Answer: {answer[:100]}..." if answer and len(answer) > 100 else f"Answer: {answer}")
    else:
        print(f"❌ Request failed: {response.status_code}")
        print(response.text)
        return
    
    # Wait a moment for database write
    time.sleep(1)
    
    # Test 2: Retrieve logs
    print("\n2. Retrieving logs from database...")
    
    response = requests.get(
        f"{API_URL}/logs",
        params={"limit": 5},
        timeout=10
    )
    
    if response.status_code == 200:
        logs_result = response.json()
        print(f"✅ Retrieved {logs_result['total']} logs")
        
        if logs_result['logs']:
            latest_log = logs_result['logs'][0]
            print(f"\nLatest log:")
            print(f"  - ID: {latest_log['id']}")
            print(f"  - Run ID: {latest_log['run_id']}")
            print(f"  - Question: {latest_log['question'][:50]}..." if len(latest_log['question']) > 50 else f"  - Question: {latest_log['question']}")
            print(f"  - Status: {latest_log['status']}")
            print(f"  - Response Time: {latest_log['response_time_ms']}ms")
            print(f"  - Timestamp: {latest_log['timestamp']}")
            
            # Verify the log matches our request
            if latest_log['run_id'] == run_id:
                print(f"\n✅ Log matches our request!")
            else:
                print(f"\n⚠️ Log run_id doesn't match (expected: {run_id}, got: {latest_log['run_id']})")
        else:
            print("⚠️ No logs found in database")
    else:
        print(f"❌ Failed to retrieve logs: {response.status_code}")
        print(response.text)
    
    # Test 3: Filter by run_id
    print(f"\n3. Filtering logs by run_id: {run_id}...")
    
    response = requests.get(
        f"{API_URL}/logs",
        params={"run_id": run_id},
        timeout=10
    )
    
    if response.status_code == 200:
        logs_result = response.json()
        print(f"✅ Found {logs_result['total']} logs for run_id: {run_id}")
        
        if logs_result['total'] > 0:
            log = logs_result['logs'][0]
            print(f"  - Question: {log['question']}")
            print(f"  - Answer: {log['answer'][:100]}..." if log['answer'] and len(log['answer']) > 100 else f"  - Answer: {log['answer']}")
    else:
        print(f"❌ Failed to filter logs: {response.status_code}")
    
    print("\n" + "=" * 60)
    print("Test completed!")
    print("=" * 60)


if __name__ == "__main__":
    test_request_logging()
