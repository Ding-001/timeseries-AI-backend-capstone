#!/usr/bin/env python3
"""
Robustness Tests - Edge Cases and Error Handling
"""
import requests
import json
from test_config import BASE_URL, API_KEY, MODEL_NAME, REQUEST_TIMEOUT, EDGE_CASES

class RobustnessTester:
    def __init__(self):
        self.base_url = BASE_URL
        self.headers = {"Content-Type": "application/json"}
        self.results = []
    
    def test_edge_case(self, input_text, description):
        """Test a single edge case"""
        payload = {
            "model": MODEL_NAME,
            "messages": [{"role": "user", "content": input_text}],
            "max_tokens": 50,
            "temperature": 0.1
        }
        
        try:
            response = requests.post(f"{self.base_url}/chat/completions", 
                                   json=payload, headers=self.headers, timeout=REQUEST_TIMEOUT)
            
            # For edge cases, we mainly check that the system doesn't crash
            # and returns some kind of response
            if response.status_code == 200:
                data = response.json()
                answer = data["choices"][0]["message"]["content"]
                
                # Basic checks: has content, no obvious errors
                has_content = len(answer.strip()) > 0
                no_error_message = "error" not in answer.lower()
                
                return {
                    "input": input_text,
                    "description": description,
                    "answer": answer[:100] + "..." if len(answer) > 100 else answer,
                    "status": "handled_gracefully",
                    "passed": has_content  # Just needs to return something
                }
            else:
                # HTTP error - check if it's a reasonable error response
                return {
                    "input": input_text,
                    "description": description,
                    "status": f"HTTP_{response.status_code}",
                    "passed": response.status_code in [400, 422]  # Acceptable error codes
                }
        except requests.exceptions.Timeout:
            return {
                "input": input_text,
                "description": description,
                "status": "timeout",
                "passed": False  # Timeouts are not graceful
            }
        except Exception as e:
            return {
                "input": input_text,
                "description": description,
                "status": "exception",
                "error": str(e),
                "passed": False
            }
    
    def test_malformed_requests(self):
        """Test malformed JSON requests"""
        malformed_tests = []
        
        # Missing required fields
        test_cases = [
            {"model": MODEL_NAME},  # Missing messages
            {"messages": [{"role": "user", "content": "test"}]},  # Missing model
            {"model": MODEL_NAME, "messages": []},  # Empty messages
        ]
        
        for i, payload in enumerate(test_cases):
            try:
                response = requests.post(f"{self.base_url}/chat/completions", 
                                       json=payload, headers=self.headers, timeout=REQUEST_TIMEOUT)
                # Should return an error but not crash
                passed = response.status_code in [400, 422, 500]
                malformed_tests.append({
                    "test": f"malformed_{i+1}",
                    "status_code": response.status_code,
                    "passed": passed
                })
            except Exception as e:
                malformed_tests.append({
                    "test": f"malformed_{i+1}",
                    "error": str(e),
                    "passed": False
                })
        
        passed_count = sum(1 for t in malformed_tests if t["passed"])
        return {
            "test": "malformed_requests",
            "subtests": malformed_tests,
            "passed": passed_count >= len(malformed_tests) * 0.5  # 50% threshold
        }
    
    def test_large_input(self):
        """Test with large input text"""
        # Create a large input (but not excessive)
        large_text = "What is indoor air quality? " * 50  # About 200 words
        
        result = self.test_edge_case(large_text, "Large input text")
        
        return {
            "test": "large_input",
            "input_length": len(large_text),
            "passed": result["passed"],
            "details": result
        }
    
    def test_special_characters(self):
        """Test with special characters"""
        special_inputs = [
            "What is CO₂ concentration? Temperature is important.",
            "Room data: {'co2': 800, 'temp': 22}",
            "Question: What happens at >1000ppm CO2?",
            "Check room temp & air flow in building"
        ]
        
        special_tests = []
        for input_text in special_inputs:
            result = self.test_edge_case(input_text, "Special characters")
            special_tests.append(result)
        
        passed_count = sum(1 for t in special_tests if t["passed"])
        return {
            "test": "special_characters",
            "subtests": special_tests,
            "passed": passed_count >= len(special_tests) * 0.7  # 70% threshold
        }
    
    def test_rapid_requests(self):
        """Test rapid successive requests"""
        try:
            responses = []
            for i in range(5):
                response = requests.post(f"{self.base_url}/chat/completions", 
                                       json={
                                           "model": MODEL_NAME,
                                           "messages": [{"role": "user", "content": f"Quick test {i}"}],
                                           "max_tokens": 20
                                       }, headers=self.headers, timeout=REQUEST_TIMEOUT)
                responses.append(response.status_code == 200)
            
            success_rate = sum(responses) / len(responses)
            passed = success_rate >= 0.8  # 80% success rate
            
            return {
                "test": "rapid_requests",
                "success_rate": f"{success_rate:.1%}",
                "passed": passed
            }
        except Exception as e:
            return {
                "test": "rapid_requests",
                "error": str(e),
                "passed": False
            }
    
    def run_all_tests(self):
        """Run all robustness tests"""
        print("Testing Robustness...")
        
        # Test edge cases from config
        edge_results = []
        for edge_case in EDGE_CASES:
            result = self.test_edge_case(edge_case["input"], edge_case["description"])
            edge_results.append(result)
            status = "PASS" if result["passed"] else "FAIL"
            print(f"  {edge_case['description']}: {status}")
        
        # Test other robustness aspects
        additional_tests = [
            self.test_malformed_requests(),
            self.test_large_input(),
            self.test_special_characters(),
            self.test_rapid_requests()
        ]
        
        for test_result in additional_tests:
            status = "PASS" if test_result["passed"] else "FAIL"
            print(f"  {test_result['test']}: {status}")
        
        # Calculate overall score
        edge_passed = sum(1 for r in edge_results if r["passed"])
        additional_passed = sum(1 for r in additional_tests if r["passed"])
        
        total_passed = edge_passed + additional_passed
        total_tests = len(edge_results) + len(additional_tests)
        score = total_passed / total_tests * 100
        
        print(f"\nRobustness: {total_passed}/{total_tests} tests passed ({score:.1f}%)")
        
        self.results = {
            "edge_cases": edge_results,
            "additional_tests": additional_tests,
            "overall_score": score
        }
        
        return self.results, score

if __name__ == "__main__":
    tester = RobustnessTester()
    results, score = tester.run_all_tests()
    print(f"\nFinal Score: {score:.1f}%")