"""
测试聊天功能
"""

import requests
import json

def test_chat():
    base_url = "http://localhost:8001"
    
    print("🔧 Testing chat functionality...")
    
    # 先上传一个文件用于测试
    print("\n1. Uploading test file...")
    csv_data = """timestamp,temperature,humidity,co2,occupancy
2024-01-01 09:00,27.5,75,950,45
2024-01-01 10:00,19.0,25,1200,55
2024-01-01 11:00,23.5,50,700,20"""
    
    upload_data = {
        "csv_content": csv_data,
        "filename": "chat_test.csv"
    }
    
    response = requests.post(f"{base_url}/upload", 
                           headers={"Content-Type": "application/json"},
                           data=json.dumps(upload_data))
    
    file_id = None
    if response.status_code == 200:
        file_info = response.json()
        file_id = file_info['file_id']
        print(f"   ✅ File uploaded: {file_id}")
    
    # 测试不同的聊天场景
    test_messages = [
        {"message": "hello", "description": "问候"},
        {"message": "help", "description": "帮助"},
        {"message": "analyze my data", "file_id": file_id, "description": "带文件ID的数据分析"},
        {"message": "what about the temperature?", "file_id": file_id, "description": "具体询问温度"},
        {"message": "analyze data", "description": "无文件ID的分析请求"},
        {"message": "how are you?", "description": "通用问题"}
    ]
    
    print("\n2. Testing chat interactions...")
    for i, test in enumerate(test_messages, 1):
        print(f"\n   {i}. {test['description']}")
        print(f"      User: {test['message']}")
        
        chat_request = {"message": test['message']}
        if 'file_id' in test and test['file_id']:
            chat_request['file_id'] = test['file_id']
        
        try:
            response = requests.post(f"{base_url}/chat",
                                   headers={"Content-Type": "application/json"},
                                   data=json.dumps(chat_request),
                                   timeout=15)
            
            if response.status_code == 200:
                result = response.json()
                bot_response = result['response']
                print(f"      Bot: {bot_response[:200]}{'...' if len(bot_response) > 200 else ''}")
                print(f"      ✅ Response received")
            else:
                print(f"      ❌ Chat failed: {response.status_code}")
                
        except Exception as e:
            print(f"      ❌ Request failed: {e}")
    
    print("\n🎉 Chat test completed!")

if __name__ == "__main__":
    test_chat()