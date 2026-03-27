import requests
import json

# 测试后端API是否正常工作
def test_api():
    base_url = "http://localhost:8001"
    
    print("Testing API endpoints...")
    
    # 测试健康检查
    try:
        response = requests.get(f"{base_url}/api/health")
        print(f"Health check: {response.status_code}")
        print(f"Health data: {response.json()}")
    except Exception as e:
        print(f"Health check failed: {e}")
    
    # 测试获取配置
    try:
        response = requests.get(f"{base_url}/api/config")
        print(f"Config endpoint: {response.status_code}")
        print(f"Config data keys: {list(response.json().keys())}")
    except Exception as e:
        print(f"Config endpoint failed: {e}")
    
    # 测试获取任务列表
    try:
        response = requests.get(f"{base_url}/api/tasks")
        print(f"Tasks endpoint: {response.status_code}")
        print(f"Tasks data: {response.json()}")
    except Exception as e:
        print(f"Tasks endpoint failed: {e}")
    
    # 测试创建任务
    try:
        task_data = {
            "title": "Test Task",
            "description": "This is a test task to verify API functionality",
            "task_type": "report",
            "collaboration_mode": "hierarchical"
        }
        response = requests.post(f"{base_url}/api/tasks", json=task_data)
        print(f"Create task endpoint: {response.status_code}")
        if response.status_code == 200:
            print(f"Created task: {response.json()}")
        else:
            print(f"Create task response: {response.text}")
    except Exception as e:
        print(f"Create task failed: {e}")

if __name__ == "__main__":
    test_api()