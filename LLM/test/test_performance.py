#!/usr/bin/env python3
"""
Performance Tests - Response Time and Resource Usage
"""
import requests
import time
import statistics
import concurrent.futures
from test_config import BASE_URL, API_KEY, MODEL_NAME, REQUEST_TIMEOUT, MAX_RESPONSE_TIME

class PerformanceTester:
    def __init__(self):
        self.base_url = BASE_URL
        self.headers = {"Content-Type": "application/json"}
        self.results = []
    
    def single_request(self, question="What is IAQ?", max_tokens=50):
        """Make a single request and measure time"""
        payload = {
            "model": MODEL_NAME,
            "messages": [{"role": "user", "content": question}],
            "max_tokens": max_tokens,
            "temperature": 0.1
        }
        
        start_time = time.time()
        try:
            response = requests.post(f"{self.base_url}/chat/completions", 
                                   json=payload, headers=self.headers, timeout=REQUEST_TIMEOUT)
            end_time = time.time()
            
            if response.status_code == 200:
                data = response.json()
                answer_length = len(data["choices"][0]["message"]["content"])
                return {
                    "success": True,
                    "response_time": end_time - start_time,
                    "answer_length": answer_length,
                    "tokens_requested": max_tokens
                }
            else:
                return {"success": False, "error": f"HTTP {response.status_code}"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def test_response_time(self):
        """Test basic response time"""
        print("  Testing response time...")
        
        times = []
        for i in range(5):  # 5 samples
            result = self.single_request()
            if result["success"]:
                times.append(result["response_time"])
        
        if times:
            avg_time = statistics.mean(times)
            max_time = max(times)
            min_time = min(times)
            
            # Pass if average response time is under threshold
            passed = avg_time < MAX_RESPONSE_TIME
            
            return {
                "test": "response_time",
                "passed": passed,
                "avg_time": f"{avg_time:.2f}s",
                "min_time": f"{min_time:.2f}s", 
                "max_time": f"{max_time:.2f}s",
                "threshold": f"{MAX_RESPONSE_TIME}s",
                "samples": len(times)
            }
        else:
            return {"test": "response_time", "passed": False, "error": "No successful requests"}
    
    def test_concurrent_requests(self):
        """Test concurrent request handling"""
        print("  Testing concurrent requests...")
        
        def make_request(question_id):
            return self.single_request(f"What is CO2? (Request {question_id})")
        
        # Test with 3 concurrent requests
        start_time = time.time()
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
            futures = [executor.submit(make_request, i) for i in range(3)]
            results = [future.result() for future in concurrent.futures.as_completed(futures)]
        
        total_time = time.time() - start_time
        successful = [r for r in results if r["success"]]
        
        # Should handle concurrent requests without major slowdown
        passed = len(successful) >= 2 and total_time < MAX_RESPONSE_TIME * 2
        
        return {
            "test": "concurrent_requests",
            "passed": passed,
            "total_time": f"{total_time:.2f}s",
            "successful": len(successful),
            "total": len(results)
        }
    
    def test_different_lengths(self):
        """Test performance with different response lengths"""
        print("  Testing different response lengths...")
        
        length_tests = []
        for tokens in [20, 50, 100]:
            result = self.single_request(
                f"Explain indoor air quality in detail", 
                max_tokens=tokens
            )
            if result["success"]:
                # Calculate tokens per second (rough estimate)
                words = result["answer_length"] // 5  # Rough word count
                tps = words / result["response_time"] if result["response_time"] > 0 else 0
                
                length_tests.append({
                    "max_tokens": tokens,
                    "response_time": result["response_time"],
                    "answer_length": result["answer_length"],
                    "tokens_per_second": tps
                })
        
        passed = len(length_tests) >= 2  # At least 2 successful tests
        
        return {
            "test": "different_lengths",
            "passed": passed,
            "subtests": length_tests
        }
    
    def test_cold_start(self):
        """Test cold start performance (if applicable)"""
        print("  Testing consistency...")
        
        # Make several requests to test consistency
        times = []
        for i in range(3):
            result = self.single_request("What is temperature?")
            if result["success"]:
                times.append(result["response_time"])
            time.sleep(1)  # Small delay between requests
        
        if len(times) >= 2:
            # Check if times are reasonably consistent (no major cold start issues)
            time_variance = statistics.stdev(times) if len(times) > 1 else 0
            passed = time_variance < 2.0  # Less than 2 second variance
            
            return {
                "test": "consistency",
                "passed": passed,
                "times": [f"{t:.2f}s" for t in times],
                "variance": f"{time_variance:.2f}s"
            }
        else:
            return {"test": "consistency", "passed": False, "error": "Insufficient successful requests"}
    
    def run_all_tests(self):
        """Run all performance tests"""
        print("Testing Performance...")
        
        test_methods = [
            self.test_response_time,
            self.test_concurrent_requests,
            self.test_different_lengths,
            self.test_cold_start
        ]
        
        for test_method in test_methods:
            result = test_method()
            self.results.append(result)
            status = "PASS" if result["passed"] else "FAIL"
            print(f"  {result['test']}: {status}")
        
        total_passed = sum(1 for r in self.results if r["passed"])
        total_tests = len(self.results)
        score = total_passed / total_tests * 100
        
        print(f"\nPerformance: {total_passed}/{total_tests} tests passed ({score:.1f}%)")
        return self.results, score

if __name__ == "__main__":
    tester = PerformanceTester()
    results, score = tester.run_all_tests()
    print(f"\nFinal Score: {score:.1f}%")