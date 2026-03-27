import requests
import json

# 测试创建任务的API调用
def test_create_task():
    url = "http://localhost:8001/api/tasks"
    
    # 根据后端API定义的CreateTaskRequest模型，发送正确的请求
    payload = {
        "title": "Test Task",
        "description": "This is a test task to verify API functionality",
        "task_type": "custom",  # 必须是TaskType枚举值之一
        "team_id": None,  # 可选
        "collaboration_mode": "hierarchical",  # 必须是CollaborationMode枚举值之一
        "model": "gpt-4o"  # 可选
    }
    
    headers = {
        "Content-Type": "application/json"
    }
    
    print("Sending request to:", url)
    print("Payload:", json.dumps(payload, indent=2, ensure_ascii=False))
    
    try:
        response = requests.post(url, json=payload, headers=headers)
        print(f"Response Status: {response.status_code}")
        print(f"Response Body: {response.text}")
        
        if response.status_code == 200:
            print("SUCCESS: Task created successfully!")
            return True
        else:
            print("FAILED: Failed to create task")
            return False
            
    except Exception as e:
        print(f"✗ Error occurred: {e}")
        return False

if __name__ == "__main__":
    test_create_task()