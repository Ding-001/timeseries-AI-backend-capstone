#!/usr/bin/env python3
"""
API Compatibility Tests - OpenAI API Standard Compliance
"""
import requests
import json
import time
from test_config import BASE_URL, API_KEY, MODEL_NAME, REQUEST_TIMEOUT

class APICompatibilityTester:
    def __init__(self):
        self.base_url = BASE_URL
        self.headers = {"Content-Type": "application/json"}
        self.results = []
    
    def test_models_endpoint(self):
        """Test GET /v1/models"""
        try:
            response = requests.get(f"{self.base_url}/models", timeout=REQUEST_TIMEOUT)
            success = (response.status_code == 200 and 
                      "data" in response.json() and
                      any(model.get("id") == MODEL_NAME for model in response.json()["data"]))
            return {"test": "models_endpoint", "passed": success, "details": response.json()}
        except Exception as e:
            return {"test": "models_endpoint", "passed": False, "error": str(e)}
    
    def test_chat_completion_basic(self):
        """Test basic chat completion"""
        payload = {
            "model": MODEL_NAME,
            "messages": [{"role": "user", "content": "What is CO2?"}],
            "max_tokens": 50
        }
        try:
            response = requests.post(f"{self.base_url}/chat/completions", 
                                   json=payload, headers=self.headers, timeout=REQUEST_TIMEOUT)
            data = response.json()
            success = (response.status_code == 200 and
                      "choices" in data and
                      len(data["choices"]) > 0 and
                      "message" in data["choices"][0])
            return {"test": "chat_completion_basic", "passed": success, "response": data}
        except Exception as e:
            return {"test": "chat_completion_basic", "passed": False, "error": str(e)}
    
    def test_response_format(self):
        """Test response format compliance"""
        payload = {
            "model": MODEL_NAME,
            "messages": [{"role": "user", "content": "Explain IAQ"}],
            "max_tokens": 30
        }
        try:
            response = requests.post(f"{self.base_url}/chat/completions", 
                                   json=payload, headers=self.headers, timeout=REQUEST_TIMEOUT)
            data = response.json()
            
            # Check response format matches OpenAI standard
            has_choices = "choices" in data
            has_usage = "usage" in data
            has_id = "id" in data
            has_model = "model" in data
            
            success = all([has_choices, has_usage, has_id, has_model])
            return {"test": "response_format", "passed": success, "format_check": "OpenAI compliant"}
        except Exception as e:
            return {"test": "response_format", "passed": False, "error": str(e)}
    
    def test_parameter_handling(self):
        """Test parameter handling (temperature, max_tokens)"""
        tests = []
        
        # Test temperature
        for temp in [0.1, 0.7, 1.0]:
            payload = {
                "model": MODEL_NAME,
                "messages": [{"role": "user", "content": "Hello"}],
                "temperature": temp,
                "max_tokens": 20
            }
            try:
                response = requests.post(f"{self.base_url}/chat/completions", 
                                       json=payload, headers=self.headers, timeout=REQUEST_TIMEOUT)
                success = response.status_code == 200
                tests.append({"parameter": f"temperature_{temp}", "passed": success})
            except Exception as e:
                tests.append({"parameter": f"temperature_{temp}", "passed": False, "error": str(e)})
        
        # Test max_tokens
        for tokens in [10, 50, 100]:
            payload = {
                "model": MODEL_NAME,
                "messages": [{"role": "user", "content": "Tell me about IAQ"}],
                "max_tokens": tokens
            }
            try:
                response = requests.post(f"{self.base_url}/chat/completions", 
                                       json=payload, headers=self.headers, timeout=REQUEST_TIMEOUT)
                success = response.status_code == 200
                tests.append({"parameter": f"max_tokens_{tokens}", "passed": success})
            except Exception as e:
                tests.append({"parameter": f"max_tokens_{tokens}", "passed": False, "error": str(e)})
        
        return {"test": "parameter_handling", "subtests": tests, 
                "passed": all(t["passed"] for t in tests)}
    
    def test_multi_turn_conversation(self):
        """Test multi-turn conversation capability"""
        try:
            # First message
            messages = [{"role": "user", "content": "What is CO2?"}]
            payload = {"model": MODEL_NAME, "messages": messages, "max_tokens": 30}
            response1 = requests.post(f"{self.base_url}/chat/completions", 
                                    json=payload, headers=self.headers, timeout=REQUEST_TIMEOUT)
            
            if response1.status_code == 200:
                # Add assistant response and follow-up
                data1 = response1.json()
                messages.append({"role": "assistant", "content": data1["choices"][0]["message"]["content"]})
                messages.append({"role": "user", "content": "What about temperature?"})
                
                payload["messages"] = messages
                response2 = requests.post(f"{self.base_url}/chat/completions", 
                                        json=payload, headers=self.headers, timeout=REQUEST_TIMEOUT)
                
                success = response2.status_code == 200
                return {"test": "multi_turn_conversation", "passed": success, "turns": 2}
            else:
                return {"test": "multi_turn_conversation", "passed": False, "error": "First request failed"}
        except Exception as e:
            return {"test": "multi_turn_conversation", "passed": False, "error": str(e)}
    
    def run_all_tests(self):
        """Run all API compatibility tests"""
        print("Testing API Compatibility...")
        
        test_methods = [
            self.test_models_endpoint,
            self.test_chat_completion_basic,
            self.test_response_format,
            self.test_parameter_handling,
            self.test_multi_turn_conversation
        ]
        
        for test_method in test_methods:
            result = test_method()
            self.results.append(result)
            status = "PASS" if result["passed"] else "FAIL"
            print(f"  {result['test']}: {status}")
        
        total_passed = sum(1 for r in self.results if r["passed"])
        total_tests = len(self.results)
        
        print(f"\nAPI Compatibility: {total_passed}/{total_tests} tests passed ({total_passed/total_tests:.1%})")
        return self.results, total_passed/total_tests * 100

if __name__ == "__main__":
    tester = APICompatibilityTester()
    results, score = tester.run_all_tests()
    print(f"\nFinal Score: {score:.1f}%")